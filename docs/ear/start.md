# 修改第一个处理器

给文本统计加一项输出：输入 `你好，Ear`，让记录显示 **字符数：6，字节数：12**。这两个数字分别来自解码后的文本和收到的原始字节。整个练习在本机完成，不需要账号、服务端、Docker 或 SDK。

如果你要做的是带页面的功能，可以直接看[开发应用](./apps.md)。

## 取得可复现的模板

在 Linux 上准备 Git、Python 3.11+（含 SQLite）和 GNU `env`。以下操作在一个新的工作目录进行；首次获取源码需要网络。

```bash
git clone https://github.com/Echo-As-Record/ear-package-template.git samples
git -C samples checkout -b learn-count 1dc0d49703f33da09ede2912b5fcf32066ef48de
cd samples
python3 -ISB -m unittest discover -s tests -v
```

在这个版本应看到 `Ran 28 tests` 和 `OK`。测试会启动实际模块进程，以合成输入模拟宿主，不会把原件上传到服务器。

## 找到要改的文件

根目录只有一份 `package.toml`。三个模块一起安装，但各有自己的进程、数据和许可。一个模块只承担一种 Ear 业务角色。

| 想实现的功能 | 起点 | 接口 |
| --- | --- | --- |
| 从一份原件生成记录 | `modules/text_count/processor.py` | `ear.processor` |
| 让用户编辑私有文档 | `modules/daylist/daylist.py` | `ear.app` |
| 读取本人记录并展示统计 | `modules/record_count/counts.py` | `ear.app` + `ear.context` |

本次只改第一个模块的 `process`。同目录的 `main.py` 已经负责握手、读流、回执和提交。不要把 `len(text)` 用作输入回执的字节数。

## 先改期望，再改业务

在 `tests/test_text_count.py` 的 `test_unicode_count_and_single_source` 和 `tests/live.py` 中，分别把预期的 `字符数：6` 换成 `字符数：6，字节数：12`。先运行这条命令，确认 Unicode 用例报告了新旧文本的差异：

```bash
python3 -ISB -m unittest discover -s tests -p test_text_count.py
```

然后在 `modules/text_count/processor.py` 返回的记录中，只替换 `content` 这一行：

```python
"content": f"字符数：{len(text)}，字节数：{len(data)}",
```

这里 `len(text)` 数的是 Unicode 码点，`len(data)` 数的是 UTF-8 字节。“你”“好”和全角逗号各占 3 字节，`Ear` 共占 3 字节。空文件仍然返回空列表。输出仍是一条纯文本 `character_count` 记录，不必增设服务或修改协议。

## 重新测试并装配

```bash
python3 -ISB -m unittest discover -s tests -v
python3 -ISB tools/pack.py dist
```

现在应再次全部通过。`dist` 必须事先不存在，成品里只有根清单和 `modules/` 下的运行文件。交付的是这个成品目录，不是仓库根目录。

::: tip 发布自己的包之前
改用自己的命名空间和包名，按改动更新软件版本。不要在已有实例里用教学包身份替换别人的安装。这里完成的是离线验证；[用 Core 检查成品](./check.md)才能验证真实准入与调用。
:::

[查看一次任务的完整顺序](./processor.md) · [查看固定版业务源文件](https://github.com/Echo-As-Record/ear-package-template/blob/1dc0d49703f33da09ede2912b5fcf32066ef48de/modules/text_count/processor.py)
