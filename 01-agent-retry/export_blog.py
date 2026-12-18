"""Refresh the standalone Hexo snapshot from the verified lab sources."""
import json
from pathlib import Path
from shutil import copyfile
from dataclasses import replace

from lab import Call, run


here = Path(__file__).resolve().parent
source = here.parents[1] / "chaoblog" / "source"
assert (source / "_posts").is_dir(), "Expected sibling chaoblog/source/_posts"
downloads = source / "lab" / "files"
downloads.mkdir(parents=True, exist_ok=True)
title, article = (here / "README.md").read_text(encoding="utf8").split("\n", 1)
for name in ("lab.py", "test_recovery.py"):
    copyfile(here / name, downloads / name)
    article = article.replace(f"]({name})", f"](/lab/files/{name})")

post = f"""---
title: {title[2:]}
date: 2026-12-18 10:00:00
permalink: lab/agent-retry/
categories: [故障实验]
tags: [Agent, SQLite, 幂等]
description: 用四组 SQLite 对照实验和进程崩溃测试，区分一次调用、一次重试和一次新的用户意图。
---\n"""
(source / "_posts" / "lab-001-agent-retry.md").write_text(post + article, encoding="utf8")

first = Call("team-a", "op-1", "call-1", "Build failed")
cases = [first, replace(first, call_id="call-2"), replace(first, call_id="call-3", intent="op-2")]
results = {}
for key in ("none", "call", "payload", "intent"):
    final, replies = run(key, cases)
    results[key] = dict(replies=replies, tickets=final, afterRetry=run(key, cases[:2])[0])
data = source / "_data" / "retry.json"
data.parent.mkdir(exist_ok=True)
data.write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
