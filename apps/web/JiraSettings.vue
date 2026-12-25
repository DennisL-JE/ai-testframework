<script setup lang="ts">
import {ref} from 'vue'
import {request} from './client'
type Job={id:string,owner_name:string,action:{title:string,body:string}}
const loading=ref(false)
const message=ref('')
const inbox=ref<Job[]>()
async function run(fn:()=>Promise<void>){
  loading.value=true
  message.value=''
  try{await fn()}catch(e){message.value=(e as Error).message}
  finally{loading.value=false}
}
async function toggle(enabled:boolean){
  await request('followup/write','PUT',{enabled})
  message.value=enabled?'Jira-Schreibzugang lokal aktiviert. Für jede Aktion ist eine neue Bestätigung nötig.':'Jira-Schreibzugang gesperrt.'
}
</script>
<template>
<section class="config-page">
  <h1>Entwicklungseingang und Jira-Zugang</h1>
  <p>Lokaler Simulator · Jede Schreibaktion erfordert eine eigene Bestätigung.</p>
  <p v-if="message||loading" role="status">{{loading?'Bitte warten …':message}}</p>
  <fieldset :disabled="loading">
      <div class="row">
        <button class="secondary" @click="run(async()=>{inbox=await request<Job[]>('followup/inbox')})">Eingang öffnen</button>
        <button class="secondary" @click="run(()=>toggle(true))">Jira-Schreibzugang aktivieren</button>
        <button class="secondary" @click="run(()=>toggle(false))">Jira-Schreibzugang sperren</button>
      </div>
      <p v-if="inbox&&!inbox.length">Noch keine Übergaben.</p>
      <article v-for="job in inbox" :key="job.id"><b>{{job.action.title}} · {{job.owner_name}}</b><p>{{job.action.body}}</p></article>
  </fieldset>
</section>
</template>
