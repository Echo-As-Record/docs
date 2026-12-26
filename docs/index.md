---
layout: page
title: 开发者指南
---

<script setup>
import { useData, withBase } from 'vitepress'
const { theme } = useData()
</script>

<main class="desk">
  <div class="deck"><span class="sign" aria-hidden="true"></span> DEVELOPER GUIDES <span class="edition">{{ theme.branch === 'dev' ? '开发预览 · dev' : '开发者指南' }}</span></div>
  <h1>从一个模块开始<span>。</span></h1>
  <p class="intro">用 Tenon 组织本地进程，或为 Ear 添加处理器和应用。选一条路径，先把代码跑起来。</p>
  <div class="routes">
    <section class="route tenon">
      <div class="diagram" aria-hidden="true"><div class="node">Host</div><div class="wire"><b>initialize</b><i>ready</i></div><div class="node">Worker</div></div>
      <h2>Tenon <small>模块宿主</small></h2>
      <p>写一份清单，启动一个 Python 进程。亲眼看到它就绪、响应和退出，不需要安装 Ear。</p>
      <a class="go" :href="withBase('/tenon/start.html')">运行第一个模块 <span>→</span></a>
    </section>
    <section class="route ear">
      <div class="diagram" aria-hidden="true"><div class="node">你好，Ear</div><div class="wire"><b>process</b><i>emit</i></div><div class="node">字符数：6</div></div>
      <h2>Ear <small>功能模块</small></h2>
      <p>从一个真实软件包出发，改一行代码，验证一份笔记如何变成记录。无需服务端账号。</p>
      <a class="go" :href="withBase('/ear/start.html')">修改文本处理器 <span>→</span></a>
    </section>
  </div>
  <nav class="shortcuts" aria-label="常用参考">
    <strong>常用参考</strong>
    <a :href="withBase('/tenon/package.html')">包与服务</a>
    <a :href="withBase('/tenon/rpc.html')">RPC</a>
    <a :href="withBase('/ear/apps.html')">开发应用</a>
    <a :href="withBase('/ear/settings.html')">个人设置</a>
    <a :href="withBase('/ear/check.html')">检查成品</a>
    <a :href="withBase('/versions.html')">版本对照</a>
  </nav>
</main>
