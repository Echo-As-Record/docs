---
layout: page
title: 开发与部署文档
---

<script setup>
import { useData } from 'vitepress'
const { theme } = useData()
</script>

<main class="desk">
  <div class="deck"><span class="sign" aria-hidden="true"></span> DEVELOPMENT &amp; DEPLOYMENT</div>
  <h1>从一个模块开始<span>。</span></h1>
  <p class="intro">选择你正在使用的软件。每个项目都有自己的版本、文档目录和搜索范围。</p>
  <div class="routes">
    <section v-for="p in theme.projects" :key="p.path" class="route" :class="p.path.split('/')[0]">
      <div class="diagram" aria-hidden="true">
        <div class="node">{{ p.name }}</div><div class="wire"><b>{{ p.label }}</b></div><div class="node">{{ p.commit.slice(0,7) }}</div>
      </div>
      <h2>{{ p.name }} <small>{{ p.version }} · {{ p.label }}</small></h2>
      <p>{{ p.summary }}</p>
      <a class="go" :href="theme.siteRoot + p.path" target="_self">阅读 {{ p.name }} 文档 <span>→</span></a>
    </section>
  </div>
</main>
