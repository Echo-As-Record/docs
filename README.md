# Tenon 与 Ear 开发文档

[文档首页](https://echo-as-record.github.io/docs/) · [Tenon](https://echo-as-record.github.io/docs/tenon/dev/) · [Ear 功能模块](https://echo-as-record.github.io/docs/ear/dev/)

## 更新与发布

本站只维护 `main` 一条发布线。修改、验证后直接推送到 `main`，[GitHub Actions](.github/workflows/pages.yml) 会构建全部项目并一次性发布 GitHub Pages。也可在 `main` 手动触发。PR 只检查，不部署。旧的 `/docs/dev/` 地址只做兼容跳转。

站内的 `dev` 是 **Tenon 或 Ear 各自的软件开发快照**，不代表文档仓库分支。每个项目独立生成目录、页面和搜索索引。只有一个版本时显示标签，有多个版本时可以切换文章；目标版本没有该文时返回该版本的概览。

## 维护内容

- 在软件仓库中随代码维护普通 GitHub Flavored Markdown。一级标题放在首行，使用相对链接，不依赖站点组件或指令。ADR、TODO、内部维护记录不作为站内正文发布。
- 在[来源清单](sources.toml)中更新相应项目的受审提交和页面白名单。版本号取自软件本身。上游仓库推送不会直接改变线上内容；文档站更新固定提交并推送 `main` 后才会发布。
- 每个项目的 `editions` 第一项为默认版本。新增版本可在该项用 `pages` 覆盖文件映射，稳定的页面键用于跨版本导航。指向未收录文件的相对链接会打开上游相同提交的 GitHub 页面。
- Tenon 开发指南从 `tenon-host` 读取。Ear 的契约从 Core 读取，迁移完成前，现有入门教程和[配套版本](docs/versions.md)由 `ear.guides` 补充，并单独标注教程原文来源。

## 构建与预览

准备 Git、Python 3.11+、Node.js 22 或 24、npm。首次构建需要网络；只构建可信来源，静态站生成器不是沙箱。

```sh
npm ci --ignore-scripts
python3 -B -m unittest discover -s tests -v
npm run build
npm run preview
```

在浏览器打开 `http://127.0.0.1:4173/docs/`。构建不覆盖已有目录。需要保留之前的结果时，给装配器指定新目录，例如 `python3 tools/build.py preview-next/docs --base /docs/`，再以 `preview-next/` 为静态根目录预览。

离线装配时，在安装前端依赖后给装配器传 `--repos /本机源码目录`，其中 `tenon/`、`ear/` 是包含受审提交的 Git 仓库；未提交的上游修改不会进入成品。省略 `--base` 时生成适用于站点根路径的版本。
