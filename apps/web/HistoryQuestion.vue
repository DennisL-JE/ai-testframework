<script setup lang="ts">
import {computed,ref} from 'vue'
import {request} from './client'
type Answer={message:string,dialog?:string,timestamp?:string,source?:{url:string,name:string},filters?:{start:string,end:string,suite?:string,environment?:string},metric?:string,rows?:{suite:string,count:number}[]}
const prompt=ref('')
const busy=ref(false)
const dialog=ref<string>()
const answer=ref<Answer>()
const error=ref('')
const maximum=computed(()=>Math.max(1,...(answer.value?.rows??[]).map(item=>item.count)))
async function ask(){
  busy.value=true
  error.value=''
  answer.value=undefined
  try{
    const data=await request<Answer>('insights/report','POST',{text:prompt.value,dialog:dialog.value})
    answer.value=data
    if(data.dialog)dialog.value=data.dialog
    prompt.value=''
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
function clear(){
  answer.value=undefined
  dialog.value=undefined
  prompt.value=error.value=''
}
</script>
<template>
<details>
  <summary>Bericht fragen</summary>
  <p>Zum Beispiel „Fehler je Suite in den letzten 7 Tagen“ und anschließend „Nur QS-A“. Ohne Zeitangabe gelten sieben Kalendertage einschließlich heute.</p>
  <form class="row" @submit.prevent="ask">
    <label>{{dialog?'Folgefrage':'Frage an Metabase'}}<input v-model.trim="prompt" required minlength="2" maxlength="500" :disabled="busy"></label>
    <button :disabled="busy||prompt.length<2">Auswerten</button>
    <button type="button" class="secondary" :disabled="busy" @click="clear">Neue Frage</button>
  </form>
  <p v-if="busy" role="status">Bericht wird abgerufen …</p>
  <p v-if="error" role="alert">{{error}} Die manuellen Berichte können Sie oben öffnen.</p>
  <template v-if="answer">
    <p role="status">{{answer.message}}</p>
    <template v-if="answer.filters&&answer.source&&answer.timestamp">
      <h3>{{answer.metric}}</h3>
      <p>{{answer.filters.start.slice(0,10)}} bis vor {{answer.filters.end.slice(0,10)}} (UTC) · Umgebung {{answer.filters.environment||'alle'}} · Suite {{answer.filters.suite||'alle'}}</p>
      <table v-if="answer.rows?.length">
        <thead><tr><th>Suite</th><th>Anzahl</th><th>Vergleich</th></tr></thead>
        <tbody><tr v-for="item in answer.rows" :key="item.suite"><th scope="row">{{item.suite}}</th><td>{{item.count}}</td><td><meter min="0" :max="maximum" :value="item.count" :aria-label="item.suite"/></td></tr></tbody>
      </table>
      <p><a :href="answer.source.url" target="_blank" rel="noopener">Quelle · {{answer.source.name}}</a> · Abgerufen am {{new Date(answer.timestamp).toLocaleString('de-DE')}}</p>
    </template>
  </template>
</details>
</template>
<style scoped>
input{width:min(32rem,75vw)}meter{width:min(20rem,30vw)}table{width:100%;text-align:left}
</style>
