# 软件包、模块与服务

如果你想给计算器更换一种更快的加法实现，是要换掉整个程序，还是只换算术服务的提供者？Tenon 允许两者分开：消费者依赖的是服务，不是某个可执行文件。

## 名字指的是什么

| 对象 | 示例 | 决定什么 |
| --- | --- | --- |
| Package | `demo.calculator` | 哪些程序一起安装、升级或卸载 |
| Module | `demo.calculator.engine` | 哪个程序可以单独启停、配置、授权 |
| Instance | 宿主每次启动分配 | 这次运行；重启后旧引用不可沿用 |
| Service | `demo.arithmetic` | 调用双方遵守的契约 |
| Method | `add` | 服务中的一次操作 |

名字的每段用 1–64 个 ASCII 字符，匹配 `[a-z][a-z0-9]*(?:_[a-z0-9]+)*`。显示名和版本不构成身份。更换包名会改变其中所有 Module ID，没有隐式授权或数据迁移。

## 读一份双模块清单

以下是清单示意，不是可直接安装的成品。两个入口应由开发者提供，语言可以不同。

```toml
manifest_version = 1
[package]
namespace = "demo"
id = "calculator"
version = "0.1.0"

[[modules]]
id = "engine"
version = "3.0.0"
protocol = "1.0"
command = ["./bin/engine"]
[modules.provides]
"demo.arithmetic" = ["1.2", "2.0"]

[[modules]]
id = "ui"
version = "0.1.0"
protocol = "1.0"
command = ["./bin/ui"]
[[modules.requires]]
service = "demo.arithmetic"
version = "1.1"
optional = false
```

- 根目录 `package.toml` 使用 UTF-8，至多 1 MiB。包和每个模块分别给出自己的 SemVer；`protocol` 指定确切的进程协议版本。
- `command` 第一项是包内相对入口；后续参数原样传递，不经 shell。不要把部署配置、密钥、`role` 或 `extensions` 放进清单。
- 服务要求 **同主版本，提供者次版本不低于要求**。这里 `1.1` 匹配 `1.2`，不匹配 `2.0`。每个提供者对每个主版本只列一个最高次版本。

## 声明不等于许可

安装受信包后，在前一篇定义的 `host` 命令环境中，管理员分别批准两端：

```bash
host grant demo.calculator.engine provide demo.arithmetic
host grant demo.calculator.ui consume demo.arithmetic
```

这两行只适用于已经安装计算器的运行根，不要对上一页的 `demo.hello` 照抄。还要启用模块。必要依赖缺少就绪提供者时，消费者不能正常就绪；可选依赖允许为空。

同包模块也要分别授权。宿主交付的绑定集合只包含获准、兼容且就绪的候选；多个提供者同时出现时，由消费者选一个。宿主不是操作系统沙箱，只运行你信任的代码。

## 配置放在哪里

每次初始化通过 `config` 取得部署配置快照。运行中修改部署文件不会热更新。通过 `resources` 取路径：持续保存的业务数据放 `data`，可以重建的内容放 `cache`，本次运行的临时文件放 `runtime`。不要把用户文档写入程序目录，也不要读取其他模块的私有表。

[下一步：沿着绑定追踪一次调用](./rpc.md)
