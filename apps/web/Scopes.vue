<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {ref,computed,onMounted} from 'vue'
import {request} from './client'
type Binding={target:string,source:string|null,output:string|null,policy:string}
type Node={suite:string,predecessors:string[],inputs:Binding[]}
type Graph={key:string,title:string,nodes:Node[]}
type Config={revision:string,graphs:Graph[],outputs:Record<string,string[]>}
const props=defineProps<{admin:boolean,suites:string[],selection?:object,revision:string,uuid:()=>string}>()
const emit=defineEmits<{show:[key:string]}>()
const config=ref<Config>()
const graph=ref<Graph>()
const busy=ref(false)
const dirty=ref(false)
const error=ref('')
const notice=ref('')
const scenario=ref('normal')
const editing=ref(false)
const ready=computed(()=>!!props.selection&&graph.value?.nodes.length&&graph.value.nodes.every(n=>props.suites.includes(n.suite)))
const labels:Record<string,string>={'order-read':'Auftragsnummer lesen','order-demo':'Auftrag prüfen',stock:'Stammdaten prüfen'}
function edit(key:string){
  const chosen=config.value?.graphs.find(s=>s.key===key)
  graph.value=chosen?JSON.parse(JSON.stringify(chosen)):{key:'',title:'',nodes:[]}
  editing.value=!chosen
  dirty.value=!chosen
  error.value=notice.value=''
}
async function reloadScopes(){
  if(!dirty.value)await load()
  else notice.value='Lokale Änderungen behalten. Zum Übernehmen anderer Scopes bitte neu laden.'
}
async function load(){
  busy.value=true
  try{config.value=await request<Config>('scopes');edit(config.value.graphs[0]?.key??'')}
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
function toggle(suite:string){
  const g=graph.value!
  const found=g.nodes.findIndex(n=>n.suite===suite)
  if(found===-1)g.nodes.push({suite,predecessors:[],inputs:[]})
  else {
    g.nodes.splice(found,1)
    for(const node of g.nodes){
      node.predecessors=node.predecessors.filter(k=>k!==suite)
      resolve(node)
    }
  }
  dirty.value=true
}
function sources(node:Node,link:Binding){
  return node.predecessors.filter(k=>config.value?.outputs[k]?.includes(link.target))
}
function resolve(node:Node){
  for(const link of node.inputs){
    const options=sources(node,link)
    if(link.policy==='own'||!options.includes(link.source??'')){
      link.source=link.policy!=='own'&&options.length===1?options[0]:null
      link.output=link.source?link.target:null
    }
  }
  dirty.value=true
}
function bind(node:Node,target:string){
  const index=node.inputs.findIndex(l=>l.target===target)
  if(index!==-1)node.inputs.splice(index,1)
  else node.inputs.push({target,source:null,output:null,policy:'prefer'})
  resolve(node)
}
async function save(){
  busy.value=true
  error.value=notice.value=''
  try{
    config.value=await request('scopes','PUT',{parent:config.value!.revision,...graph.value})
    edit(graph.value!.key)
    notice.value='Scope in Git gespeichert'
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
async function start(){
  busy.value=true
  error.value=notice.value=''
  try{
    const result=await request<{run_id:string,entries:{execution_id:string,suite_id:string}[]}>('scopes/'+graph.value!.key+'/start','POST',{request_id:props.uuid(),revision:config.value!.revision,selection:props.selection,settings_revision:props.revision,scenario:scenario.value})
    notice.value='Scope angenommen · '+result.run_id
    emit('show',(result.entries.find(e=>e.suite_id==='order-read')??result.entries[0]).execution_id)
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(load)
</script>
<template>
<details class="scope"><summary>Scopes und Datenübergabe</summary>
  <div v-if="graph&&config" class="row">
    <div class="linked-field"><label>Scope<select aria-label="Scope" :value="editing?'':graph.key" @change="edit(($event.target as HTMLSelectElement).value)">
      <option disabled value="">Neuer Scope</option><option v-for="g in config.graphs" :key="g.key" :value="g.key">{{g.title}}</option>
    </select></label><SourceLink v-if="revision" kind="scopes" label="Scope" @refresh="reloadScopes"/></div>
    <button v-if="admin" class="secondary" @click="edit('')">Neuer Scope</button>
    <button class="secondary" :disabled="busy" @click="load">Scopes neu laden</button>
  </div>
  <p v-if="busy">Bitte warten …</p>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="notice">{{notice}}</p>
  <template v-if="graph&&config">
    <div v-if="admin" class="row">
      <label v-if="editing">Scope-ID<input v-model="graph.key" required></label>
      <label>Scope-Name<input v-model="graph.title" @input="dirty=true" required></label>
      <label v-for="s in suites" :key="s"><input type="checkbox" :checked="graph.nodes.some(n=>n.suite===s)" @change="toggle(s)">{{s}}</label>
    </div>
    <article v-for="node in graph.nodes" :key="node.suite">
      <h3>{{labels[node.suite]||node.suite}} · {{node.suite}}</h3>
      <fieldset :disabled="!admin">
        <legend>Vorgänger</legend>
        <label v-for="n in graph.nodes.filter(n=>n.suite!==node.suite)" :key="n.suite">
          <input type="checkbox" v-model="node.predecessors" :value="n.suite" @change="resolve(node)">{{n.suite}}
        </label>
        <p v-if="!node.predecessors.length">Unabhängige Suite</p>
        <template v-if="node.predecessors.length||node.inputs.length">
          <label v-for="t in ['NUMBER','CUSTOMER']" :key="t">
            <input type="checkbox" :checked="node.inputs.some(l=>l.target===t)" @change="bind(node,t)">Eingabe {{t}}
          </label>
          <div class="row" v-for="link in node.inputs" :key="link.target">
            <label>{{link.target}}<select v-model="link.policy" @change="resolve(node)">
              <option value="own">Eigene Daten</option><option value="prefer">Vorgängerdaten bevorzugen</option><option value="require">Vorgängerdaten erforderlich</option>
            </select></label>
            <template v-if="link.policy!=='own'">
              <div class="linked-field"><label>Quellsuite<select v-model="link.source" @change="link.output=null;dirty=true">
                <option :value="null">Bitte wählen</option><option v-for="s in sources(node,link)" :key="s">{{s}}</option>
              </select></label><SourceLink label="Quellsuite" source="Zulässige Vorgänger aus der aktuellen Scope-Definition."/></div>
              <div class="linked-field"><label>Quellfeld<select v-model="link.output" @change="dirty=true">
                <option :value="null">Bitte wählen</option><option v-for="f in config.outputs[link.source||'']?.filter(f=>f===link.target)" :key="f">{{f}}</option>
              </select></label><SourceLink label="Quellfeld" source="Passende Ausgaben der gewählten Suite im Git-Vertrag."/></div>
            </template>
          </div>
        </template>
      </fieldset>
    </article>
    <div class="row">
      <button v-if="admin" :disabled="busy||!dirty" @click="save">Scope in Git speichern</button>
      <label>Lokale Simulation<select v-model="scenario" aria-label="Scope-Simulation">
        <option value="normal">Regulärer Ablauf</option><option value="mfa">Anmeldung beim Lesen</option><option value="customer-missing">Kunde fehlt in der Auftragsansicht</option><option value="omit">Pflichtwert fehlt</option><option value="missing">Auftragsnummer fehlt im Browser</option>
      </select></label>
      <button :disabled="busy||dirty||!ready" @click="start">Scope starten</button>
    </div>
    <p v-if="!ready">Für den Start sind eine gültige Variante und die Freigabe und Berechtigung für jede Suite erforderlich.</p>
    <p v-if="dirty">Ungespeicherte Änderungen</p>
  </template>
</details>
</template>
<style scoped>
.scope{margin:18px 0;padding:14px;border:1px solid #bdcfdb;border-radius:8px}
summary{cursor:pointer;font-weight:600}
article{padding:12px 0}
fieldset{padding:12px}
label{margin-right:12px}
</style>
