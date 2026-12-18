"""Reproduce broker redelivery versus a new publish of the same operation."""
import json
import os
import sqlite3
import sys
from contextlib import closing
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pulsar


URL = "pulsar://127.0.0.1:6650"
BODY = b'{"tenant":"team-a","op":"op-1","title":"Build failed"}'
SUB = "ticket-worker"


def client():
    return pulsar.Client(URL, operation_timeout_seconds=20, logger=pulsar.ConsoleLogger(pulsar.LoggerLevel.Error))


def subscribe(c, topic):
    return c.subscribe(topic, SUB, initial_position=pulsar.InitialPosition.Earliest,
                       consumer_type=pulsar.ConsumerType.Exclusive, receiver_queue_size=1)


def process(path, msg, policy, phase):
    body = json.loads(msg.data())
    mid = msg.message_id().serialize().hex()
    key = {"none": None, "message": mid, "operation": body["op"]}[policy]
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("SELECT body FROM tickets WHERE tenant=? AND k=?",
                              (body["tenant"], key)).fetchone()
        if existing and existing[0] != msg.data():
            raise ValueError("key reused with different payload")
        if not existing:
            db.execute("INSERT INTO tickets VALUES (?,?,?)", (body["tenant"], key, msg.data()))
        db.execute("INSERT INTO receipts VALUES (?,?,?,?)",
                   (phase, mid, body["op"], "reused" if existing else "created"))


def worker(path, topic, policy):
    # spawn: no sockets, threads or SQLite connections inherited from the parent
    c = client()
    consumer = subscribe(c, topic)
    msg = consumer.receive(timeout_millis=15000)
    process(path, msg, policy, "before_exit")
    # Deliberately skip ACK, consumer.close() and graceful shutdown.
    os._exit(73)


def run(policy, directory):
    path = directory / f"{policy}.db"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE tickets(tenant TEXT, k TEXT, body BLOB, UNIQUE(tenant,k));
            CREATE TABLE receipts(phase TEXT, mid TEXT, op TEXT, action TEXT);
        """)
    topic = "persistent://public/default/chao-lab-" + uuid4().hex
    with closing(client()) as c, closing(c.create_producer(topic, batching_enabled=False)) as producer:
        # Create the durable subscription BEFORE sending the first message.
        subscribe(c, topic).close()
        first = producer.send(BODY).serialize().hex()
        child = get_context("spawn").Process(target=worker, args=(path, topic, policy))
        child.start()
        child.join(45)
        if child.is_alive():
            child.kill()
            child.join()
        if child.exitcode != 73:
            raise RuntimeError(f"unexpected worker exit: {child.exitcode}")

        with closing(sqlite3.connect(path)) as db, closing(subscribe(c, topic)) as consumer:
            def count():
                return db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

            counts = [count()]
            for phase in ("redelivery", "republish"):
                if phase == "republish":
                    second = producer.send(BODY).serialize().hex()
                msg = consumer.receive(timeout_millis=15000)
                process(path, msg, policy, phase)
                consumer.acknowledge(msg)
                counts.append(count())
            trace = db.execute("SELECT phase,mid,op,action FROM receipts ORDER BY rowid").fetchall()
    expected = {"none": [1, 2, 3], "message": [1, 1, 2], "operation": [1, 1, 1]}
    assert first != second and [r[1] for r in trace] == [first, first, second], trace
    assert [r[2] for r in trace] == ["op-1"] * 3
    assert counts == expected[policy], counts
    return {"counts": counts, "trace": trace, "exit_code": child.exitcode}


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions must be enabled. Run without -O.")
    with TemporaryDirectory() as tmp:
        results = {key: run(key, Path(tmp)) for key in ("none", "message", "operation")}
    print(json.dumps(results, indent=2))
