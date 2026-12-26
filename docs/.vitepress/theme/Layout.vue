<script setup>
import DefaultTheme from 'vitepress/theme'
import { useData } from 'vitepress'

const { Layout } = DefaultTheme
const { page, theme } = useData()

async function switchBranch(event) {
  const select = event.target
  const prefix = select.value === 'dev' ? 'dev/' : ''
  const home = theme.value.branchRoot + prefix
  const file = page.value.relativePath.replace(/\.md$/, '.html')
  const path = home + file.replace(/(^|\/)index\.html$/, '$1')
  select.value = theme.value.branch

  // 分支各有自己的路由表和搜索索引，必须重新加载，而非 SPA 跳转。
  if (path !== home) {
    try {
      const response = await fetch(path, { method: 'HEAD', signal: AbortSignal.timeout(4000) })
      if (response.status === 404) return window.location.assign(home)
    } catch {
      // 不支持 HEAD 时，仍允许浏览器直接打开目标页面。
    }
  }
  window.location.assign(path + window.location.search + window.location.hash)
}
</script>

<template>
  <Layout>
    <template #nav-bar-content-after>
      <label v-if="theme.branch" class="branch" :class="theme.branch">
        <select :value="theme.branch" aria-label="切换文档分支" @change="switchBranch">
          <option value="main">main</option>
          <option value="dev">dev</option>
        </select>
      </label>
    </template>
  </Layout>
</template>

<style scoped>
.branch { position: relative; margin-left: 18px; color: var(--vp-c-brand-1); }
.branch.dev { color: var(--vp-c-purple-1); }
.branch select {
  display: block; appearance: none; cursor: pointer; color: inherit;
  background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider);
  border-radius: 7px; font: 600 13px/20px var(--vp-font-family-mono);
  padding: 5px 26px 5px 11px;
}
.branch::after {
  content: ''; position: absolute; right: 11px; top: 11px;
  width: 6px; height: 6px; border: solid currentColor; border-width: 0 1.5px 1.5px 0;
  transform: rotate(45deg); pointer-events: none;
}
.branch select:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }
@media (max-width: 767px) { .branch { margin-left: 0; } }
</style>
