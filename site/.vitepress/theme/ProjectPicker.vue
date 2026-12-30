<script setup>
import { useData } from 'vitepress'

const { theme } = useData()
</script>

<template>
  <main class="desk">
    <div class="deck"><span class="sign" aria-hidden="true"></span> DEVELOPMENT · DEPLOYMENT · FORMATS</div>
    <h1>选择项目<span>。</span></h1>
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
</template>
