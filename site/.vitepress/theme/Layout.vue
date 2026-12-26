<script setup>
import { useData } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import { computed } from 'vue'

const { Layout } = DefaultTheme
const { theme, page } = useData()
const { current, versions, siteRoot } = theme.value
const key = computed(() => page.value.relativePath.replace(/\.md$/, ''))
const dependency = current?.tenonLink
const tenonURL = dependency?.startsWith('https://') ? dependency : siteRoot + dependency
const origin = computed(() => {
  const file = current.pages[key.value]?.file
  return file ? `${current.repo}/blob/${current.commit}/${file}` : `${current.repo}/tree/${current.commit}`
})
function switchVersion(event) {
  const target = versions.find(v => v.label === event.target.value)
  const article = Object.hasOwn(target.pages, key.value)
  location.assign(siteRoot + target.path + (article ? `${key.value}.html${location.hash}` : ''))
}
</script>

<template>
  <Layout>
    <template v-if="current" #nav-bar-content-after>
      <a class="projects" :href="siteRoot" target="_self">全部项目</a>
      <select v-if="versions.length > 1" aria-label="软件版本" :value="current.label" @change="switchVersion">
        <option v-for="v in versions" :key="v.label" :value="v.label">{{ v.label }}</option>
      </select>
      <span v-else class="badge">{{ current.label }}</span>
    </template>
    <template v-if="current" #doc-before>
      <div class="revision">
        <span>{{ current.name }} {{ current.version }} · {{ current.label }}</span>
        <a :href="origin" target="_blank" rel="noopener">查看源码 · {{ current.commit.slice(0,7) }} ↗</a>
        <a v-if="dependency" :href="tenonURL" target="_self">配套 Tenon · {{ current.tenon.slice(0,7) }} ↗</a>
      </div>
    </template>
  </Layout>
</template>

<style scoped>
.projects, select, .badge { margin-left: 16px; font-size: 13px; }
select, .badge { border-radius: 6px; padding: 4px 12px; color: var(--vp-c-brand-1); background: var(--vp-c-brand-soft); font-weight: 600; }
select { appearance: auto; cursor: pointer; }
.revision { display:flex; flex-wrap:wrap; gap:4px 18px; color:var(--vp-c-text-2); margin-bottom:16px; font-size:13px; }
.revision a, .projects:hover { color:var(--vp-c-brand-1); }
@media(max-width: 767px) { .projects, select, .badge { margin-left: 0; } }
</style>
