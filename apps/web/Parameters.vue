<script setup lang="ts">
import {ref,computed,onMounted} from 'vue'
import {request} from './client'

type Item={kind:string,key:string,title:string,enabled:boolean,[key:string]:string|number|boolean}
type Config={rows:Item[],revision:string,dependencies:Record<string,string[]>}
const config=ref<Config>()
const form=ref<Item>()
const creating=ref(false)
const kind=ref("app")
const busy=ref(false)
const notice=ref("")
const error=ref("")
const types:Record<string,string>={app:'Anwendungen',environment:'Umgebungen',connection:'Zielverbindungen',login:'Loginprofile',mapping:'Vertriebsbereiche',parameter:'Parameter'}
const fields:Record<string,string[]>={app:['version'],environment:['site'],connection:['app','environment','target'],login:['app','environment','connection','identity','reference','method','signal','seconds','challenge'],mapping:['environment','company','organization','channel','division','number','customer','product'],parameter:['app','value']}
const titles:Record<string,string>={app:'Anwendung',version:'Anwendungsversion',site:'Simulator',environment:'Umgebung',target:'Zieladresse',connection:'Zielverbindung',identity:'Identitätsdienst',reference:'Geheimnisreferenz',method:'Anmeldeverfahren',signal:'Erfolgssignal',seconds:'Frist in Sekunden',challenge:'MFA-Erkennung',company:'Buchungskreis',organization:'Verkaufsorganisation',channel:'Vertriebsweg',division:'Sparte',number:'Auftragsnummer',customer:'Kunde',product:'Produkt',value:'Fester Wert'}
const items=computed(()=>config.value?.rows.filter(r=>r.kind===kind.value)??[])
function options(field:string){
  if(['app','environment','connection'].includes(field))return config.value?.rows.filter(r=>r.kind===field&&
    (field!=='connection'||(r.environment===form.value?.environment&&r.app===form.value?.app))).map(r=>r.key)??[]
  const site=config.value?.rows.find(r=>r.key===form.value?.environment)?.site as string|undefined
  const target=site?['http://'+site.toLowerCase()+':8000']:[]
  const values:Record<string,string[]>={site:['QS-A','QS-B'],target,identity:target,reference:site?['sim-'+site.slice(-1)]:[],method:['manuell','automatisch'],signal:site?['Testkonto '+site]:[],challenge:['Bestätigung simulieren']}
  return values[field]
}
function edit(row?:Item){
  notice.value=error.value=''
  creating.value=!row
  form.value=row?{...row}:{kind:kind.value,key:'',title:'',enabled:true}
  if(!row&&kind.value==='login')Object.assign(form.value,{seconds:20,challenge:'Bestätigung simulieren',method:'manuell'})
}
async function load(){
  error.value=''
  busy.value=true
  try{config.value=await request('parameters');form.value=undefined}
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
async function save(preview:boolean){
  busy.value=true
  notice.value=error.value=''
  try{
    const next=await request<Config>('parameters','PUT',{parent:config.value!.revision,item:form.value,create:creating.value,preview})
    if(preview)notice.value='Zuordnung gültig · noch nicht gespeichert'
    else{config.value=next;form.value=undefined;notice.value='Einstellungen versioniert'}
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(load)
</script>
<template>
<section>
  <div class="row"><h1>Umgebungen und Parameter</h1><button class="secondary" :disabled="busy" @click="load">Neu laden</button></div>
  <p>Nur lokale Simulatoren · Keine Kennwörter eingeben.</p>
  <p role="status">{{busy?'Bitte warten …':notice}}</p>
  <p v-if="error" role="alert">{{error}}</p>
  <template v-if="config">
    <div class="row">
      <label>Bereich<select aria-label="Bereich" v-model="kind" @change="form=undefined;error=notice=''"><option v-for="(title,id) in types" :key="id" :value="id">{{title}}</option></select></label>
      <button :disabled="busy" @click="edit()">Eintrag anlegen</button>
      <code>Git · {{config.revision.slice(0,10)}}</code>
    </div>
    <form v-if="form" @submit.prevent="save(false)">
      <div class="grid">
        <label>Kennung<input v-model="form.key" :disabled="!creating" required maxlength="40"></label>
        <label>Bezeichnung<input v-model="form.title" required maxlength="80"></label>
        <label v-for="field in fields[form.kind]" :key="field">{{titles[field]}}
          <select v-if="options(field)" :aria-label="titles[field]" v-model="form[field]" required>
            <option v-for="value in options(field)" :key="value" :value="value">{{value}}</option>
          </select>
          <input v-else-if="field==='seconds'" required type="number" min="10" max="3600" v-model.number="form[field]">
          <input v-else required v-model="form[field]" maxlength="64">
        </label>
        <label><input v-model="form.enabled" type="checkbox"> Aktiv</label>
      </div>
      <div class="row">
        <button type="button" class="secondary" :disabled="busy" @click="save(true)">Zuordnung prüfen</button>
        <button :disabled="busy">In Git speichern</button>
        <button type="button" class="secondary" @click="form=undefined">Schließen</button>
      </div>
    </form>
    <p v-if="!items.length">Keine Einträge in diesem Bereich.</p>
    <article v-for="item in items" :key="item.key">
      <div class="row"><b>{{item.key}} · {{item.title}}</b><span>{{item.enabled?'Aktiv':'Deaktiviert'}}</span><button :disabled="busy" class="secondary" @click="edit(item)">Bearbeiten</button></div>
      <p>{{fields[item.kind].map(f=>titles[f]+' · '+item[f]).join(' / ')}}</p>
      <small>Abhängige Einträge · {{config.dependencies[item.key]?.join(', ')||'keine'}}</small>
    </article>
  </template>
</section>
</template>
<style scoped>
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:16px;margin-bottom:18px}
form{padding:16px;background:#edf4f7;margin:16px 0}
article{border-top:1px solid #dce4ec;padding:14px 0;overflow-wrap:anywhere}
p[role=alert]{color:#902432}
</style>
