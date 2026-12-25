<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import Search from './Search.vue'
import {computed,onMounted,ref,nextTick} from 'vue'
import {request,type User} from './client'
type Suite={id:string,path:string,resources:Record<string,string>,libraries:Record<string,string>,tests:{id:string,name:string,goal:string,owner:string|null,tags:string[],steps:{keyword:string,expect:string}[]}[]}
type Catalog={commit:string,history:string[],suites:Suite[],settings:{company:string,sales:string,scope:string[]}}
const props=defineProps<{admin:boolean}>()
const search=ref<InstanceType<typeof Search>>()
const catalog=ref<Catalog>()
const users=ref<User[]>([])
const areas=ref<string[]>([])
async function loadAreas(){
  try{
    const data=await request<{rows:{kind:string,enabled:boolean,company:string,organization:string,channel:string,division:string}[]}>('parameters')
    areas.value=[...new Set(data.rows.filter(r=>r.kind==='mapping'&&r.enabled&&r.company===catalog.value?.settings.company)
      .map(r=>[r.organization,r.channel,r.division].join('/')))]
  }catch(e){notice.value=(e as Error).message}
}
const tag=ref('')
const notice=ref('')
const pending=ref(false)
const writable=computed(()=>props.admin&&catalog.value?.history[0]===catalog.value?.commit&&!pending.value)
const tags=computed(()=>[...new Set(catalog.value?.suites.flatMap(s=>s.tests.flatMap(t=>t.tags)))].sort())
const scope=ref<string[]>([])
function assign(snapshot:Catalog){
  catalog.value=snapshot
  scope.value=[...snapshot.settings.scope]
}
async function reloadUsers(){
  try{users.value=await request<User[]>('users')}
  catch(e){notice.value=(e as Error).message}
}
async function load(sha=''){
  pending.value=true
  notice.value=''
  try{
    assign(await request<Catalog>('catalog'+(sha?'?commit='+sha:'')))
    await loadAreas()
    if(props.admin)users.value=await request('users')
  }catch(e){notice.value=(e as Error).message}
  finally{pending.value=false}
}
async function save(operation:string,value:string,target=''){
  pending.value=true
  try{
    assign(await request<Catalog>('catalog','POST',{parent:catalog.value?.history[0],operation,target,value}))
    notice.value='Neuer Entwurfsstand gespeichert'
  }catch(e){notice.value=(e as Error).message}
  finally{pending.value=false}
}
function value(e:Event){return (e.target as HTMLSelectElement).value}
async function validate(){
  pending.value=true
  const messages:Record<string,string>={policy:'Import oder Aufruf nicht erlaubt',dryrun:'Robot meldet einen Fehler im Dry-Run',lint:'Robocop hat Fehler gefunden',passed:'Entwurfsprüfung bestanden',error:'Prüfung technisch abgebrochen'}
  try{
    const {validation_id}=await request<{validation_id:string}>('validations','POST',{revision:catalog.value?.commit})
    notice.value='Prüfung läuft'
    for(let i=0;i<160;i++){
      const {status}=await request<{status:string}>('validations/'+validation_id)
      if(messages[status]){notice.value=messages[status]+' · '+validation_id;return}
      await new Promise(resolve=>setTimeout(resolve,600))
    }
    notice.value='Prüfung weiterhin ausstehend · '+validation_id
  }catch(e){notice.value=(e as Error).message}
  finally{pending.value=false}
}
const target=ref('')
async function reveal(id:string){
  tag.value=''
  target.value=id
  await nextTick()
  if(!catalog.value)return
  const result=document.getElementById('test-'+id)
  if(result){
    result.focus({preventScroll:true})
    result.scrollIntoView({block:'center'})
  }
  else notice.value='Test in dieser Katalogversion nicht gefunden.'
}
defineExpose({reveal})
onMounted(async()=>{await load();if(target.value)reveal(target.value)})
</script>
<template>
<section>
  <div class="row"><h1>Testkatalog</h1><button v-if="admin&&catalog" :disabled="pending" @click="validate">Entwurf prüfen</button><button class="secondary" @click="load()">Neu laden</button></div>
  <p>Entwürfe im lokalen Git-Repository · Änderungen erfordern vor der Ausführung eine Aktivierung.</p>
  <p role="status">{{pending?'Bitte warten …':notice}}</p>
  <template v-if="catalog">
    <Search ref="search" :key="catalog.commit" :revision="catalog.commit" :resources="[...new Set(catalog.suites.flatMap(s=>Object.keys(s.resources)))]"/>
    <div class="row">
      <div class="linked-field"><label>Version<select aria-label="Version" :value="catalog.commit" @change="load(value($event))"><option v-for="(sha,i) in catalog.history" :key="sha" :value="sha">{{i===0?'Aktuell · ':''}}{{sha.slice(0,10)}}</option></select></label><SourceLink kind="drafts" label="Version" @refresh="load()"/></div>
      <button v-if="admin&&catalog.commit!==catalog.history[0]" :disabled="pending" @click="save('restore',catalog.commit)">Als neue Version wiederherstellen</button>
      <div class="linked-field"><label>Testgruppe<select v-model="tag"><option value="">Alle Tags</option><option v-for="t in tags" :key="t">{{t}}</option></select></label><SourceLink kind="drafts" label="Testgruppe" @refresh="load()"/></div>
      <div class="linked-field"><label>Vertriebsbereich<select aria-label="Vertriebsbereich" :disabled="!writable" :value="catalog.settings.sales" @change="save('sales',value($event))"><option v-if="!areas.includes(catalog.settings.sales)" disabled>{{catalog.settings.sales}}</option><option v-for="area in areas" :key="area">{{area}}</option></select></label><SourceLink label="Vertriebsbereich" kind="mapping" @refresh="loadAreas"/></div>
    </div>
    <fieldset><legend>Scope für Buchungskreis {{catalog.settings.company}}</legend>
      <label v-for="suite in catalog.suites" :key="suite.id"><input v-model="scope" type="checkbox" :value="suite.id" :disabled="!writable">{{suite.id}}</label>
      <button v-if="writable" :disabled="!scope.length" @click="save('scope',scope.join(','))">Scope speichern</button>
    </fieldset>
    <article v-for="s in catalog.suites.filter(s=>s.tests.some(t=>!tag||t.tags.includes(tag)))" :key="s.id">
      <div class="row"><h2>{{s.id}}</h2><code>{{s.path}}</code></div>
      <details><summary>Importe und Bibliotheken</summary>
        <p v-for="(hash,file) in s.resources" :key="file">{{file}} · {{hash.slice(0,10)}} <button class="secondary" @click="search?.inspect(String(file))">Auswirkung prüfen</button></p>
        <p v-for="(version,lib) in s.libraries" :key="lib">{{lib}} · {{version}}</p>
        <div class="linked-field" v-if="s.id!=='customers'"><label>Auftragsbausteine<select :disabled="!writable" :value="s.resources['resources/v2/auftrag.resource']?'v2':'v1'" @change="save('resource',value($event),s.id)"><option>v1</option><option>v2</option></select></label><SourceLink label="Auftragsbausteine" source="Versionierte RF-Ressourcen aus dem Testrepository."/></div>
      </details>
      <div v-for="t in s.tests.filter(t=>!tag||t.tags.includes(tag))" :key="t.id" :id="'test-'+t.id" tabindex="-1" class="catalog-test">
        <div class="row"><h3>{{t.name}}</h3>
          <div class="linked-field"><label>Verantwortlich<select v-if="admin" :value="t.owner||''" :disabled="!writable" @change="save('owner',value($event),t.id)">
            <option value="">Nicht zugewiesen</option><option v-for="u in users.filter(u=>u.active)" :key="u.name">{{u.name}}</option>
          </select><span v-else> · {{t.owner||'Nicht zugewiesen'}}</span></label><SourceLink v-if="admin" kind="users" label="Verantwortlich" @refresh="reloadUsers"/></div>
        </div>
        <p>{{t.goal}}</p><small>{{t.tags.join(' · ')}}</small>
        <ol><li v-for="step in t.steps" :key="step.keyword">{{step.keyword}} · {{step.expect}}</li></ol>
      </div>
    </article>
  </template>
</section>
</template>
<style scoped>
article{border-top:1px solid #cbd9e6;margin-top:24px;padding-top:18px}
details,fieldset{margin:16px 0;padding:14px;background:#f4f7fa}
small,code{color:#475f74;overflow-wrap:anywhere}
select{width:auto}
</style>
