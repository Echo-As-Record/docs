import { defineConfig } from 'vitepress'

const branch = process.env.DOCS_BRANCH
const base = process.env.DOCS_BASE || '/'

export default defineConfig({
  lang: 'zh-CN',
  title: 'Tenon 与 Ear',
  description: '从运行第一个本地模块，到为 Ear 开发处理器和应用。',
  base: branch === 'dev' ? `${base}dev/` : base,
  themeConfig: {
    branch,
    branchRoot: base,
    siteTitle: 'Tenon / Ear 开发文档',
    socialLinks: [{ icon: 'github', link: 'https://github.com/Echo-As-Record/docs' }],
    nav: [
      { text: 'Tenon', link: '/tenon/start', activeMatch: '^/tenon/' },
      { text: 'Ear 模块', link: '/ear/start', activeMatch: '^/ear/' },
      { text: '版本对照', link: '/versions' },
    ],
    sidebar: [
      { text: 'Tenon 开发', items: [
        { text: '让第一个模块就绪', link: '/tenon/start' },
        { text: '软件包、模块与服务', link: '/tenon/package' },
        { text: '追踪一次 RPC', link: '/tenon/rpc' },
      ] },
      { text: 'Ear 功能模块', items: [
        { text: '修改第一个处理器', link: '/ear/start' },
        { text: '从原件到记录', link: '/ear/processor' },
        { text: '开发应用', link: '/ear/apps' },
        { text: '个人设置与数据权限', link: '/ear/settings' },
        { text: '用 Core 检查成品', link: '/ear/check' },
      ] },
      { text: '参考', items: [{ text: '版本对照', link: '/versions' }] },
    ],
    docFooter: { prev: '上一篇', next: '下一篇' },
    outline: { label: '本页目录' },
    sidebarMenuLabel: '文档目录', returnToTopLabel: '返回顶部',
    darkModeSwitchLabel: '外观', darkModeSwitchTitle: '切换至深色模式',
    lightModeSwitchTitle: '切换至浅色模式', skipToContentLabel: '跳至正文',
    search: { provider: 'local', options: {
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
    } },
  },
})
