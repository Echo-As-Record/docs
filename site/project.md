<script setup>
import { useData, withBase } from 'vitepress'
const { theme } = useData()
</script>

# 开发者指南

`dev` 表示当前软件的开发快照，不代表已发布的稳定版本或在线实例的运行版本。每篇文章上方可以查看对应的源文件。

<ul>
  <li v-for="(article, key) in theme.current.pages" :key="key">
    <a :href="withBase('/' + key + '.html')">{{ article.title }}</a>
  </li>
</ul>
