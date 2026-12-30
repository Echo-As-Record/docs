# Tenon、Eupho Core 与 Eupho Formats 文档

[文档首页](https://eupho-project.github.io/docs/) · [Tenon 开发版](https://eupho-project.github.io/docs/tenon/dev/) · [Eupho Core 开发版](https://eupho-project.github.io/docs/eupho/dev/) · [Eupho Formats 开发版](https://eupho-project.github.io/docs/formats/dev/) · [当前构建来源](https://eupho-project.github.io/docs/sources.json)

## 去哪里改文档

| 修改内容 | 维护位置 |
| --- | --- |
| Tenon 使用、部署、协议、SDK、贡献指南和架构设计 | [tenon-host 文档目录](https://github.com/eupho-project/tenon-host/tree/dev/docs) |
| Eupho Core 部署、模块开发、模块协议、HTTP API 和 Core 开发 | [Eupho 文档站](https://eupho-project.github.io/docs/eupho/) · [Server 文档源目录](https://github.com/eupho-project/eupho-server/tree/dev/docs) |
| Eupho Formats 通用约定、兼容性、AI 对话格式和贡献指南 | [Formats 文档站](https://eupho-project.github.io/docs/formats/) · [eupho-formats 文档源目录](https://github.com/eupho-project/eupho-formats/tree/dev/docs) |
| 可运行的模板与模块测试 | [eupho-package-template](https://github.com/eupho-project/eupho-package-template/tree/dev) |
| 音频处理模块 | [eupho-audio](https://github.com/eupho-project/eupho-audio/tree/dev) |
| 首页、版本选择、主题、搜索、构建和发布 | 本仓库的 [site](site/)、[来源清单](sources.toml)、[装配器](tools/build.py) 和 [Pages 工作流](.github/workflows/pages.yml) |

教程和契约在软件仓库中用普通 GitHub Flavored Markdown 编写，首行用一级标题，正文用相对链接。修改已有文章不必再改本站。新增页面或改路径时更新来源清单的白名单；保留页面键可维持网址和跨版本跳转。不要把可执行组件、凭据或私有运维记录加入清单。

Tenon、Eupho Core 和 Eupho Formats 的正文只在各自上游的 `docs/` 目录维护。除各仓库根 README 外，所有 Markdown 正文都应在相应项目的 `pages` 中登记，按 `groups` 的顺序编排。分组只用于侧栏，不要求仓库首页逐篇链接。Eupho Core 文档尚未定稿，跨仓库导航建议引用[默认入口](https://eupho-project.github.io/docs/eupho/)或[开发版入口](https://eupho-project.github.io/docs/eupho/dev/)，历史依据仍用固定提交。

Eupho Formats 首次收录只需 `dev`，不要求 `main` 或标签。版本读取同一提交的 `pyproject.toml` 中的 `project.version`，不是某项格式规范的版本号。首页为 `docs/guide/README.md`，九篇文章按「开始使用」「AI 对话」「参与标准制定」分组。站内链接使用页面键而不是源码目录，例如 `docs/ai-conversation/specification.md` 对应 `/docs/formats/dev/specification.html`。文章之间仍用相对 `.md` 链接。搜索只覆盖当前项目的当前版本。

站点根目录只显示[项目选择器](site/.vitepress/theme/ProjectPicker.vue)。每个项目及历史快照的 `index` 页面键直接对应上游介绍文章，既作为版本首页也作为侧栏首篇，站点不再维护单独的概览正文。原 `intro.html` 地址跳转到同版首页，保留查询参数和锚点。

每个提交按自己的目录结构选择一套清单，不逐页混用。三个项目的 `pages` 均以 `docs/guide/README.md` 为入口。只有 Tenon 和 Eupho Core 兼容以 `docs/developer/README.md` 为入口的 `legacy_pages`。Tenon 另有一套 `previous_pages`，用于已采用新入口但 SDK 说明仍在 `sdk/python/README.md` 的版本。SDK 文章沿用 `python` 页面键。缺少对应文章时不显示快捷入口，空分组自动隐藏。

## 发布与版本

- 站点只从 `main` 发布，也能手动运行 `Publish docs`。PR 和 fork 只检查。`/docs/tenon/`、`/docs/eupho/`、`/docs/formats/` 分别进入默认版本。早期 `/docs/dev/`、版本说明和 Tenon 教程入口仍可用，跳转时保留查询参数和锚点。
- GitHub Actions 每小时第 23 分钟检查三个公开上游的 `main`、`dev` 和 Git 标签。仅当当前站点的 `sources.json` 与本轮完整提交号及本站修订一致时跳过安装、构建和部署。首次发布或无法取得清单时正常构建。每轮只解析一次，构建不再追随移动的分支。无需向上游分发跨仓库写入凭据。实际执行时间取决于 GitHub 排队情况。
- 只读取 `main`、`dev` 两个分支和标签指向的提交。打标不意味着收录相应功能分支的最新内容。支持轻量标签、附注标签、预发布和自定义标签。不要移动或删除已发布的标签。
- `dev` 必须具备全部配置页面。`main` 或标签没有软件清单或公开指南入口时，不从其他版本补文章。分支标为“暂无文档”，不可用的标签不列入菜单。切换时优先保留当前文章和章节，缺页则进入目标版本的介绍文章。
- 默认顺序：与软件清单版本一致的最新 `v主.次.补丁` 正式版 → 可用 `main` → `dev`。正式标签与软件版本不符时跳过。其他标签不作为默认入口，使用独立的 `tags/` 路径，避免和分支重名。
- Eupho Core 的配套 Tenon 链接取自该版本 `pyproject.toml` 的 `tenon-module-sdk.rev`。只有完整提交一致才跳到站内对应版本，否则打开该提交的 GitHub 文档，不按版本号猜测。站内相对链接指向同版文章，未收录的文件指向该源码提交。
- 正文仅信任配置的三个上游及其发布者。客户端只使用经审核的公开快照。格式检查不是安全沙箱。部署任务单独拥有 Pages 写权限；抓取、校验或构建失败不会覆盖现有站点。`sources.json` 记录构建输入，包括上游固定提交、客户端映射摘要和发现但不符合收录条件的标签。核实发布时，检查线上清单、版本列表和实际页面，不能仅凭上游文件存在就判断已发布。

GitHub 组织为 [Eupho](https://github.com/eupho-project)。构建只使用 [装配器](tools/build.py) 的 `GITHUB_OWNER` 选择上游和生成 GitHub 链接，工作流的仓库所有者只用于定位当前 Pages 清单。Eupho Core 的 Tenon SDK 来源必须是 `https://github.com/eupho-project/tenon-host.git`，并指定完整的 40 位小写十六进制提交号。来源或提交号不符会中止构建。文章中的外部链接保持原样。

## 客户端功能对照

[Eupho #173](https://github.com/eupho-project/eupho-server/issues/173) 首版只在 **Eupho 开发版 → HTTP API → 客户端功能对照** 汇总。Server `dev` 在 `docs/api/operations.toml` 提供默认 OpenAPI 派生的操作索引；没有索引的旧快照不生成该页。[Phone 公开快照](coverage/phone.toml) 来自议题正文的 `1.1.0+263` 自查表。站点只从本仓读取经审核的快照，不访问客户端仓库，不执行客户端代码。按 API 版本、方法和路径匹配，参数名不同的 `{id}`、`{record_id}` 等价。

更新时由客户端负责人提供可以公开的映射，向本站提 PR，同步[登记快照日期和公开来源](tools/coverage_data.py)。Desktop 也可以按同一格式接入。客户端的代码变动不会自动更新快照。示例：

```toml
schema_version = 1
api_version = "dev0-3"
# 可选：client_version = "1.1.0+263"

[[operations]]
method = "GET"
path = "/processing"
status = "partial"
entrances = ["开发者模式 → 上传情况 → 选择原件"]
limitations = ["尚无跨原件筛选"]
references = ["https://github.com/eupho-project/eupho-server/issues/171"]
```

- 方法大写，路径省略 `/api/dev0-3`，不含查询串。每项只写一次。`implemented`、`partial` 需有非空入口数组，自动调用也注明场景。`partial` 还需非空限制数组。`missing` 表示预期需要但未做，`not_applicable` 表示本端不需要。可选 `description`、`since` 为说明和首次支持版本字符串，`references` 为 GitHub HTTPS 链接数组。单个文本不超过 1024 字符。
- 未列出的操作标为「未对照」。未登记的客户端不参与统计。服务端已删除但端侧仍引用的操作另列复核；弃用操作保留标记。版本不符、重复项、格式错误、非普通文件、超过 256 KiB 或读取失败时停止构建，保留上次发布。实现状态不是验收证据。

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

首次安装依赖需要网络。离线构建时给上面两个命令都加 `--repos /本机源码目录`，其中 `tenon/`、`eupho/`、`formats/` 是 Git 仓库。解析时各仓库都要有本地 `dev` 分支；`main` 和标签按实际情况提供。使用已核对的构建来源文件作为 `--plan` 时无需再查询分支，但须备齐三个项目的相应 Git 对象。旧的双项目清单需重新解析。工作树里未提交的更改不会进入成品。
