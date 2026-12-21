<script setup lang="ts">
import {onMounted, ref} from 'vue'
import type {components} from './api'
const health = ref<components['schemas']['Health']>()
const failed = ref(false)
async function check(){
  failed.value=false
  try {
    const response=await fetch('/api/v1/health')
    if(!response.ok) throw Error()
    health.value=await response.json()
  } catch {failed.value=true}
}
onMounted(check)
</script>

<template>
<header><div class="wrap"><b><span class="mark">✓</span> {{health?.title || 'Testleitstand'}}</b><span>Lokale Demo</span></div></header>
<main class="wrap">
  <section v-if="!health" role="status">
    <h1>{{failed?'Dienst nicht erreichbar':'Verbindung wird geprüft …'}}</h1>
    <button v-if="failed" @click="check">Erneut versuchen</button>
  </section>
  <template v-else>
    <section><h1>Plattform bereit</h1><p>Es liegen noch keine Testläufe vor.</p></section>
    <footer>Version {{health.version}} · {{health.timezone}} <span>● Betriebsbereit</span></footer>
  </template>
</main>
</template>
