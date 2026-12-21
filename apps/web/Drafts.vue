<script setup lang="ts">
import {onMounted,ref,computed,onBeforeUnmount} from 'vue'
import {uuid,request,type User} from './client'
import Source from './Source.vue'
const emit=defineEmits<{probe:[id:string]}>()
type Mapping={key:string,kind:string,enabled:boolean,environment:string,company:string,organization:string,channel:string,division:string}
const choices=ref<Mapping[]>([])
const target=ref('')
const settings=ref('')
async function probe(){
  await action(async()=>{
    const map=choices.value.find(c=>c.key===target.value)!
    const {environment,company,organization,channel,division}=map
    const result=await request<{execution_id:string}>('probes','POST',{
      request_id:uuid(),draft_id:doc.value!.id,revision:doc.value!.revision,
      settings_revision:settings.value,selection:{environment,company,organization,channel,division}
    })
    emit('probe',result.execution_id)
  })
}
const props=defineProps<{user:User}>()
type Summary={id:string|null,author:string,revision:string,suite:string,submitted?:string}
type Entry={test:string,step:string,label:string,value:string,pattern:string}
type Draft=Summary&{base:string,source:string,diff:string,problem:string,message:string,fields:Entry[],
  validation:null|{status:string,validation_id:string},contributors:{actor:string,revision:string}[],
  settings:{company:string,sales:string},model:null|{path:string,tests:{id:string,goal:string,name:string,steps:{id:string,keyword:string,expect:string}[]}[]}}
