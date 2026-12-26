# Ear 教程配套版本

`dev` 表示当前项目的开发快照，不是文档站的版本。Tenon 和 Ear 独立演进，下面列出的是 Ear 教程实际验证的组合。Tenon 分区可以先更新文档，构建 Ear 时仍请使用下方配套修订。

以下是本篇对应的**开发版本**，不代表线上部署状态。复现教程时请使用表中的固定提交，不要假设各项目同名分支的契约一致。

| 项目 | 软件版本 | 对应源码 |
| --- | --- | --- |
| Tenon Host | 0.1.0 | [f219643](https://github.com/Echo-As-Record/tenon-host/tree/f219643ad5ac42f9b418a0eafac7bf1f1f4b4157) |
| Ear Core | 0.11.0 | [2932cb3](https://github.com/Echo-As-Record/Echo-As-Record/tree/2932cb316a3a4157d30d8066cd13e9b9d059af41) |
| Ear Package Template | `example.samples` 0.2.0 | [1dc0d49](https://github.com/Echo-As-Record/ear-package-template/tree/1dc0d49703f33da09ede2912b5fcf32066ef48de) |

## 应该看哪个版本

| 问题 | 对照项 |
| --- | --- |
| 宿主能否读取包、启动进程？ | 清单格式 `1`、进程协议 `1.0` |
| 能接收处理任务吗？ | 提供 `ear.processor` 2.0，消费 `ear.task_context` 3.0 |
| 能交付应用页面吗？ | 提供 `ear.app` 2.0；需要反调读取记录时消费 `ear.context` 3.0 |
| 客户端能否呈现页面？ | 核对页面的 `requires` 和客户端支持能力，不能只看 HTTP 前缀 `dev0-2` |

Core 0.9 与 0.11 都可能显示 `dev0-2`。旧的应用调用方式不能靠修改清单版本迁到 2.0。处理器也要核对是否使用一次性输入流和逐条候选记录。Tenon 的进程协议仍处于开发阶段，开发时应固定宿主修订。

## 模板身份变更

旧单包里的 `example.daylist.main` 与当前的 `example.samples.daylist` 是不同模块。即使页面看起来一样，授权、私有文档与草稿也不会因为同名而自动转移。使用新模板学习时请建立独立测试环境，不要覆盖已有实例。

## 对照原始契约

- [Tenon 进程协议](https://github.com/Echo-As-Record/tenon-host/blob/f219643ad5ac42f9b418a0eafac7bf1f1f4b4157/docs/protocol/README.md) · [清单定义](https://github.com/Echo-As-Record/tenon-host/blob/f219643ad5ac42f9b418a0eafac7bf1f1f4b4157/docs/architecture/model.md)
- [Ear 标准服务](https://github.com/Echo-As-Record/Echo-As-Record/blob/2932cb316a3a4157d30d8066cd13e9b9d059af41/docs/development/role-services.md) · [任务协议](https://github.com/Echo-As-Record/Echo-As-Record/blob/2932cb316a3a4157d30d8066cd13e9b9d059af41/docs/development/live-tasks.md) · [应用协议](https://github.com/Echo-As-Record/Echo-As-Record/blob/2932cb316a3a4157d30d8066cd13e9b9d059af41/docs/development/apps.md)
