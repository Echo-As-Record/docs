<script setup>
import { useData } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import ProjectPicker from './ProjectPicker.vue'
import { computed, defineAsyncComponent } from 'vue'

const ClientCoverage = defineAsyncComponent(() => import('./ClientCoverage.vue'))

const { Layout } = DefaultTheme
const { theme, page } = useData()
const { current, versions, siteRoot } = theme.value
const branches = ['main', 'dev'].map(label =>
  versions.find(v => v.kind === 'branch' && v.label === label) ?? { label }
)
const tags = versions.filter(v => v.kind === 'tag')
const key = computed(() => page.value.relativePath.replace(/\.md$/, ''))
const dependency = current?.tenonLink
const tenonURL = dependency?.startsWith('https://') ? dependency : siteRoot + dependency
const origin = computed(() => {
  const file = current.pages[key.value]?.file
  return file ? `${current.repo}/blob/${current.commit}/${file}` : `${current.repo}/tree/${current.commit}`
})
function switchVersion(event) {
  const target = versions.find(v => v.path === event.target.value)
  if (!target) return
  const samePage = target.pages.includes(key.value)
  const article = samePage && key.value !== 'index' ? `${key.value}.html` : ''
  location.assign(siteRoot + target.path + article + (samePage ? location.search + location.hash : ''))
}
</script>

<template>
  <Layout>
    <template v-if="!current" #page-top><ProjectPicker /></template>
    <template v-if="current" #nav-bar-content-after>
      <a class="projects" :href="siteRoot" target="_self" aria-label="全部项目"><span>全部项目</span></a>
      <select aria-label="切换分支或标签" :title="current.label" :value="current.path" @change="switchVersion">
        <optgroup label="分支">
          <option v-for="v in branches" :key="v.label" :value="v.path || ''" :disabled="!v.path">
            {{ v.label }}{{ v.path ? '' : '（暂无文档）' }}
          </option>
        </optgroup>
        <optgroup label="标签">
          <option v-if="!tags.length" disabled value="">暂无可用标签</option>
          <option v-for="v in tags" :key="v.path" :value="v.path">{{ v.label }}</option>
        </optgroup>
      </select>
    </template>
    <template v-if="current?.coverage && key === 'client-coverage'" #doc-footer-before>
      <ClientCoverage :asset="current.coverage" />
    </template>
    <template v-if="current" #doc-before>
      <div class="revision">
        <span>{{ current.name }} {{ current.version }} · {{ current.kind === 'tag' ? '标签' : '分支' }} {{ current.label }}</span>
        <a :href="origin" target="_blank" rel="noopener">查看源码 · {{ current.commit.slice(0,7) }} ↗</a>
        <a v-if="dependency" :href="tenonURL" target="_self">配套 Tenon · {{ current.tenon.slice(0,7) }} ↗</a>
      </div>
    </template>
  </Layout>
</template>

<style scoped>
.projects, select { margin-left: 16px; font-size: 13px; }
select { appearance: auto; cursor: pointer; field-sizing: content; min-width: 72px; max-width: 175px; border-radius: 6px; padding: 4px 8px; color: var(--vp-c-brand-1); background: var(--vp-c-brand-soft); font-weight: 600; }
select:focus-visible { outline: 2px solid var(--vp-c-brand-1); }
optgroup, option { background: var(--vp-c-bg); color: var(--vp-c-text-1); }
option:disabled { color: var(--vp-c-text-3); }
.revision { display:flex; flex-wrap:wrap; gap:4px 18px; overflow-wrap:anywhere; color:var(--vp-c-text-2); margin-bottom:16px; font-size:13px; }
.revision a, .projects:hover { color:var(--vp-c-brand-1); }
@media(max-width: 767px) { .projects, select { margin-left: 0; } select { max-width: 90px; } }
@media(max-width: 374px) {
  .projects span { display: none; }
  .projects::before { content: '▦'; font-size: 20px; }
  select { min-width: 54px; max-width: 62px; }
}
</style>
