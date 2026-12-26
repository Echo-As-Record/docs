# 用 Core 检查成品

离线测试验证了自己的代码，但不能证明 Core 会接纳这个模块。下面用 `ear_check` 检查[入门教程](./start.md)生成的 `dist`。不连接已有实例，不需要真实账号。

## 准备环境

使用非 root 的 Linux 开发账号。准备 Git、uv、Python 3.14、[配套的 Tenon 构建](https://github.com/Echo-As-Record/tenon-host/blob/f219643ad5ac42f9b418a0eafac7bf1f1f4b4157/CONTRIBUTING.md#本地构建)（提交 `f219643`） 和本机 Docker。先在模板根目录执行，设置 `TENON` 为宿主可执行文件的绝对路径。

```bash
: "${TENON:?请先设置 Tenon 绝对路径}"
PKG="$PWD/dist"
test -f "$PKG/package.toml"
cd ..
git clone https://github.com/Echo-As-Record/Echo-As-Record.git core
git -C core checkout --detach 2932cb316a3a4157d30d8066cd13e9b9d059af41
cd core
uv sync --locked --python 3.14
uv run --locked python -m tools.ear_check package "$PKG" --tenon "$TENON"
```

检查工具需要开发依赖，不要加 `--no-dev`。静态检查会列出三个模块、对应角色和整包指纹，但不执行模块代码。

## 选一个模块运行

动态检查会执行整个受信包中的目标模块，并在本机临时启动宿主、Core 和无网络的 PostgreSQL。**它不是沙箱。** 核对来源、脚本、运行依赖与交付内容后，手动粘贴包含 `sha256-v1:` 的完整指纹。成品一旦变化就要重新核对。

```bash
docker pull postgres:17-alpine
read -r -p '已审阅的完整指纹：' APPROVED
check() {
  uv run --locked python -m tools.ear_check "$1" "$PKG" \
    --tenon "$TENON" --approve "${APPROVED:?}" --module "$2" "${@:3}"
}
```

以下 Bash 命令按需运行，使用模板的完整模块身份。改过身份时同步替换对应参数。

```bash
# 从一份合成笔记生成记录。不要把样本放进已审阅的包里。
SAMPLE=$(mktemp)
printf '你好，Ear' > "$SAMPLE"
check processor example.samples.text_count --input "$SAMPLE" --type text_note --media-type text/plain

# 检查默认页面、index 与 load；不会替你验证保存和删除。
check app example.samples.daylist

# 仅在临时合成账号中允许读取记录。
check app example.samples.record_count --allow-records
```

处理器不带 `--input` 时只检查准入。带样本时文件不超过 16 MiB，成功生成一条记录也不能证明统计数字正确；回到离线用例检查正文。完成后清理自己创建的临时样本。

## 从哪一步排查

| 现象 | 下一步 |
| --- | --- |
| `package` 失败 | 检查根清单、入口路径、文件权限和服务主版本 |
| 进程就绪但目录没有模块 | 核对两端服务许可、`describe` 响应、角色是否唯一 |
| 处理器未生成记录 | 区分只验准入、输入不匹配、正常零条、打回和失败 |
| 统计应用拒绝读取 | 核对方法 `needs`、应用声明、用户授权和临时检查选项 |

需要验证整包协作、并发编辑和重启后读回时，再执行[模板集成测试](https://github.com/Echo-As-Record/ear-package-template/blob/1dc0d49703f33da09ede2912b5fcf32066ef48de/docs/testing.md#本机临时实例)。
