# 让第一个模块就绪

先做一件可以直接观察的事：把一个 Python 进程交给 Tenon，看到它进入就绪状态，再让它干净退出。这个模块不提供服务，不需要授权，也不需要 Ear。

## 构建宿主

在 Linux 上准备 Git、rustup、C 链接器和 `/usr/bin/python3`（3.11+）。用普通用户在一个新工作目录里操作。下面各步沿用同一个 Bash 终端。

```bash
set -eu
git clone https://github.com/Echo-As-Record/tenon-host.git host
git -C host checkout --detach f219643ad5ac42f9b418a0eafac7bf1f1f4b4157
(cd host && cargo build --release --locked)
TENON="$PWD/host/target/release/tenon"
"$TENON" --version
mkdir hello
```

应看到 `tenon 0.1.0`。进入 `host` 构建是为了让 rustup 使用项目固定的 Rust 1.91.1。已经有[同一修订](../versions.md)的二进制时，只需设置 `TENON` 并新建 `hello` 目录。

## 声明一个本地包

将下面内容保存为 `hello/package.toml`。宿主会用 `demo.hello.worker` 称呼这个模块，而不是用脚本名。

```toml
manifest_version = 1

[package]
namespace = "demo"
id = "hello"
version = "0.1.0"

[[modules]]
id = "worker"
version = "0.1.0"
protocol = "1.0"
command = ["./worker.py"]
```

## 完成两次握手

保存为 `hello/worker.py`。宿主先问「能接受这份启动参数吗？」模块回复后，再主动通知宿主「我准备好了」，并等待确认。这是两个方向的请求，即使编号恰好都是 `1`，也不能省去其中一次应答。

```python
#!/usr/bin/python3 -ISB
import json
import sys


def send(**fields):
    print(json.dumps({"jsonrpc": "2.0", **fields}), flush=True)


def read():
    line = sys.stdin.buffer.readline(1024 * 1024 + 1)
    if not line:
        raise SystemExit(0)
    if len(line) > 1024 * 1024 or not line.endswith(b"\n") or b"\r" in line:
        raise ValueError("invalid frame")
    return json.loads(line.decode("utf-8"))


init = read()
if init["method"] != "tenon.initialize" or init["params"]["protocol"] != "1.0":
    raise SystemExit(1)
send(id=init["id"], result={})
send(id=1, method="tenon.ready", params={})

while True:
    msg = read()
    if msg.get("method") == "tenon.shutdown":
        send(id=msg["id"], result={})
        break
    if "method" not in msg and msg["id"] == 1:
        if "error" in msg:
            raise SystemExit(1)
        continue
    if "id" in msg:
        send(id=msg["id"], error={"code": -32601, "message": "Unknown method"})
```

这里仅实现无服务模块所需的生命周期。`stdout` 专用于协议，不能再用 `print` 写启动提示。真正的服务还要处理并发请求和取消，见[一次 RPC](./rpc.md)。

## 检查与安装

```bash
chmod 700 hello/worker.py
mkdir -m 700 runtime
host() { "$TENON" --root "$PWD/runtime" "$@"; }
host inspect "$PWD/hello"
```

确认输出列出了 `demo.hello.worker`。检查包中只有你写的两个文件，核对入口和来源后，手动粘贴 `fingerprint=` 右侧的完整值（包括 `sha256-v1:`）。指纹能锁定已审阅的内容，不能判断程序是否值得信任。

```bash
read -r -p '已核对的整包指纹：' APPROVED
host install "$PWD/hello" --approve --expected-fingerprint "${APPROVED:?}"
host enable demo.hello.worker
host run
```

## 观察运行状态

等宿主启动后，在**当前管理终端**输入 `status` 并回车。看到 `demo.hello.worker Ready`，就说明握手已完成。接着输入 `stop`。此时才会回到 Bash；不要另开一个进程管理同一运行根。

| 现象 | 优先检查 |
| --- | --- |
| 检查包时找不到入口 | 清单路径相对包根；确认文件名、执行权限和第一行解释器 |
| 安装后没有启动 | 安装、启用、运行是三个动作，确认启用时用了完整模块 ID |
| 启动后一直未就绪 | 检查请求与响应方向、LF、刷新，以及 stdout 上是否混入日志 |

这个进程目前不接收业务请求。接下来了解[怎样声明服务并获得绑定](./package.md)。