const list=ref<Summary[]>([])
const suites=ref<{id:string}[]>([])
type Version={suite:string,enabled:boolean,revision:string,seq:number}
type Choice={seq:number,actor:string,action:string,revision:string,decided:string}
const versions=ref<Version[]>([])
const labels=ref<Record<string,string>>({})
const audit=ref<Choice[]>([])
const code=ref('approved')
const label=ref('')
const names:Record<string,string>={approve:'Freigegeben',activate:'Aktiviert',return:'Zurückgegeben',deactivate:'Deaktiviert'}
async function decisions(){
  audit.value=admin.value&&doc.value?.id?await request('releases/audit/'+doc.value.id):[]
}
function decide(operation:string){
  action(async()=>{
    await request('releases/'+doc.value!.id,'POST',{revision:doc.value!.revision,action:operation})
    show(await request<Draft>('drafts/'+doc.value!.id))
    await refresh()
  })
}
function toggle(v:Version){
  action(async()=>{
    await request('releases/switch','POST',{decision_id:v.seq,enabled:!v.enabled})
    await refresh()
  })
}
function rename(){
  action(async()=>{
    await request('releases/labels','PUT',{code:code.value,label:label.value})
    await refresh()
    label.value=''
  })
}
const head=ref('')
const doc=ref<Draft>()
const source=ref('')
const busy=ref(false)
const error=ref('')
const admin=computed(()=>props.user.role==='Admin')
const changed=computed(()=>source.value!==doc.value?.source)
const passed=computed(()=>doc.value?.validation?.status==='passed')
let closed=false
onBeforeUnmount(()=>{closed=true})
async function action(work:()=>Promise<void>){
  busy.value=true
  error.value=''
  try{await work()}catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
async function refresh(){
  target.value=''
  const config=await request<{revision:string,rows:Mapping[]}>('parameters')
  choices.value=config.rows.filter(r=>r.kind==='mapping'&&r.enabled)
  settings.value=config.revision
  const snapshot=await request<{commit:string,suites:{id:string}[]}>('catalog')
  head.value=snapshot.commit
  suites.value=snapshot.suites
  list.value=await request('drafts')
  const active=await request<{versions:Version[],labels:Record<string,string>}>('releases')
  versions.value=active.versions
  labels.value=active.labels
  await decisions()
}
function show(next:Draft){
  if(doc.value?.id!==next.id||doc.value?.revision!==next.revision)target.value=''
  doc.value=next
  source.value=next.source
}
function open(path:string){
  action(async()=>{show(await request<Draft>('drafts/'+path));await decisions()})
}
function save(field?:Entry){
  const d=doc.value!
  const edit=field?{mode:'step',value:field.value,test:field.test,step:field.step}:{mode:'source',value:source.value}
  action(async()=>{
    show(await request<Draft>('drafts','POST',{suite:d.suite,parent:d.revision,draft_id:d.id,...edit}))
    await refresh()
  })
}
function transition(route:string){
  const d=doc.value!
  action(async()=>{
    const url='drafts/'+d.id
    let next=await request<Draft>(url+'/'+route,'POST',{revision:d.revision})
    show(next)
    for(let count=0;count<90&&!closed&&['queued','running'].includes(next.validation?.status||'');count++){
      await new Promise(resolve=>setTimeout(resolve,1000))
      next=await request<Draft>(url)
      if(next.revision!==d.revision)throw Error('Dieser Entwurf wurde zwischenzeitlich geändert. Bitte neu laden.')
      show(next)
    }
    await refresh()
  })
}
onMounted(()=>action(refresh))
</script>
<template>
<section>
  <div class="row"><h1>Entwürfe</h1>
    <button class="secondary" :disabled="busy" @click="action(async()=>{doc=undefined;await refresh()})">Liste neu laden</button>
  </div>
  <div class="row">
    <button v-for="s in suites" :key="s.id" :disabled="busy" @click="open('new/'+s.id+'?parent='+head)">Neu · {{s.id}}</button>
  </div>
  <h2>Versionen für neue Starts</h2>
  <div v-for="v in versions" :key="v.seq" class="row">
    <span>{{v.suite}} · {{v.revision.slice(0,10)}} · {{v.enabled?labels.active:labels.inactive}}</span>
    <button v-if="admin" class="secondary" :disabled="busy" @click="toggle(v)">{{v.enabled?'Deaktivieren':'Erneut aktivieren'}}</button>
  </div>
  <details v-if="admin"><summary>Statusbezeichnungen</summary>
    <form class="row" @submit.prevent="rename">
      <label>Statuscode<input v-model="code" required list="codes"></label>
      <datalist id="codes"><option v-for="(text,key) in labels" :key="key" :value="key">{{text}}</option></datalist>
      <label>Bezeichnung<input v-model="label" maxlength="60" required :placeholder="labels[code]"></label>
      <button :disabled="busy">Bezeichnung speichern</button>
    </form>
    <p>{{Object.values(labels).join(' · ')}}</p>
  </details>
  <h2>Gespeicherte Entwürfe</h2>
  <p v-if="!list.length&&!busy">Noch keine Entwürfe vorhanden.</p>
  <ul><li v-for="entry in list" :key="entry.revision">
    <button class="secondary" :disabled="busy" @click="open(entry.id!)">{{entry.suite}} · {{entry.author}} · {{entry.revision.slice(0,10)}} · {{entry.submitted?labels.submitted:labels.draft}}</button>
  </li></ul>
  <p v-if="error" role="alert">{{error}}</p>
  <p role="status">{{busy?'Bitte warten …':doc?.message}} {{doc?.validation?.validation_id}}</p>
  <article v-if="doc" :key="doc.revision">
    <h2>{{doc.suite}} · {{doc.submitted?labels.submitted:doc.id?labels.draft:'Ausgangsstand'}}</h2>
    <p>Urheber {{doc.author}} · Basis {{doc.base.slice(0,10)}}</p>
    <code>{{doc.revision}}</code>
    <p v-if="doc.problem" role="alert">{{doc.problem}}</p>
    <template v-if="doc.model">
      <p>{{doc.model.path}} · Buchungskreis {{doc.settings.company}} · Vertrieb {{doc.settings.sales}}</p>
      <div v-for="t in doc.model.tests" :key="t.id">
        <h3>{{t.name}}</h3><p>{{t.goal}}</p>
        <ol><li v-for="s in t.steps" :key="s.id">{{s.id}} · {{s.keyword}} · {{s.expect}}</li></ol>
        <form v-for="f in doc.fields.filter(f=>f.test===t.id)" :key="f.step" class="row" @submit.prevent="save(f)">
          <label>Sollwert {{f.step}} · {{f.label}}<input required v-model="f.value" :pattern="f.pattern" :disabled="busy||changed"></label>
          <button :disabled="busy||changed">Schritt speichern</button>
        </form>
      </div>
    </template>
    <h3>Robot Framework</h3>
    <template v-if="admin">
      <Source :source="doc.source" @change="source=$event"/>
      <button :disabled="busy||!changed" @click="save()">Datei speichern</button>
    </template>
    <pre v-else>{{doc.source}}</pre>
    <template v-if="doc.id">
      <h3>Änderungen zur Basis</h3><pre>{{doc.diff||'Keine Abweichung'}}</pre>
      <p>Bearbeitet von {{doc.contributors.map(c=>c.actor+' · '+c.revision.slice(0,10)).join(', ')}}</p>
      <div class="row">
        <fieldset v-if="passed&&!changed&&!doc.problem">
          <legend>Lesende Probe im Simulator</legend>
          <p>Die Probe reserviert keine Daten. Sie kann laufende Tests stören.</p>
          <label>Testumgebung für Probe<select v-model="target" :disabled="busy">
            <option value="" disabled>Bitte auswählen</option>
            <option v-for="c in choices" :key="c.key" :value="c.key">{{c.environment}} · {{c.company}} · {{c.organization}}/{{c.channel}}/{{c.division}}</option>
          </select></label>
          <button :disabled="busy||!target" @click="probe">Probe starten</button>
        </fieldset>
        <button :disabled="busy||changed" @click="transition('validate')">Stand prüfen</button>
        <button v-if="doc.author===user.name&&!doc.submitted" :disabled="busy||changed||!passed||!!doc.problem" @click="transition('submit')">Beim Admin einreichen</button>
        <template v-if="admin">
          <button v-if="doc.submitted" :disabled="busy||changed||!passed" @click="decide('approve')">Freigeben</button>
          <button v-if="doc.submitted" :disabled="busy||changed" class="secondary" @click="decide('return')">Zurückgeben</button>
          <button :disabled="busy||changed||!passed" @click="decide('activate')">Stand aktivieren</button>
        </template>
      </div>
      <ol v-if="admin" aria-label="Entscheidungen"><li v-for="d in audit" :key="d.seq">{{d.action==='approve'?labels.approved:names[d.action]}} · {{d.actor}} · {{d.revision.slice(0,10)}} · {{new Date(d.decided).toLocaleString('de')}}</li></ol>
    </template>
  </article>
</section>
</template>
<style scoped>
ul{padding:0;display:flex;gap:6px;flex-wrap:wrap;list-style:none}
article{border-top:1px solid #cedce7;padding:12px 0}
pre{padding:16px;background:#eef4f7;white-space:pre-wrap;overflow-wrap:anywhere;max-height:26rem;overflow:auto}
code{overflow-wrap:anywhere}
[role=alert]{color:#902432}
</style>
