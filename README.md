# Tenon 与 Eupho 开发文档

[文档首页](https://eupho-project.github.io/docs/) · [Tenon 开发版](https://eupho-project.github.io/docs/tenon/dev/) · [Eupho 开发版](https://eupho-project.github.io/docs/eupho/dev/) · [当前构建来源](https://eupho-project.github.io/docs/sources.json)

## 去哪里改文档

| 修改内容 | 维护位置 |
| --- | --- |
| Tenon 快速开始、功能参考和通信协议 | [tenon-host](https://github.com/eupho-project/tenon-host/tree/dev/docs) |
| Tenon Python SDK | [SDK 说明](https://github.com/eupho-project/tenon-host/blob/dev/sdk/python/README.md) |
| Eupho 模块教程、设置、页面和测试 | [Eupho Server 开发者指南](https://github.com/eupho-project/eupho-server/tree/dev/docs/developer) |
| Eupho 标准服务、任务、应用和授权契约 | [Eupho Server 接入参考](https://github.com/eupho-project/eupho-server/tree/dev/docs/development) |
| 可运行的模板与模块测试 | [eupho-package-template](https://github.com/eupho-project/eupho-package-template/tree/dev) |
| 音频处理模块 | [eupho-audio](https://github.com/eupho-project/eupho-audio/tree/dev) |
| 首页、版本选择、主题、搜索、构建和发布 | 本仓库的 [site](site/)、[来源清单](sources.toml)、[装配器](tools/build.py) 和 [Pages 工作流](.github/workflows/pages.yml) |

教程和契约在软件仓库中用普通 GitHub Flavored Markdown 编写，首行用一级标题，正文用相对链接。修改已有文章不必再改本站。新增页面或改路径时更新来源清单的白名单；保留页面键可维持网址和跨版本跳转。不要把整个目录、内部决策、运维记录或可执行组件加入白名单。

Tenon 的侧栏和概览共用 `tenon.groups`，分组中的页面键与 `tenon.pages` 顺序一致。每个提交以 `docs/guide/README.md` 为新版入口；仅当它不存在且有 `docs/developer/README.md` 时，整套使用 `tenon.legacy_pages`。旧版最多收录原 9 页，新版缺页不从旧路径补齐。没有文章的分组不显示。

## 发布与版本

- 站点只从 `main` 发布，也能手动运行 `Publish docs`。PR 和 fork 只检查。`/docs/eupho/` 进入默认版本。早期 `/docs/dev/`、版本说明和 Tenon 教程入口仍可用，跳转时保留查询参数和锚点。
- GitHub Actions 每小时第 23 分钟检查两个公开上游的 `main`、`dev` 和 Git 标签。仅当当前站点的 `sources.json` 与本轮完整提交号及本站修订一致时跳过安装、构建和部署。首次发布或无法取得清单时正常构建。每轮只解析一次，构建不再追随移动的分支。无需向上游分发跨仓库写入凭据。实际执行时间取决于 GitHub 排队情况。
- 只读取 `main`、`dev` 两个分支和标签指向的提交。打标不意味着收录相应功能分支的最新内容。支持轻量标签、附注标签、预发布和自定义标签。不要移动或删除已发布的标签。
- `dev` 必须具备全部配置页面。`main` 或标签没有软件清单或公开指南入口时，不从其他版本补文章。分支标为“暂无文档”，不可用的标签不列入菜单。切换时优先保留当前文章和章节，缺页则进入目标版本概览。
- 默认顺序：与软件清单版本一致的最新 `v主.次.补丁` 正式版 → 可用 `main` → `dev`。正式标签与软件版本不符时跳过。其他标签不作为默认入口，使用独立的 `tags/` 路径，避免和分支重名。
- Eupho 的配套 Tenon 链接取自该版本 `pyproject.toml` 的 `tenon-module-sdk.rev`。只有完整提交一致才跳到站内对应版本，否则打开该提交的 GitHub 文档，不按版本号猜测。站内相对链接指向同版文章，未收录的文件指向该源码提交。
- 仅信任配置的两个上游及其发布者。格式检查不是安全沙箱。部署任务单独拥有 Pages 写权限；抓取、校验或构建失败不会覆盖现有站点。`sources.json` 记录构建输入，包括发现但不符合收录条件的标签，实际版本以站内列表为准。

GitHub 组织为 [Eupho](https://github.com/eupho-project)。构建只使用 [装配器](tools/build.py) 的 `GITHUB_OWNER` 选择上游和生成 GitHub 链接，工作流的仓库所有者只用于定位当前 Pages 清单。Eupho 的 Tenon SDK 来源必须是 `https://github.com/eupho-project/tenon-host.git`，并指定完整的 40 位小写十六进制提交号。来源或提交号不符会中止构建。文章中的外部链接保持原样。

## 本地构建

准备 Git、Python 3.11+、Node.js 22 或 24 和 npm。在干净目录执行：

```sh
npm ci --ignore-scripts
python3 -B -m unittest discover -s tests -v
npm run build
npm run preview
```

打开 `http://127.0.0.1:4173/docs/`。输出目录必须不存在。若要保留旧结果并复用已解析修订，可在另一个新目录构建：

```sh
python3 tools/build.py --resolve plan.json
python3 tools/build.py preview-next/docs --base /docs/ --plan plan.json
```

首次运行需要网络。离线时给两个命令都加 `--repos /本机源码目录`，其中 `tenon/`、`eupho/` 是含本地 `dev`、`main`、标签和相应 Git 对象的仓库。使用已核对的构建来源文件作为 `--plan` 时无需再查询分支。工作树里未提交的更改不会进入成品。
