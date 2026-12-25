<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import Followup from './Followup.vue'
import {ref,onMounted,onUnmounted} from 'vue'
import {request} from './client'
type Rule={scope:string,target:string,priority:number,contains:string,category:string}
type Version={revision:number,author:string,entries:Rule[]}
type Finding={cause_id:string,origin:string,category:string,decision:string,revision:number,skill_revision?:string,model_revision?:number,details?:{sources:string[],facts:string[],contrary:string[],interpretation:string,uncertainty:string,recommendation:string,missing:string[],links:{name:string,url:string}[],proposal?:Rule}}
const props=defineProps<{execution?:string,admin:boolean}>()
const rows=ref<Finding[]>([])
const prompt=ref<Record<string,string[]>>({})
const error=ref('')
const busy=ref(false)
const ready=ref(false)
const versions=ref<Version[]>([])
const categories=ref<string[]>([])
const entries=ref<Rule[]>([])
const preview=ref<{cause:string,prior:string,proposed:string}[]>()
let timer:number,disposed=false
async function load(){
  try{
    const data=await request<{complete:boolean,items:Finding[]}>('analysis/runs/'+props.execution)
    rows.value=data.items
    ready.value=data.complete
    if(!data.complete&&!disposed)timer=window.setTimeout(load,1200)
  }catch(e){error.value=(e as Error).message}
}
async function operate(action:()=>Promise<void>){
  busy.value=true
  error.value=''
  try{await action()}catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
async function assist(key:string,approved:boolean){
  const response=await request<{instructions:string[]}>('analysis/assistance/'+key,'POST',{approved})
  prompt.value[key]=response.instructions
}
async function edit(rule?:Rule){
  const data=await request<{categories:string[],versions:Version[]}>('analysis/rules')
  versions.value=data.versions
  categories.value=data.categories
  entries.value=structuredClone(data.versions[0].entries)
  if(rule)entries.value.push({...rule})
  preview.value=undefined
}
async function save(action:string,revision?:number){
  const parent=versions.value[0].revision
  const payload=action==='restore'?{revision,parent}:{parent,entries:entries.value}
  const data=await request<{results:{cause:string,prior:string,proposed:string}[]}>('analysis/'+action,'POST',payload)
  if(action==='preview')preview.value=data.results
  else await edit()
}
function add(){
  entries.value.push({scope:'Global',target:'',priority:10,contains:'',category:categories.value[0]})
  preview.value=undefined
}
onMounted(()=>props.execution?load():operate(()=>edit()))
onUnmounted(()=>{disposed=true;clearTimeout(timer)})
</script>
<template>
<section aria-label="Fehleranalyse" v-if="rows.length||error||admin">
  <h1 v-if="!execution">Analyseregeln</h1>
  <h3 v-else>Fehleranalyse</h3>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="execution&&!ready&&!error" role="status">Befunde werden erstellt …</p>
  <p v-if="execution&&ready&&!rows.length">Keine eigenständige Fehlerursache vorhanden.</p>
  <article v-for="item in rows" :key="item.cause_id">
    <h4>{{item.category||'Analyse läuft'}} · {{item.origin}}</h4>
    <small>{{item.decision}} · Regelfassung {{item.revision}} <span v-if="item.skill_revision">· Skill {{item.skill_revision.slice(0,9)}} · Modellstand {{item.model_revision}}</span></small>
    <template v-if="item.details">
      <p><b>Bewertung</b> · {{item.details.interpretation}} Unsicherheit {{item.details.uncertainty}}</p>
      <p v-for="point in item.details.contrary" :key="point">Gegenbeleg · {{point}}</p>
      <details><summary>Belege und Quellen</summary>
        <p>{{item.details.sources.join(' · ')}}</p>
        <ol><li v-for="(fact,i) in item.details.facts" :key="i">{{fact}}</li></ol>
        <div class="row"><a v-for="link in item.details.links" :key="link.url" :href="link.url">{{link.name}}</a></div>
      </details>
      <p>Empfehlung · {{item.details.recommendation}}</p>
      <div v-if="item.details.missing.length">
        <p>Bitte prüfen Sie die fehlenden Belege · {{item.details.missing.join(', ')}}</p>
        <div class="row" v-if="!prompt[item.cause_id]">
          <button :disabled="busy" @click="operate(()=>assist(item.cause_id,true))">Anleitung anfordern</button>
          <button :disabled="busy" class="secondary" @click="operate(()=>assist(item.cause_id,false))">Hilfe ablehnen</button>
        </div>
        <ol v-else><li v-for="line in prompt[item.cause_id]" :key="line">{{line}}</li></ol>
      </div>
      <Followup :cause="item.cause_id" :admin="admin"/>
      <button v-if="admin&&item.details.proposal" :disabled="busy" @click="operate(()=>edit(item.details?.proposal))">Regelvorschlag prüfen</button>
    </template>
    <p v-else-if="item.category">Detailfrist abgelaufen.</p>
  </article>
  <button v-if="!execution" class="secondary" :disabled="busy" @click="operate(()=>edit())">Regeln neu laden</button>
  <fieldset v-if="admin&&versions.length" :disabled="busy">
    <legend>Regelfassung {{versions[0].revision}} · {{versions[0].author}}</legend>
    <p>Suite vor Anwendung vor globalen Regeln. Die kleinste Prioritätszahl gilt zuerst.</p>
    <div class="row" v-for="(rule,i) in entries" :key="i" @input="preview=undefined">
      <label>Ebene<select v-model="rule.scope" @change="rule.target='';preview=undefined"><option>Global</option><option>Suite</option><option>Anwendung</option></select></label>
      <label v-if="rule.scope!=='Global'">Ziel<input v-model="rule.target"></label>
      <label>Priorität<input type="number" min="1" max="9999" v-model.number="rule.priority"></label>
      <label>Beleg enthält<input v-model="rule.contains"></label>
      <div class="linked-field"><label>Klasse<select v-model="rule.category"><option v-for="option in categories" :key="option">{{option}}</option></select></label><SourceLink label="Klasse" source="Freigegebene Ursachenklassen der Fehleranalyse."/></div>
      <button class="secondary" @click="entries.splice(i,1);preview=undefined">Entfernen</button>
    </div>
    <div class="row">
      <button class="secondary" @click="add">Regel hinzufügen</button>
      <button @click="operate(()=>save('preview'))">Historisch prüfen</button>
      <button :disabled="!preview" @click="operate(()=>save('rules'))">Regelfassung bestätigen</button>
    </div>
    <div v-if="preview">
      <p>Vergleich mit den letzten {{preview.length}} auswertbaren Ursachen</p>
      <p v-for="hit in preview" :key="hit.cause">{{hit.cause.slice(0,8)}} · {{hit.prior}} → {{hit.proposed}}</p>
    </div>
    <details><summary>Frühere Fassungen</summary>
      <button v-for="v in versions.slice(1)" :key="v.revision" class="secondary" @click="operate(()=>save('restore',v.revision))">Fassung {{v.revision}} von {{v.author}} wiederherstellen</button>
    </details>
  </fieldset>
</section>
</template>
