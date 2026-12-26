# Tenon 与 Ear 开发文档

[在线阅读 · main](https://echo-as-record.github.io/docs/) · [开发预览 · dev](https://echo-as-record.github.io/docs/dev/)

面向使用 Tenon 构建软件的开发者和 Ear 功能模块作者。本站使用 VitePress 生成中文教程和外部契约导读，不收录 ADR、内部实现和部署记录。

## 分支发布

`main` 是默认阅读版，`dev` 是开发预览版。右上角切换的是文档仓库的分支，不是 Tenon 或 Ear 的软件版本。两版各自使用本分支的页面、锁文件和搜索索引。切换时保留当前文章和锚点；另一分支没有该文章时返回该分支首页。

向 `main` 推送或 `dev` 推送通过检查后，由默认分支的 [Pages 工作流](.github/workflows/pages.yml) 重新构建两版并一次发布。PR 只做构建检查，不发布。只有部署任务持有 Pages 写权限。保留 `dev/` 路径供预览版使用。

## 本地构建

使用 Node.js 22 或 24 和 npm，在此目录运行：

```sh
npm ci
npm run build
npm run preview
```

以终端输出的本机地址为准。编辑时可运行 `npm run dev`。静态站点产物在 `docs/.vitepress/dist/`。若使用子路径托管，构建前设置带首尾斜杠的 `DOCS_BASE`，例如 `DOCS_BASE=/docs/ npm run build`。不需要 Ear、Tenon 或数据库就能阅读和构建站点。

## 软件项目版预览（D1，本地）

与上面的线上原型分开构建。这里的 `dev` 指各软件仓库的开发快照，和本站的 Git 分支无关。需要 Python 3.11+、Git 和前面安装的 VitePress 依赖。在仓库根运行：

```sh
python3 -B -m unittest discover -s tests -v
python3 tools/build.py ./preview/docs --base /docs/
```

成品是 `preview/docs/`，可把 `preview/` 作为本机静态预览的根目录，打开 `/docs/`。输出目录须事先不存在。要部署在站点根路径，省略 `--base`。没有改动现有 Pages 的发布方式。

- [来源清单](sources.toml)按项目列出完整 Git 提交、版本标签和页面白名单，第一项为默认入口。版本号取该提交的软件清单，不根据分支名推断。默认从公开仓库取固定提交；离线时可传 `--repos /本机源码目录`，其中 `tenon/`、`ear/` 是包含这些提交的 Git 仓库，未提交的改动不会进入站点。
- 新增版本时在对应项目的 `editions` 中增加 `{ label = "版本标签", commit = "完整提交号" }`。如目录不同，可在该项单独给出 `pages` 映射。保持页面键不变即可跨版本跳转。没有对应文章时回到该版本概览。只有一个版本时不显示空选择器。
- 上游只维护普通 GFM，首行用一级标题。站点只装配受审的 Markdown；同版白名单内相对链接留在站内，其他源码链接指向该提交的 GitHub 页面。不得把整个上游目录、ADR、构建脚本或 VitePress 组件放进白名单。构建输入必须来自可信修订，格式检查不提供沙箱。
- 目前借用两个项目已有的公开契约验证装配。后续整理指南时，改映射而不复制正文。自动发现发行 Tag、按依赖修订配对和线上切换不在 D1 范围内。

## 内容维护

- [Tenon 入门](docs/tenon/start.md) 不依赖 Ear。[Ear 入门](docs/ear/start.md) 在离线阶段不依赖宿主或账号。
- [版本对照](docs/versions.md) 记录开发基线。更新时同步检查教程中的 Git 修订、源码链接、CLI 和测试结果，不能用当前分支名替代固定版本。
- 站点引用上游协议及机器定义，不另建 Schema 副本。教程的动手修改只在独立实验目录执行；不要操作用户实例。
- 发布前验证所有页面的内部链接、中文搜索、窄屏和深色模式，并复现实例。页面源文件放在 `docs/`，导航在 `docs/.vitepress/config.mts`。
