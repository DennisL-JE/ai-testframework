<script setup lang="ts">
import {ref,computed,onMounted,nextTick} from 'vue'
import {request} from './client'

import Icon from './Icon.vue'
import SourceLink from './SourceLink.vue'
import {categories as types,type Category,type SourceName} from './sources'
const props=defineProps<{initial?:Category}>()
type Item={kind:Category,key:string,title:string,enabled:boolean,[key:string]:string|number|boolean}
type Config={references:Record<string,string>,rows:Item[],revision:string,dependencies:Record<string,string[]>}
const config=ref<Config>()
const form=ref<Item>()
const creating=ref(false)
const kind=ref<Category>(props.initial||'app')
const busy=ref(false)
const notice=ref("")
const error=ref("")
const fields:Record<string,string[]>={app:['version'],environment:['site'],connection:['app','environment','target'],login:['app','environment','connection','identity','reference','method','signal','seconds','challenge'],mapping:['environment','company','organization','channel','division','number','customer','product'],parameter:['app','value']}
const titles:Record<string,string>={app:'Anwendung',version:'Anwendungsversion',site:'Simulator',environment:'Umgebung',target:'Zieladresse',connection:'Zielverbindung',identity:'Identitätsdienst',reference:'Geheimnisreferenz',method:'Anmeldeverfahren',signal:'Erfolgssignal',seconds:'Frist in Sekunden',challenge:'MFA-Erkennung',company:'Buchungskreis',organization:'Verkaufsorganisation',channel:'Vertriebsweg',division:'Sparte',number:'Auftragsnummer',customer:'Kunde',product:'Produkt',value:'Fester Wert'}
const query=ref('')
const editor=ref<HTMLFormElement>()
const sources:Record<string,SourceName>={app:'app',environment:'environment',connection:'connection',reference:'reference'}
const site=computed(()=>config.value?.rows.find(r=>r.key===form.value?.environment)?.site as string|undefined)
const loginSource=computed(()=>site.value?'sim-'+site.value.slice(-1):'')
const rows=computed(()=>config.value?.rows??[])
const items=computed(()=>rows.value.filter(r=>r.kind===kind.value))
const visible=computed(()=>items.value.filter(r=>Object.values(r).join(' ').toLowerCase().includes(query.value.trim().toLowerCase())))
const summary:Record<Category,string[]>={
  app:['version'],environment:['site'],connection:['app','environment','target'],
  login:['connection','reference','method'],mapping:['environment','company','organization','channel','division'],parameter:['app','value']
}
function options(field:string){
  if(['app','environment','connection'].includes(field))return rows.value.filter(r=>r.kind===field&&
    (field!=='connection'||(r.environment===form.value?.environment&&r.app===form.value?.app))).map(r=>r.key)
  const target=site.value?['http://'+site.value.toLowerCase()+':8000']:[]
  const values:Record<string,string[]>={
    site:['QS-A','QS-B'],target,identity:target,
    reference:Object.entries(config.value?.references??{}).filter(([,source])=>source===loginSource.value).map(([key])=>key),
    method:['manuell','automatisch'],signal:site.value?['Testkonto '+site.value]:[],challenge:['Bestätigung simulieren']
  }
  return values[field]
}
function fillRelated(){
  const row=form.value
  if(!row)return
  for(const key of fields[row.kind]){
    const values=options(key)
    if(values&&!values.includes(String(row[key])))row[key]=values.length===1?values[0]:''
  }
}
function change(next:Category){
  if(next===kind.value)return
  if(form.value&&!window.confirm('Bearbeitung beenden und Änderungen verwerfen?'))return
  form.value=undefined
  kind.value=next
  query.value=notice.value=error.value=''
}
async function edit(row?:Item){
  notice.value=error.value=''
  creating.value=!row
  form.value=row?{...row}:{kind:kind.value,key:'',title:'',enabled:true}
  if(!row){
    if(kind.value==='login')Object.assign(form.value,{seconds:20,method:'manuell'})
    fillRelated()
  }
  await nextTick()
  editor.value?.querySelector<HTMLInputElement>('input:not(:disabled)')?.focus()
}
async function load(keep=false){
  error.value=''
  busy.value=true
  try{
    const next=await request<Config>('parameters')
    if(keep&&form.value&&!creating.value){
      const key=form.value.key
      if(JSON.stringify(next.rows.find(r=>r.key===key))!==JSON.stringify(rows.value.find(r=>r.key===key)))
        throw Error('Dieser Eintrag wurde geändert. Bitte Bearbeitung schließen und neu laden.')
    }
    config.value=next
    if(keep){notice.value='';fillRelated()}
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
async function save(preview:boolean){
  if(!editor.value?.reportValidity())return
  busy.value=true
  notice.value=error.value=''
  try{
    const next=await request<Config>('parameters','PUT',{parent:config.value!.revision,item:form.value,create:creating.value,preview})
    if(preview)notice.value='Zuordnung gültig · noch nicht gespeichert'
    else{config.value=next;form.value=undefined;query.value='';notice.value='Einstellungen versioniert'}
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(()=>load())
</script>
<template>
<section class="params config-page">
  <div class="row">
    <div><h1>{{initial?types[kind]:'Umgebungen und Parameter'}}</h1>
      <small v-if="config">Lokale Simulation · Git {{config.revision.slice(0,10)}}</small>
    </div>
    <button class="secondary" :disabled="busy||!!form" @click="load()">Neu laden</button>
  </div>
  <div v-if="!initial" class="categories" role="group" aria-label="Bereich">
    <button type="button" v-for="(title,id) in types" :key="id" :aria-pressed="id===kind"
            :disabled="busy" @click="change(id)">
      {{title}}<span>{{rows.filter(row=>row.kind===id).length}}</span>
    </button>
  </div>
  <template v-if="config">
    <div v-if="!form" class="row tools">
      <input type="search" class="filter" aria-label="Einträge suchen" placeholder="Kennung, Bezeichnung oder Wert" v-model="query">
      <button :disabled="busy" @click="edit()"><Icon name="plus"/> Eintrag anlegen</button>
    </div>
    <form v-if="form" ref="editor" @submit.prevent="save(false)" @input="notice=''">
      <h2>{{types[kind]}} · {{creating?'Neuer Eintrag':form.key}}</h2>
      <fieldset class="grid" :disabled="busy">
        <label>Kennung<input v-model.trim="form.key" :disabled="!creating" required maxlength="40" pattern="[A-Za-z][A-Za-z0-9_\-]{0,39}"></label>
        <label>Bezeichnung<input v-model.trim="form.title" required maxlength="80"></label>
        <div v-for="field in fields[form.kind]" :key="field" class="linked-field">
          <label>{{titles[field]}}
            <select v-if="options(field)" :aria-label="titles[field]" v-model="form[field]" required @change="fillRelated">
              <option disabled value="">{{options(field).length?'Bitte auswählen':'Zuerst Bezug anlegen oder wählen'}}</option>
              <option v-for="value in options(field)" :key="value" :value="value">{{value}}</option>
            </select>
            <input v-else-if="field==='seconds'" required type="number" min="10" max="3600" v-model.number="form[field]">
            <input v-else required v-model="form[field]" maxlength="64">
          </label>
          <SourceLink v-if="options(field)" :kind="sources[field]" :label="titles[field]"
                      :source="field==='reference'?loginSource:undefined" @refresh="load(true)"/>
        </div>
        <label class="enabled"><input v-model="form.enabled" type="checkbox"> Aktiv</label>
      </fieldset>
      <div class="row controls">
        <button :disabled="busy">In Git speichern</button>
        <button type="button" class="secondary" :disabled="busy" @click="save(true)">Zuordnung prüfen</button>
        <button type="button" class="secondary" :disabled="busy" @click="form=undefined;error=notice=''">Schließen</button>
      </div>
    </form>
  </template>
  <p role="status" v-if="busy||notice">{{busy?'Einstellungen werden verarbeitet …':notice}}</p>
  <p v-if="error" role="alert">{{error}}</p>
  <template v-if="config">
    <p v-if="!items.length">Keine Einträge in diesem Bereich.</p>
    <p v-else-if="!visible.length">Keine passenden Einträge.</p>
    <div v-else class="entries">
      <div class="columns" aria-hidden="true"><span>Kennung und Bezeichnung</span><span>Werte und Zuordnungen</span><span>Status</span><span>Aktion</span></div>
      <article v-for="item in visible" :key="item.key" :class="{selected:item.key===form?.key}">
        <div><b>{{item.key}}</b><small>{{item.title}}</small></div>
        <div>
          <div class="values"><div v-for="key in summary[kind]" :key="key"><small>{{titles[key]}}</small>{{item[key]}}</div></div>
          <details v-if="config.dependencies[item.key]?.length||kind==='login'||kind==='mapping'">
            <summary>Details · {{config.dependencies[item.key]?.length||0}} Abhängigkeiten</summary>
            <div v-for="key in fields[kind].filter(k=>!summary[kind].includes(k))" :key="key">{{titles[key]}} · {{item[key]}}</div>
            <div v-if="config.dependencies[item.key]?.length">{{config.dependencies[item.key].join(', ')}}</div>
          </details>
        </div>
        <span class="badge" :class="{inactive:!item.enabled}">{{item.enabled?'Aktiv':'Deaktiviert'}}</span>
        <button :disabled="busy||!!form" class="secondary" @click="edit(item)">Bearbeiten</button>
      </article>
    </div>
  </template>
</section>
</template>
<style scoped>
small{display:block;color:var(--muted);font-size:13px}
.categories,.values,.controls{display:flex;flex-wrap:wrap;gap:10px}
.categories{padding:18px 0;border-bottom:1px solid var(--line);gap:6px}
.categories button{background:transparent;color:#3a5468;border:0;display:flex;align-items:center;gap:8px;font-size:14px;padding:9px 11px}
.categories button:hover{background:#eef4f7}
.categories button[aria-pressed=true]{color:#00645a;background:#ddf4ed}
.categories span{border-radius:15px;background:#ecf0f6;color:#496175;padding:2px 7px;font-size:12px}
.categories [aria-pressed=true] span{background:#07665b;color:white}
.tools{margin:20px 0}
.tools button{display:flex;align-items:center;gap:7px}
form{max-width:none;gap:0;padding:20px;background:#f4f8fb;margin:18px 0;border-radius:10px;border:1px solid var(--line)}
form h2{margin:0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(235px,100%),1fr));gap:16px;margin:18px 0;align-items:end;border:0;padding:0}
.grid label{margin:0;display:block}
.enabled{padding:11px 0}
.controls{justify-content:flex-start}
.entries{border:1px solid var(--line);border-radius:10px;overflow:hidden;container-type:inline-size}
.columns,article{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr) 105px 105px;align-items:center;gap:18px;padding:17px;border-bottom:1px solid var(--line);font-size:15px}
.columns{font-size:13px;color:var(--muted);background:#f4f8fb}
article:last-child{border:0}
article:hover,.selected{background:#f6fbfa}
article button{font-size:14px;padding:8px}
.values{gap:8px 22px}
summary{font-size:13px;color:#20608a;cursor:pointer}
details{margin-top:6px;font-size:14px}
.badge{justify-self:start;color:#006457;background:#e4f5ef;padding:5px 10px;border-radius:14px;font-size:13px}
.inactive{background:#f6ede3;color:#864310}
@container(max-width:740px){
  .columns{display:none}
  article{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px}
  article>div{width:100%}
}
</style>
