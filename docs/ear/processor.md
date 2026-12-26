# 从原件到记录

处理器只处理本次交给它的一份原件。它没有用于挑选账号、扫描历史或读取相邻文件的接口。装好模块之后没有立刻收到旧数据，是正常现象。

## 声明能力

模块提供 `ear.processor` 2.0，必要依赖 `ear.task_context` 3.0。管理员分别授予两端服务许可。处理器就绪后，Core 对获准的绑定调用 `describe({})`。文本计数的返回值是：

```json
{
  "inputs": [{"type":"text_note", "unformatted":true, "media_types":["text/plain"]}],
  "outputs": [{"type":"character_count", "evidence":"computed"}],
  "formats": []
}
```

`inputs` 各组之间取并集，同组条件须同时成立。`unformatted: true` 只匹配没有格式的原件。文件太大或编码不支持等业务判断，在收到任务后处理。

输出按 `(type, format, evidence)` 整体校验。纯文本记录交付 `content`；结构化记录交付 `format` 和 `data`，并在 `formats` 中声明对应的名称、定义和渲染模板。修改已注册的定义或模板时换一个格式名。

## 一次任务的顺序

| 方向 | 方法 | 模块要做的事 |
| --- | --- | --- |
| Core → 模块 | `start({handle,input})` | 核对调用者 `ear.core.main` 和上下文绑定，回复 `{"accepted":true}` |
| 模块 → Core | `open({handle})` | 仅非空且适用时调用一次，读取完整原件 |
| 模块 → Core | `emit({handle,record})` | 每次提交一条候选，等待 `{"received":true}` 再交下一条 |
| 模块 → Core | `complete({handle,size,sha256})` | 交实收字节数和小写 SHA-256；零条结果也要执行 |

`input` 包含 `type`、`format`、`media_type`、`started_at`、`ended_at`、`timezone` 和 `file_size_bytes`。如果声明了[个人设置](./settings.md)，`settings` 与 `input` 同级。`start` 应答后，后续回调是独立请求，不带 `parent_id`。`handle` 只属于本次尝试，失联后不能交给新实例。

## 读取一次性输入

`open` 返回 `{endpoint,key,size}`，先核对声明长度。连接 Linux 抽象 Unix 流地址 `NUL + endpoint`，在 5 秒内用十六进制解码后的 32 字节密钥完成认证。按实收字节累计长度和摘要，读满后还要核对 EOF。不要记录或转交密钥和句柄。

流没有分块头，可以自己选读块大小。大文件可先流入本次任务的匿名临时文件，避免计算阻塞传输。不能重开、续读或用半份输入提交成功。零字节输入跳过 `open`，以长度 0 和空字节串摘要完成。

## 选择终态

| 业务实际发生了什么 | 调用 |
| --- | --- |
| 能处理，但没有发现事件 | 不发 `emit`，直接完成输入核验 |
| 编码不支持、输入超出业务范围 | `reject({handle,reason,message})`，公开说明中不要包含原文 |
| 计算异常 | `fail({handle,reason})`，不发送异常栈或本机路径 |
| 已发送终态，但通信中断 | 不补发另一个终态；由用户核对处理历史 |

候选回执只表示收到，不代表已经落库。同样的记录提交两次就是两条，不要重放。Core 核验后整批发布，失败不发布前半批。当前上限为每次 4096 条、单条 512 KiB、合计 8 MiB，渲染后合计 16 MiB。

用户撤权只取消尚未领取的任务。已领取的尝试仍可完成计算和发布，但失联、停止服务和超过领取后 30 分钟的固定期限仍会中断任务。新尝试必须重新获得资格，不自动重试或补算。

[任务契约与限制](https://github.com/Echo-As-Record/Echo-As-Record/blob/2932cb316a3a4157d30d8066cd13e9b9d059af41/docs/development/live-tasks.md)
