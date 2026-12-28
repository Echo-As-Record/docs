<script setup>
import { useData, withBase } from 'vitepress'
const { current } = useData().theme.value
const groups = current.groups ?? { '': Object.keys(current.pages) }
</script>

# 开发者指南

右上角可切换本项目的 `main`、`dev` 和有开发文档的标签。标签对应打标时的提交，不随分支后续修改而变化。每篇文章上方可以核对来源提交；软件版本不代表在线实例的部署状态。

<div v-for="(keys, title) in groups" :key="title">
  <h2 v-if="title" :id="title">{{ title }}</h2>
  <ul>
    <li v-for="key in keys" :key="key">
      <a :href="withBase('/' + key + '.html')">{{ current.pages[key].title }}</a>
    </li>
  </ul>
</div>
