# Chao Lab · AI 系统故障实验

[在线切换故障点](https://dochaoing.github.io/#agent-recovery) · [作者](https://github.com/DoChaoing) · [订阅新文章](https://dochaoing.github.io/atom.xml)

一次创建工单的请求可能被模型重新规划、被消息队列重投，也可能在服务提交后丢失响应。每期只改变一个故障条件，用数据库里的实际记录判断是否多写或漏写。

```mermaid
flowchart LR
  U[用户确认] --> A[Agent 执行器]
  A -->|01 工具重试| T[工单服务]
  A -->|异步命令| B[Apache Pulsar]
  B -->|02 重投与补发| T
  A <-->|03 崩溃恢复| J[(本地日志)]
  T --> D[(工单与幂等键)]
```

这是三期实验的边界图。每期独立运行，仅第 02 期需要消息队列。

## 03 / 工具写入后的崩溃恢复

**[Agent Recovery · 独立项目](https://github.com/DoChaoing/agent-recovery)**　[报告](https://dochaoing.github.io/lab/agent-recovery/) · [12 组原始结果](https://github.com/DoChaoing/agent-recovery/blob/main/results.json)

两份 SQLite 存储，四个进程退出点。工具调用前退出和工具提交后退出都留下 `dispatching`。同一个恢复动作，前者可能补齐漏单，后者可能重复执行。对比同键重试、暂停核对和无键重试三种策略。

```sh
git clone https://github.com/DoChaoing/agent-recovery.git
cd agent-recovery
python3 demo.py
python3 -m unittest -v
```

## 01 / 重试与重复执行

**[Agent 调工具超时了，工单到底建了几张？](01-agent-retry/README.md)**

如果按参数去重，超时重试测试能通过。加一个“用户确实要求再来一次”的测试，便能暴露漏单。用四种策略回放这三次调用，再用独立子进程检查提交前后崩溃以及并发重试。

```sh
python3 01-agent-retry/lab.py
python3 01-agent-retry/test_recovery.py -v
```

Python 3.9+，只用标准库。临时 SQLite 数据库在运行结束后删除。无需网络、模型密钥或实际工单服务。

## 02 / Pulsar 重投和应用补发

**[工单已经提交，消费者在 ACK 前退出](02-pulsar-ack/README.md)**

独立消费者进程写完 SQLite 后直接退出，替代消费者从原订阅收取未确认的消息。随后生产者补发相同操作。三组实验都处理了三次，工单却分别有 3、2、1 张。用 [9 条实际消费记录](02-pulsar-ack/results.json) 找出这两种重复的区别。

需要 Docker、Python 3.9 和空闲的本机 6650 端口。复现步骤见实验报告。

## 自动化验证

在本仓库根目录运行以下命令即可离线检查前两期。最后一项验证已保存的轨迹；实时集成测试还会启动独立 Pulsar 容器，在重投和补发后重新验证结果。请在隔离的 Docker 环境运行。

```sh
python3 01-agent-retry/lab.py
python3 01-agent-retry/test_recovery.py -v
python3 02-pulsar-ack/check_trace.py 02-pulsar-ack/results.json
```

实时运行：按 [02 的复现步骤](02-pulsar-ack/) 安装依赖，执行 `sh 02-pulsar-ack/run.sh > my-run.json`，再执行 `python3 02-pulsar-ack/check_trace.py my-run.json`。新一轮消息 ID 可以不同；比较的是同一轮里各阶段的 ID 关系。

## 同步博客（维护者）

当 `chaoblog` 与本仓库位于同一父目录时，测试通过后执行 `python3 01-agent-retry/export_blog.py`。它会覆盖博客里的第一期文章、两份 Python 源文件以及首页的实验数据快照。检查改动后单独构建 Hexo；读者运行实验无需此步骤。

第二期执行 `python3 02-pulsar-ack/export_blog.py` 导出已记录的报告和数据。复现实验请另存到 `my-run.json`；只有更新文章里的消息 ID 后再替换 `results.json`，避免原始记录与文字脱节。
