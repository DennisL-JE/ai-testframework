<script setup lang="ts">
import {ref} from 'vue'
import {request} from './client'
const data=ref<{probe?:{checked:string,ready:boolean,stale:boolean},events:{id:number,event:string,recorded:string}[]}>()
const error=ref('')
const busy=ref(false)
async function load(){
  busy.value=true
  error.value=''
  try{data.value=await request('service')}
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
function show(e:Event){if((e.target as HTMLDetailsElement).open)load()}
</script>
<template>
<details @toggle="show">
  <summary>Dienstzustand und Neustarts</summary>
  <button class="secondary" :disabled="busy" @click="load">Zustand aktualisieren</button>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="busy" role="status">Status wird geladen …</p>
  <template v-else-if="data&&!error">
    <p v-if="!data.probe">Bisher keine Messung.</p>
    <p v-else>Letzte Prüfung · {{new Date(data.probe.checked).toLocaleString('de-DE')}} · {{data.probe.stale?'Messung veraltet':data.probe.ready?'Erreichbar':'Ausgefallen'}}</p>
    <ol><li v-for="event in data.events" :key="event.id">{{new Date(event.recorded).toLocaleString('de-DE')}} · {{event.event}}</li></ol>
  </template>
</details>
</template>
