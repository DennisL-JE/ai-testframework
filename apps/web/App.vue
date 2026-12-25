<script setup lang="ts">
import Portal from './Portal.vue'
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
<Portal v-if="health" :timezone="health.timezone" :title="health.title" :version="health.version"/>
<main v-else class="wrap">
  <section role="status">
    <h1>{{failed?'Dienst nicht erreichbar':'Verbindung wird geprüft …'}}</h1>
    <button v-if="failed" @click="check">Erneut versuchen</button>
  </section>
</main>
</template>
