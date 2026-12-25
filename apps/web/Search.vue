<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {ref} from 'vue'
import {request} from './client'
const props=defineProps<{revision:string,resources:string[]}>()
type Finding={suite:string,test:string,name:string,goal:string,level?:string,reason?:string,recommendation?:string,hints:string[],inputs:string[],keywords:{name:string,file:string,nested:boolean,depth:number}[],rules:{label:string,level:number,via:string}[],similarity?:number}
type Report={items:Finding[],model:string,focus:string,validation:string,advice:string}
const panel=ref<HTMLDetailsElement>()
const operation=ref('Suche')
const target=ref('SF-Auftragsbezug')
const query=ref('')
const busy=ref(false)
const error=ref('')
const result=ref<Report>()
async function run(){
  busy.value=true
  result.value=undefined
  error.value=''
  try{result.value=await request<Report>('insights/tests','POST',{revision:props.revision,operation:operation.value,text:query.value,target:operation.value==='Suche'?undefined:target.value})}
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
function inspect(file:string){
  if(!panel.value||busy.value)return
  operation.value='Auswirkung'
  target.value=file
  query.value='Fassung der gemeinsamen Ressource wechseln'
  panel.value.open=true
  panel.value.scrollIntoView()
  run()
}
defineExpose({inspect})
</script>
<template>
<details ref="panel">
  <summary>Verhalten suchen und Änderungen prüfen</summary>
  <form class="row" @submit.prevent="run">
    <label>Analyse<select v-model="operation" :disabled="busy" @change="result=undefined"><option>Suche</option><option>Auswirkung</option></select></label>
    <div class="linked-field" v-if="operation==='Auswirkung'"><label>Regel oder Ressource<select v-model="target" :disabled="busy" @change="result=undefined"><option>SF-Auftragsbezug</option><option v-for="file in resources" :key="file">{{file}}</option></select></label><SourceLink label="Regel oder Ressource" source="Regeln und Ressourcen der aktuellen Katalogversion."/></div>
    <label>{{operation==='Suche'?'Gesuchtes Verhalten':'Geplante Änderung'}}<input v-model.trim="query" required minlength="2" maxlength="400" :disabled="busy" @input="result=undefined"></label>
    <button :disabled="busy||query.length<2">Analysieren</button>
  </form>
  <p role="status">{{busy?'Katalog wird untersucht …':error}}</p>
  <template v-if="result">
    <p>{{result.validation}} · {{result.model}} · Stand {{revision.slice(0,10)}}</p>
    <p>Modellvorschlag · {{result.advice}}</p>
    <p v-if="!result.items.length">Keine passenden Tests gefunden.</p>
    <article v-for="row in result.items" :key="row.test">
      <h3>{{row.suite}} · {{row.name}} ({{row.test}})</h3>
      <p>{{row.goal}}</p>
      <p v-if="row.level"><strong>{{row.level}}</strong> · {{row.reason}} · {{row.recommendation}}</p>
      <p v-else>Semantische Ähnlichkeit {{row.similarity}}</p>
      <p v-for="r in row.rules" :key="r.label">{{r.label}} · {{['Direkt','Indirekt','Unsicher'][r.level]}} über {{r.via}}</p>
      <p>Eingaben · {{row.inputs.join(', ')||'Keine erkannt'}}</p>
      <ul><li v-for="k in row.keywords" :key="k.name">{{k.name}} · {{k.file}} {{k.nested||k.depth?'(verschachtelt)':''}}</li></ul>
      <p v-for="note in row.hints" :key="note"><strong>Wartung</strong> · {{note}}</p>
    </article>
  </template>
</details>
</template>
