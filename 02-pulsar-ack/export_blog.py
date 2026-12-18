"""Export the recorded trace and article, keeping the website build standalone."""
import json
from pathlib import Path


here = Path(__file__).resolve().parent
source = here.parents[1] / "chaoblog" / "source"
data = (here / "results.json").read_text(encoding="utf8")
report = (here / "README.md").read_text(encoding="utf8")
expected = {"none": [1, 2, 3], "message": [1, 1, 2], "operation": [1, 1, 1]}
results = json.loads(data)
for key, counts in expected.items():
    row = results[key]
    a, b, c = row["trace"]
    if not (row["exit_code"] == 73 and row["counts"] == counts
            and a[1] == b[1] != c[1] and a[2] == b[2] == c[2] == "op-1"):
        raise ValueError(f"Unexpected trace: {key}")
    if key == "message" and not all(f"`{line[1]}`" in report for line in (a, b, c)):
        raise ValueError("Refresh the IDs in the article before exporting the new run")
title, body = report.split("\n", 1)
post = f"""---
title: {title[2:]}
date: 2026-12-18 16:10:00
permalink: lab/pulsar-ack/
categories: [故障实验]
tags: [Pulsar, Agent, 消息队列, 幂等]
description: 消费者提交 SQLite 后未 ACK 就退出，生产者又补发同一命令。对比三组真实 Pulsar 消费记录，区分消息标识与业务意图。
---\n"""
(source / "_data" / "pulsar.json").write_text(data, encoding="utf8")
(source / "_posts" / "lab-002-pulsar-ack.md").write_text(post + body, encoding="utf8")
