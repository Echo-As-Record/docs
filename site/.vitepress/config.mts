import { readFileSync } from 'node:fs'
import { basename, posix } from 'node:path'
import { defineConfig } from 'vitepress'

const { source, output, current, projects, versions, base, siteRepo, legacyRepos } = JSON.parse(
  readFileSync(process.env.SITE_BUILD!, 'utf8')
)
const prefix = current?.path ?? ''
const pages = Object.entries<{ file: string; title: string }>(current?.pages ?? {})
const routes = new Map(pages.map(([key, page]) => [page.file, key]))

export default defineConfig({
  lang: 'zh-CN',
  title: current ? `${current.name} · ${current.label}` : 'Tenon 与 Eupho',
  srcDir: source,
  outDir: output + '/' + prefix,
  base: base + prefix,
  themeConfig: {
    docFooter: { prev: '上一篇', next: '下一篇' },
    outline: { label: '本页目录' },
    sidebarMenuLabel: '文档目录', returnToTopLabel: '返回顶部',
    darkModeSwitchLabel: '外观', darkModeSwitchTitle: '切换至深色模式',
    lightModeSwitchTitle: '切换至浅色模式', skipToContentLabel: '跳至正文',
    socialLinks: [{ icon: 'github', link: siteRepo }],
    siteRoot: base,
    projects, current, versions,
    nav: [],
    siteTitle: current?.name ?? 'Tenon / Eupho 开发文档',
    search: current ? { provider: 'local', options: {
      miniSearch: { options: {
        tokenize: (text) => text.toLowerCase().match(/[\p{Script=Han}]|[a-z0-9_]+/gu) || [],
      }, searchOptions: { combineWith: 'AND' } },
      translations: {
        button: { buttonText: '搜索文档', buttonAriaLabel: '搜索文档' },
        modal: {
          displayDetails: '显示详情', resetButtonTitle: '清除', noResultsText: '没有找到相关内容',
          footer: { selectText: '打开', navigateText: '选择', closeText: '关闭' },
        },
      },
    } } : undefined,
    sidebar: current ? [{ text: current.name, items: [
      { text: '概览', link: '/' },
      ...pages.map(([key, page]) => ({ text: page.title, link: '/' + key }))
    ] }] : false,
  },
  markdown: {
    // Match the upstream GFM links: “安装、升级与恢复” → “安装升级与恢复”.
    anchor: {
      slugify: title => title.toLowerCase().replace(/[^\p{L}\p{M}\p{N}_ -]/gu, '').replace(/ /g, '-'),
    },
    config(md) {
      if (!current) return
      // The local overview is a Vue template. Upstream articles are plain Markdown.
      md.core.ruler.before('block', 'plain-articles', ({ env }) => {
        const key = basename(env.relativePath || env.path || '', '.md')
        md.options.html = key === 'index'
      })
      // Rewrite parsed links, never code samples. Unlisted files stay on GitHub.
      md.core.ruler.after('inline', 'source-links', ({ tokens, env }) => {
        const key = basename(env.relativePath || env.path || '', '.md')
        const file = current.pages[key]?.file
        if (!file) return
        for (const token of tokens) {
          for (const link of token.children ?? []) {
            if (link.type !== 'link_open' && link.type !== 'image') continue
            const attr = link.type === 'image' ? 'src' : 'href'
            const url = link.attrGet(attr)
            if (!url) continue
            const repo = url.match(/^https:\/\/github\.com\/[^/?#]+\/[^/?#]+/)?.[0]
            if (repo && legacyRepos[repo]) {
              link.attrSet(attr, legacyRepos[repo] + url.slice(repo.length))
              continue
            }
            if (/^(?:[a-z]+:|\/|#)/i.test(url)) continue
            const [target] = url.split(/[?#]/)
            const path = posix.join(posix.dirname(file), decodeURI(target))
            if (path.startsWith('../')) throw Error(`Link outside ${file}: ${url}`)
            const route = routes.get(path)
            const kind = link.type === 'image' ? 'raw' : path.endsWith('/') ? 'tree' : 'blob'
            const dest = route ? `./${route}.md` : `${current.repo}/${kind}/${current.commit}/${encodeURI(path)}`
            link.attrSet(attr, dest + url.slice(target.length))
          }
        }
      })
    },
  },
})
