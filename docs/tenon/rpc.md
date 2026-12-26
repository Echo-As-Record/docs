# 追踪一次 RPC

消费者要计算 `3 + 5`。它知道服务名，但真正发起调用时要交给宿主的是**当前连接上的绑定 ID**。绑定指向已经就绪的提供者实例，不是长期地址。

## 取得绑定

`tenon.initialize` 的 `dependencies` 包含初始快照。下面是其中一项的节选，`1.1` 是需求，`1.2` 是本次匹配版本。

```json
{
  "service": "demo.arithmetic", "version": "1.1", "revision": 1,
  "bindings": [{"id": "b17", "provider": "demo.calculator.engine", "version": "1.2"}]
}
```

服务可见性变化时，`tenon.services_changed` 通知给出**完整新集合**。按同一实例、同一依赖的 `revision` 更新，不能把迟到的 `tenon.services` 查询结果覆盖到更新的通知上。旧绑定消失就停止使用；不能把在途调用偷偷转给新实例。

## 跟着消息走

每行是一条独立消息。消费者发给宿主：

```json
{"jsonrpc":"2.0","id":3,"method":"tenon.call","params":{"binding":"b17","method":"add","arguments":{"a":3,"b":5},"timeout_ms":3000}}
```

宿主核对许可和绑定，分配下游编号，填入真实调用者和剩余预算，再发给提供者：

```json
{"jsonrpc":"2.0","id":103,"method":"tenon.invoke","params":{"service":"demo.arithmetic","version":"1.2","method":"add","caller":{"module":"demo.calculator.ui","instance":"r8"},"arguments":{"a":3,"b":5},"timeout_ms":2998}}
```

提供者回复宿主，宿主再回复消费者：

```text
{"jsonrpc":"2.0","id":103,"result":8}
{"jsonrpc":"2.0","id":3,"result":8}
```

若提供者为了这次请求再调用下游，新的 `tenon.call` 在 `params.parent_id` 填 `103`，不是 `3`。父调用必须仍有效。`caller` 证明的是调用模块的身份，不是业务账号。

## 通道与故障

- stdin 读，stdout 写，每帧一个 UTF-8 JSON 对象加 LF，含 LF 最多 1 MiB。不要写 BOM、物理 CR、缩进换行或诊断日志。读取时就限制长度。
- 同一连接的两个方向分别递增分配请求 ID，范围 `1..9007199254740991`。响应可以乱序，`result` 与 `error` 只能有其一。无 ID 的通知不应答。
- 等待响应时仍要读其他请求。`tenon.cancel` 是尽力取消的通知，并不回滚已执行操作。`tenon.shutdown` 是需要答复的请求，清理后退出。
- 错误中 `execution=not_started` 表示有证据证明还没执行；`unknown` 表示无法确认。发生超时不代表写入失败，先核对业务状态。宿主不会自动重试业务调用。

[查看协议草案及当前实现约束](https://github.com/Echo-As-Record/tenon-host/blob/f219643ad5ac42f9b418a0eafac7bf1f1f4b4157/docs/protocol/README.md)
