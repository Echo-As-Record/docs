<script setup>
import { useData, withBase } from 'vitepress'
const { current } = useData().theme.value
const groups = current.groups ?? { '': Object.keys(current.pages) }
</script>

# 项目文档

<p v-if="current.pages.install">
  要运行已有应用？从<a :href="withBase('/install.html')">部署 Tenon</a>开始。要编写自己的模块？先读<a :href="withBase('/intro.html')">认识 Tenon</a>。<span v-if="current.pages.contributing">要改进宿主？请看<a :href="withBase('/contributing.html')">贡献指南</a>。</span>
</p>

右上角可切换本项目的 `main`、`dev` 和有文档的标签。标签对应打标时的提交，不随分支后续修改而变化。每篇文章上方可以核对来源提交；软件版本不代表在线实例的部署状态。

<div v-for="(keys, title) in groups" :key="title">
  <h2 v-if="title" :id="title">{{ title }}</h2>
  <ul>
    <li v-for="key in keys" :key="key">
      <a :href="withBase('/' + key + '.html')">{{ current.pages[key].title }}</a>
    </li>
  </ul>
</div>
