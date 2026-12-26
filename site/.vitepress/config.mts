import { readFileSync } from 'node:fs'
import { basename, posix } from 'node:path'
import { defineConfig } from 'vitepress'
import prototype from '../../docs/.vitepress/config.mts'

const { source, output, current, projects, versions, base } = JSON.parse(
  readFileSync(process.env.SITE_BUILD!, 'utf8')
)
const prefix = current?.path ?? ''
const pages = Object.entries<{ file: string; title: string }>(current?.pages ?? {})
const routes = new Map(pages.map(([key, page]) => [page.file, key]))

export default defineConfig({
  lang: 'zh-CN',
  title: current ? `${current.name} · ${current.label}` : 'Tenon 与 Ear',
  srcDir: source,
  outDir: output + '/' + prefix,
  base: base + prefix,
  themeConfig: {
    ...prototype.themeConfig,
    branch: undefined,
    branchRoot: undefined,
    siteRoot: base,
    projects, current, versions,
    nav: [],
    siteTitle: current?.name ?? 'Tenon / Ear 开发文档',
    search: current ? prototype.themeConfig?.search : undefined,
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
            if (!url || /^(?:[a-z]+:|\/|#)/i.test(url)) continue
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
