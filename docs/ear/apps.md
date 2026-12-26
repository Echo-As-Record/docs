# 开发应用：编辑清单或读取记录

先问一个问题：**应用是否需要读取用户已存入 Ear 的记录？** 如果只是让用户记一张每天可编辑的清单，不需要为此申请读取权限。

| | 随手清单 | 每日记录统计 |
| --- | --- | --- |
| 模块 | `example.samples.daylist` | `example.samples.record_count` |
| 数据来源 | 应用私有 SQLite | Core 中本人的记录 |
| 提供服务 | `ear.app` 2.0 | `ear.app` 2.0 |
| 反向依赖 | 无 | `ear.context` 3.0 |
| 额外用户权限 | 无 | `records.read` |

## 页面怎样触发代码

客户端渲染应用提供的声明式页面。用户点击保存，客户端把请求发给 Core；Core 核验身份、修订和权限后，通过 Tenon 调用模块。应用不需要开 HTTP 端口，也不接收登录凭据。

`describe({})` 必须给出 `pages`（含 `default`）、`exports`、`requested_permissions` 和 `egress_scopes`。可按需增加 `desktop` 和 `phone` 页面，平台差异不能改变同一操作的业务语义。方法与槽位一一对应。

在[随手清单页面](https://github.com/Echo-As-Record/ear-package-template/blob/1dc0d49703f33da09ede2912b5fcf32066ef48de/modules/daylist/page.json)中，`load` 槽对应业务方法 `read`。以下是模块收到的 `call` 参数，不是 HTTP 请求体：

```json
{
  "subject":"synthetic-alice",
  "input":{"date":"2026-12-25"},
  "service":"example.daylist",
  "version":"1.0",
  "method":"read"
}
```

`example.daylist` 是业务路由，`example.samples.daylist` 才是模块身份。入口核对 Tenon 给出的调用者是 `ear.core.main`。业务层以不透明的 `subject` 分区，不允许输入自选账号。清单不存在时回复 `{"status":200,"body":{"sheet":null}}`。

## 两台设备同时编辑怎么办

清单模板把 `index`、`load`、`save`、`delete` 映射到 `days`、`read`、`put`、`remove`。写入携带原修订和 `request_id`。保存文档和写入回执在同一事务内完成。

- A、B 同时打开同一修订。A 先保存，B 再提交旧稿时收到 `409 revision-conflict`。保留 B 的草稿，读回最新版本供用户对照。
- 如果应用写入后网关返回 `409 policy-conflict`，写入结果可能未知。保留原请求，先核对身份和可访问性，再读回；不要换一个请求 ID 盲目重发。

这些是清单的业务约定，不是所有应用都必须使用同一数据库或文档格式。

## 只读访问也需要权限

统计页声明 `requires: ["dated_list", "readonly_list"]`，只提供 `index`、`load`，没有编辑和保存操作。两个方法都在 `needs.permissions` 声明 `records.read`，同时在应用的 `requested_permissions` 中列出。它覆盖本人的全部记录及未来新增类型，不是只授权某一天。

获准的 `call` 带来 `user_context`。在该调用返回前，使用当前绑定请求 `read_records({user_context,filter})`；`tenon.call` 的 `params.parent_id` 是当前 `tenon.invoke` 编号。不要沿用上一次的句柄。模板按 UTC 开始日统计，逐页读取至 `next_cursor` 为空；中途撤权或坏页不能展示半份统计。

[添加按类型显示的设置](./settings.md) · [查看页面 Schema](https://github.com/Echo-As-Record/Echo-As-Record/blob/2932cb316a3a4157d30d8066cd13e9b9d059af41/contracts/ui/page.schema.json)
