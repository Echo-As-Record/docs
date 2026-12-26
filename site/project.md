<script setup>
import { useData, withBase } from 'vitepress'
const { theme } = useData()
</script>

# 开发者指南

本页列出的材料均来自上方标注的软件源码修订。`dev` 表示开发快照，不代表已发布的稳定版本，也不代表某个在线实例的运行版本。

<ul>
  <li v-for="(article, key) in theme.current.pages" :key="key">
    <a :href="withBase('/' + key + '.html')">{{ article.title }}</a>
  </li>
</ul>
