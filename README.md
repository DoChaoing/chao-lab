# Chao Lab · AI 系统故障实验

[在线实验](https://dochaoing.github.io/#experiment) · [作者](https://github.com/DoChaoing) · [订阅新文章](https://dochaoing.github.io/atom.xml)

把 AI 应用里容易被一次成功演示掩盖的故障，缩小成可以在本地重复运行的程序。每期给出一个可证伪的判断、对照组、复现命令和结论的适用范围。

## 01 / 重试与重复执行

**[Agent 调工具超时了，工单到底建了几张？](01-agent-retry/README.md)**

如果按参数去重，超时重试测试能通过。加一个“用户确实要求再来一次”的测试，便能暴露漏单。用四种策略回放这三次调用，再用独立子进程检查提交前后崩溃以及并发重试。

```sh
python3 01-agent-retry/lab.py
python3 01-agent-retry/test_recovery.py -v
```

Python 3.9+，只用标准库。临时 SQLite 数据库在运行结束后删除。无需网络、模型密钥或实际工单服务。

下一步想验证：如果把进程退出点移动到 Pulsar 消费者写完工单、尚未 ACK 的位置，重投与重新规划的操作 ID 能否保持一致？

## 同步博客（维护者）

当 `chaoblog` 与本仓库位于同一父目录时，测试通过后执行 `python3 01-agent-retry/export_blog.py`。它会覆盖博客里的第一期文章、两份 Python 源文件以及首页的实验数据快照。检查改动后单独构建 Hexo；读者运行实验无需此步骤。
