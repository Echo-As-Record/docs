# 个人设置与数据权限

同一个统计应用，甲只看每天总数，乙还想看每种记录各有几条。两个人可以使用同一份程序，分别保存自己的偏好，不必为此启动两个应用进程。

## 声明一个开关

处理器和应用都可在 `describe({})` 的返回对象中加入 `settings`。下面是每日记录统计的声明片段，不包含任何用户的当前值。

```json
{
  "settings": {
    "type": "object",
    "properties": {
      "by_type": {"type":"boolean", "title":"显示每种记录的条数", "default":false}
    },
    "additionalProperties": false
  }
}
```

不提供设置时省略 `settings`，不要传 `null`。声明是一个扁平对象，含 1–32 个字段。每项有 `type`、`title` 和 `default`，类型可选布尔、整数、有限数值或字符串，可用 `enum` 限制候选。完整声明至多 16 KiB，完整值至多 8 KiB。

## 在一次调用中使用

处理器收到的是任务领取时的 `start.settings`，应用收到的是本次 `call.settings`。把值放在本次任务或查询里，不要写到进程全局变量。同一时刻另一位用户的调用可能带着相反的值。

```python
# 查询开始时保存快照，而不是在每一页重新读取偏好。
self.by_type = settings["by_type"]
```

个人设置由 Core 按账号与模块保存。客户端读取当前修订，再以 `base_settings_revision` 和完整 `settings` 提交更新。`409 settings-conflict` 要重读，不能用授权或应用修订替代它。

## 三类信息分别放在哪里

| 内容 | 归属 |
| --- | --- |
| 部署者选择的程序路径、运行参数 | Tenon 部署配置，初始化时读取 |
| 本人是否展开类型统计 | Core 个人设置，随调用交付 |
| 某一天的清单和草稿 | 应用及客户端的业务数据，不放在设置里 |

**设置永远不授予数据权限。** 打开明细不意味着取得 `records.read`。撤权和停用不删除偏好；声明改变或撤下会让旧值失效。调整默认值或字段标题前也要考虑此影响。

[查看声明的完整约束](https://github.com/Echo-As-Record/Echo-As-Record/blob/2932cb316a3a4157d30d8066cd13e9b9d059af41/docs/development/role-services.md#个人业务设置声明)
