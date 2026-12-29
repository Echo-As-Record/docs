<script setup>
import { computed, onMounted, ref } from 'vue'
import { withBase } from 'vitepress'

const props = defineProps({ asset: { type: String, required: true } })
const clients = ref([])
const selected = ref(0)
const data = computed(() => clients.value[selected.value])
const failed = ref(false)
const search = ref('')
const group = ref('')
const status = ref('')
const labels = { implemented: '已实现', partial: '部分实现', missing: '尚未实现', not_applicable: '无需实现', unknown: '未对照' }
async function load() {
  failed.value = false
  try {
    const response = await fetch(withBase('/' + props.asset))
    if (!response.ok) throw Error('Missing coverage snapshot')
    clients.value = await response.json()
  } catch {
    failed.value = true
  }
}
onMounted(load)
const groups = computed(() => [...new Set(data.value.operations.map(row => row.group))])
const rows = computed(() => {
  const query = search.value.trim().toLowerCase()
  return data.value.operations.filter(row => {
    const support = row.support
    return (!status.value || support.status === status.value) && (!group.value || row.group === group.value) &&
      [row.method + ' ' + row.path, row.summary, row.group, support.description, ...(support.entrances || []),
        ...(support.limitations || [])].some(s => s?.toLowerCase().includes(query))
  })
})
const counts = computed(() => Object.keys(labels).map(key => ({
  key, count: data.value.operations.filter(row => row.support.status === key).length
})))
function reset() { search.value = group.value = status.value = '' }
</script>

<template>
  <section class="matrix" aria-label="客户端接口实现情况">
    <p v-if="failed" role="alert">暂时无法加载对照数据。<button @click="load">重试</button></p>
    <p v-else-if="!data" role="status">正在加载接口清单…</p>
    <template v-else>
      <div class="source">
        <b>{{ data.api_version }}</b>
        <select v-if="clients.length > 1" v-model="selected" aria-label="选择客户端" @change="reset">
          <option v-for="(client,i) in clients" :key="client.name" :value="i">{{ client.name }}</option>
        </select>
        <a :href="data.url">{{ data.name }} {{ data.client_version }} · {{ data.date }} 自查快照 ↗</a>
      </div>
      <p class="note" v-if="data.available">{{ data.name }} 入口和状态来自上述公开快照，不随客户端代码自动更新，也不代表真机验收结果。</p>
      <p class="note" v-else>此版 {{ data.name }} 尚未提交映射，以下仅列出 Server 接口。未对照不代表功能缺失。</p>
      <div v-if="data.available" class="filters" role="group" aria-label="按实现状态筛选">
        <button :aria-pressed="!status" @click="status = ''">全部 <b>{{ data.operations.length }}</b></button>
        <button v-for="item in counts" :key="item.key" :aria-pressed="status === item.key"
          @click="status = status === item.key ? '' : item.key">{{ labels[item.key] }} <b>{{ item.count }}</b></button>
      </div>
      <div class="tools">
        <input v-model="search" type="search" placeholder="搜索接口、功能或页面入口" aria-label="搜索接口、功能或页面入口">
        <select v-model="group" aria-label="按业务分组筛选">
          <option value="">全部分组</option>
          <option v-for="name in groups" :key="name">{{ name }}</option>
        </select>
      </div>
      <div class="total"><span role="status">共 {{ rows.length }} 项操作</span>
        <button v-if="status || group || search" @click="reset">重置筛选</button>
      </div>
      <p v-if="!rows.length">没有匹配的接口，请调整筛选条件。</p>
      <template v-for="name in groups" :key="name">
        <section v-if="rows.some(row => row.group === name)" class="section">
          <h2>{{ name }}</h2>
          <div v-for="row in rows.filter(row => row.group === name)" :key="data.name + row.method + row.path" class="row">
            <div class="operation">
              <a :href="row.doc"><b>{{ row.method }}</b> {{ row.path }}</a>
              <div>{{ row.summary }} <strong v-if="row.deprecated" class="warning">已弃用</strong></div>
            </div>
            <span v-if="row.support.status === 'unknown'" class="muted">未对照</span>
            <details v-else>
              <summary><span :class="row.support.status">{{ labels[row.support.status] }}</span>
                <span class="entry">{{ row.support.entrances?.[0] || row.support.description }}</span>
              </summary>
              <div class="detail">
                <div>首次支持：{{ row.support.since || '未标注' }}</div>
                <div v-if="row.support.entrances?.length && row.support.description">{{ row.support.description }}</div>
                <div v-for="entry in row.support.entrances?.slice(1)" :key="entry">入口：{{ entry }}</div>
                <div v-for="limit in row.support.limitations" :key="limit">限制：{{ limit }}</div>
                <a v-for="(url,i) in row.support.references" :key="url" :href="url" target="_blank" rel="noopener noreferrer">依据 {{ i+1 }} ↗ </a>
              </div>
            </details>
          </div>
        </section>
      </template>
      <section v-if="data.unmatched.length" class="section">
        <h2>需复核 · {{ data.name }} 仍有映射，当前接口清单未列出</h2>
        <p v-for="row in data.unmatched" :key="row.method + row.path">{{ row.method }} {{ row.path }} · {{ labels[row.status] }}</p>
      </section>
    </template>
  </section>
</template>

<style scoped>
.matrix { margin: 18px 0 40px; font-size: 15px; line-height: 1.65; overflow-wrap: anywhere; }
.source,.tools,.filters,.total { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.source,.total { justify-content: space-between; color: var(--vp-c-text-2); font-size: 14px; }
.source b { font-family: var(--vp-font-family-mono); }
a,button { color: var(--vp-c-brand-1); }
a:hover,button:hover { text-decoration: underline; }
.note { margin: 10px 0 18px; color: var(--vp-c-text-2); }
.filters button,input,select { background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: 8px; padding: 6px 12px; color: var(--vp-c-text-1); }
.filters button { font-size: 14px; }
.filters b { margin-left: 4px; font-variant-numeric: tabular-nums; }
.filters button[aria-pressed=true] { color: var(--vp-c-brand-1); border-color: currentColor; background: var(--vp-c-brand-soft); }
.tools { margin: 16px 0 10px; }
input { flex: 1 1 210px; min-width: 0; }
select { appearance: auto; max-width: 100%; }
:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.section { margin-top: 22px; }
h2 { font-size: 16px; font-weight: 650; background: var(--vp-c-bg-soft); border-radius: 6px; padding: 7px 12px; }
.row { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap: 16px; padding: 14px 12px; border-bottom: 1px solid var(--vp-c-divider); }
.operation a { font: 14px/1.6 var(--vp-font-family-mono); }
.operation b { color: var(--vp-c-text-1); }
summary { cursor: pointer; }
summary span:first-child { font-weight: 600; margin-right: 6px; }
.implemented { color: var(--vp-c-brand-1); }
.warning,.partial { color: var(--vp-c-warning-1); }
.missing { color: var(--vp-c-danger-1); }
.detail,.entry,.muted { color: var(--vp-c-text-2); }
.detail { margin: 6px 0 0 16px; }
@media (max-width: 640px) {
  .row { grid-template-columns: minmax(0,1fr); gap: 6px; padding-inline: 4px; }
  .filters button { flex: 1 0 auto; }
  select { flex: 1 0 auto; }
}
</style>
