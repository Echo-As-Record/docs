<script setup>
import { useData, withBase } from 'vitepress'
const { theme } = useData()
</script>

# 开发者指南

当前阅读的是 **{{ theme.current.name }} · {{ theme.current.label }}**。`dev` 是开发快照，`v` 开头的是相应软件的发行标签。页面上方可以核对来源提交；软件版本不代表在线实例的部署状态。

<ul>
  <li v-for="(article, key) in theme.current.pages" :key="key">
    <a :href="withBase('/' + key + '.html')">{{ article.title }}</a>
  </li>
</ul>
