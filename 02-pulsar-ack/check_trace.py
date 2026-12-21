"""Validate relationships across deliveries without hard-coding broker IDs."""
import json
import sys
from pathlib import Path


def check(data):
    expected = {"none": [1, 2, 3], "message": [1, 1, 2], "operation": [1, 1, 1]}
    if set(data) != set(expected):
        raise ValueError("missing or unexpected policy")
    for policy, counts in expected.items():
        row = data[policy]
        events = row["trace"]
        if len(events) != 3 or any(len(event) != 4 for event in events):
            raise ValueError(f"{policy}: expected three delivery records")
        phase, mid, op, action = zip(*events)
        actions = tuple("created" if a > b else "reused" for a, b in zip(counts, [0] + counts))
        if (row["exit_code"] != 73 or row["counts"] != counts or action != actions
                or phase != ("before_exit", "redelivery", "republish")
                or op != ("op-1",) * 3 or not all(mid)
                or not (mid[0] == mid[1] != mid[2])):
            raise ValueError(f"{policy}: counts, keys or outcomes do not match the experiment")


if __name__ == "__main__":
    check(json.loads(Path(sys.argv[1]).read_text()))
    print("Verified 9 deliveries across 3 policies.")
