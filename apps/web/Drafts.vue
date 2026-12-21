<script setup lang="ts">
import {onMounted,ref,computed,onBeforeUnmount} from 'vue'
import {request,type User} from './client'
import Source from './Source.vue'
const props=defineProps<{user:User}>()
type Summary={id:string|null,author:string,revision:string,suite:string,submitted?:string}
type Entry={test:string,step:string,label:string,value:string,pattern:string}
type Draft=Summary&{base:string,source:string,diff:string,problem:string,message:string,fields:Entry[],
  validation:null|{status:string,validation_id:string},contributors:{actor:string,revision:string}[],
  settings:{company:string,sales:string},model:null|{path:string,tests:{id:string,goal:string,name:string,steps:{id:string,keyword:string,expect:string}[]}[]}}
const list=ref<Summary[]>([])
const suites=ref<{id:string}[]>([])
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
  const snapshot=await request<{commit:string,suites:{id:string}[]}>('catalog')
  head.value=snapshot.commit
  suites.value=snapshot.suites
  list.value=await request('drafts')
}
function show(next:Draft){doc.value=next;source.value=next.source}
function open(path:string){
  action(async()=>show(await request<Draft>('drafts/'+path)))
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
  <p v-if="!list.length&&!busy">Noch keine Entwürfe vorhanden.</p>
  <ul><li v-for="entry in list" :key="entry.revision">
    <button class="secondary" :disabled="busy" @click="open(entry.id!)">{{entry.suite}} · {{entry.author}} · {{entry.revision.slice(0,10)}} · {{entry.submitted?'Eingereicht':'Entwurf'}}</button>
  </li></ul>
  <p v-if="error" role="alert">{{error}}</p>
  <p role="status">{{busy?'Bitte warten …':doc?.message}} {{doc?.validation?.validation_id}}</p>
  <article v-if="doc" :key="doc.revision">
    <h2>{{doc.suite}} · {{doc.submitted?'Eingereicht':doc.id?'Entwurf':'Ausgangsstand'}}</h2>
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
        <button :disabled="busy||changed" @click="transition('validate')">Stand prüfen</button>
        <button v-if="doc.author===user.name&&!doc.submitted" :disabled="busy||changed||!passed||!!doc.problem" @click="transition('submit')">Beim Admin einreichen</button>
      </div>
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
