<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {ref,onMounted,onUnmounted,computed} from 'vue'
import HistoryQuestion from './HistoryQuestion.vue'
import Findings from './Findings.vue'
import Authoring from "./Authoring.vue"
import Recorder from "./Recorder.vue"
import Scopes from "./Scopes.vue"
import {uuid,request,type User} from './client'
const author=ref<InstanceType<typeof Authoring>>()
defineExpose({openProposal:(id:string)=>author.value?.openProposal(id)})
const props=defineProps<{user:User,timezone:string}>()
type Measured={invocation?:number,name:string,status:string,id?:string,expected?:string,reaction_ms?:number,duration_ms:number,source?:string,observed?:string}
type Test={status:string,name:string,tags:string[],steps:Measured[]}
type Choice={environment:string,company:string,organization:string,channel:string,division:string}
type Mapping=Choice&{key:string,title:string,enabled:boolean,kind:string,number:string,customer:string,product:string}
type Run={
 expiry?:{raw_expired:boolean,details_expired:boolean,raw_at:string},retained?:{verdict:string,causes:number},
 summary?:{verdict:string|null,counts:{skipped:number,exit:number,blocked:number,missed:number,aborted:number,passed:number,native_fail:number},causes:{cause_id:string,execution_id:string,suite_id:string,kind:string,source:string,label:string}[]},
 channel:string,ended?:string,
 operation?:{business_key:string,target:string,action:string,check_ref:string,effect:string,attempts:number,recorded:string,checked?:string},
 siblings:{execution_id:string,suite_id:string,state:string,blocked_by?:string,reason?:string}[],
 bindings:{target:string,value:string,source_id?:string,field?:string}[],
 variant?:Mapping,settings_revision?:string,
 suite_id:string,apps:string[],revision:string,execution_id:string,run_id:string,session_id:string,scenario:string,actor:string,state:string,
 run_state:string,accepted:string,deadline?:string,error_class?:string,duration_seconds:number,ready?:string,phase:string,reason:string,controller:string,login_deadline:string,manual:boolean,
 events:{sequence:number,detail:string,kind:string}[],result?:{tests:Test[]},
 influence:{actor:string,started:string,ended:string}[]
}
const effects:Record<string,string>={planned:'Vorgemerkt',unknown:'Wirkung unklar',absent:'Nachweislich nicht ausgeführt',confirmed:'Bestätigt',rejected:'Fachlich abgelehnt'}
const booking=ref("normal")
const options:Record<string,string>={lost:'Antwortverlust nach Buchung',uncertain:'Wirkung bleibt unklar',delayed:'Verspätete Bestätigung',rejected:'Fachliche Ablehnung','not-sent':'Endgültig nicht ausgeführt','fail-after':'Fehler nach Buchung',normal:'Ohne MFA','no-detail':'Folgefenster fehlt',empty:'Nummer ist leer',warning:'Sichtbare Fehlermeldung','wrong-object':'REST meldet anderen Auftrag',missing:'Fehlendes Feld',mfa:'MFA erforderlich','customer-missing':'Kunde fehlt'}
const runs=ref<Run[]>([])
const selected=ref<Run>()
const scenario=ref('normal')
const busy=ref(false)
const message=ref('')
const live=ref(false)
const control=ref(false)
const frame=ref('')
const timer=ref(0)
const connection=uuid()
const isAdmin=props.user.role==='Admin'
const permitted=computed(()=>isAdmin||selected.value?.apps.every(a=>props.user.apps.some(app=>a===app)))
const own=computed(()=>selected.value?.actor===props.user.name&&permitted.value)
const versions=ref<{suite:string,revision:string,enabled:boolean,permitted:boolean,seq:number}[]>([])
const suite=ref('order-demo')
const allowed=computed(()=>versions.value.filter(v=>v.permitted&&v.enabled))
const revision=ref('')
const optionsData=ref<Mapping[]>([])
const environment=ref('')
const search=ref('')
const company=ref('')
const area=ref('')
const environments=computed(()=>optionsData.value.filter(x=>x.kind==='environment'&&x.enabled))
const mappings=computed(()=>optionsData.value.filter(x=>x.kind==='mapping'&&x.enabled&&x.environment===environment.value))
const companies=computed(()=>[...new Map(mappings.value.filter(x=>(x.company+' '+x.title).toLowerCase().includes(search.value.toLowerCase())).map(x=>[x.company,x.title])).entries()])
const areas=computed(()=>mappings.value.filter(m=>m.company===company.value))
const variant=computed(()=>areas.value.find(x=>x.key===area.value))
function chooseArea(){area.value=areas.value.length===1?areas.value[0].key:''}
function chooseCompany(){company.value=companies.value.length===1?companies.value[0][0]:'';chooseArea()}
function reset(){search.value='';chooseCompany()}
function selection(v:Mapping):Choice{
  return {environment:v.environment,company:v.company,organization:v.organization,channel:v.channel,division:v.division}
}
const report=ref<{url:string,email:string,boards:{title:string,url:string}[]}>()
async function load(){
  const config=await request<{revision:string,rows:Mapping[]}>('parameters')
  revision.value=config.revision
  optionsData.value=config.rows
  if(!environments.value.some(e=>e.key===environment.value)){
    environment.value=environments.value[0]?.key||''
    reset()
  }else if(!companies.value.some(([key])=>key===company.value))chooseCompany()
  else if(!variant.value)chooseArea()
  const data=await request<{versions:typeof versions.value}>('releases')
  versions.value=data.versions
  if(!allowed.value.some(v=>v.suite===suite.value))suite.value=allowed.value[0]?.suite||''
  report.value=await request('reports')
}
function refreshChoices(){
  load().catch(e=>message.value=e.message)
}
const remaining=computed(()=>Math.max(0,Math.ceil((Date.parse(selected.value?.login_deadline||'')-timer.value)/1000)))
const format=(value:string)=>new Intl.DateTimeFormat('de-DE',{timeZone:props.timezone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',timeZoneName:'shortOffset'}).format(new Date(value))
function clearFrame(){
  URL.revokeObjectURL(frame.value)
  frame.value=''
}
async function command(action:string,command?:unknown){
  const run=selected.value
  if(!run)return
  const response=await fetch('/api/v1/runs/'+run.execution_id+'/live/'+run.session_id,{
    method:'POST',headers:{'X-Portal':'1','Content-Type':'application/json'},body:JSON.stringify({action,connection,command})
  })
  if(!response.ok){
    if(response.status===401)window.dispatchEvent(new Event('signed-out'))
    if(action==='frame'){clearFrame();control.value=false}
    else message.value=(await response.json()).detail
    return
  }
  if(action==='frame'){
    const image=await response.blob()
    if(!live.value||selected.value?.session_id!==run.session_id||selected.value?.phase!==run.phase)return
    clearFrame()
    frame.value=URL.createObjectURL(image)
    control.value=response.headers.get('X-Mode')==='control'
  }else if(action==='release'){control.value=false;clearFrame()}
  else if(action!=='input'){message.value='';live.value=true;control.value=true}
}
async function close(){
  live.value=false
  clearFrame()
  if(control.value)await command('release')
  control.value=false
}
let navigation=0
let loadingSelection=false
async function show(id:string){
  const token=++navigation
  loadingSelection=true
  try{await selectRun(id,token,true)}
  finally{if(navigation===token)loadingSelection=false}
}
async function selectRun(id:string,token:number,navigate=false){
  const origin=location.hash
  if(selected.value?.execution_id!==id)await close()
  if(disposed||token!==navigation||origin!==location.hash)return
  const run=await request<Run>('runs/'+id)
  // Ein zwischenzeitlich geöffneter Direktlink hat Vorrang vor der alten Antwort.
  if(disposed||token!==navigation||origin!==location.hash)return
  if(selected.value?.phase!==run.phase){control.value=false;clearFrame()}
  selected.value=run
  if(run.state!=='Laufend') live.value=false
  if(navigate&&location.hash.slice(1)!==id) location.hash=id
}
const runId=/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/
function followLink(){
  const id=location.hash.slice(1)
  if(!disposed&&runId.test(id)&&id!==selected.value?.execution_id){
    show(id).catch(()=>{message.value='Gewählte Ausführung nicht verfügbar'})
  }
}
async function refresh(){
  const token=navigation
  timer.value=Date.now()
  runs.value=await request<Run[]>('runs')
  const id=location.hash.slice(1)||selected.value?.execution_id||runs.value[0]?.execution_id
  if(!disposed&&!loadingSelection&&token===navigation&&id&&runId.test(id))await selectRun(id,token)
}
let refreshTimer:number,frameTimer:number,disposed=false
async function poll(){
  try {if(!busy.value)await refresh()}
  catch{message.value='Laufdaten nicht verfügbar'}
  if(!disposed)refreshTimer=window.setTimeout(poll,500)
}
async function stream(){
  try{if(live.value)await command('frame')}catch{clearFrame()}
  if(!disposed)frameTimer=window.setTimeout(stream,200)
}
function disconnect(){
  if(!control.value||!selected.value)return
  const run=selected.value
  fetch('/api/v1/runs/'+run.execution_id+'/live/'+run.session_id,{method:'POST',keepalive:true,headers:{'X-Portal':'1','Content-Type':'application/json'},body:JSON.stringify({action:'release',connection})})
}
onMounted(()=>{load().catch(e=>message.value=e.message);window.addEventListener('pagehide',disconnect);window.addEventListener('hashchange',followLink);poll();stream()})
onUnmounted(()=>{window.removeEventListener('pagehide',disconnect);window.removeEventListener('hashchange',followLink);disposed=true;clearTimeout(refreshTimer);clearTimeout(frameTimer);close()})
async function start(){
  if(!variant.value)return
  busy.value=true
  message.value=''
  try{
    const response=await request<Run>('runs','POST',{request_id:uuid(),scenario:suite.value==='order-create'?booking.value:suite.value==='order-demo'?scenario.value:'normal',suite_id:suite.value,selection:selection(variant.value),settings_revision:revision.value})
    await show(response.execution_id)
    await refresh()
  }catch(e){message.value=(e as Error).message}
  finally{busy.value=false}
}
async function runAction(action:string){
  const current=selected.value
  if(!current)return
  busy.value=true
  message.value=''
  try{
    const result=await request<{entries:{execution_id:string,suite_id:string}[]}>('runs/'+current.execution_id+'/'+action,'POST',action==='restart'?{request_id:uuid()}:undefined)
    if(action==='restart'){
      const first=result.entries.find(e=>e.suite_id==='order-read')??result.entries[0]
      await show(first.execution_id)
    }
    await refresh()
  }catch(e){message.value=(e as Error).message}
  finally{busy.value=false}
}
function send(action:string,values:object){
  if(control.value)command('input',{action,...values,phase:selected.value?.phase,expires:0})
}
function click(event:MouseEvent){
  const box=(event.currentTarget as HTMLImageElement).getBoundingClientRect()
  send('click',{x:Math.floor(960*(event.clientX-box.left)/box.width),y:Math.floor(540*(event.clientY-box.top)/box.height)})
}
function type(e:KeyboardEvent){
  if(control.value&&e.key.length===1&&!e.ctrlKey&&!e.metaKey&&!e.altKey){e.preventDefault();send('type',{text:e.key})}
}
</script>
<template>
<div class="workbench">
<section class="launch">
  <div class="row launch-head"><h1>Auftrag prüfen</h1>
    <div v-if="allowed.length" class="row launch-controls">
      <div class="linked-field"><label>Aktive Suite<select v-model="suite" aria-label="Aktive Suite"><option v-for="v in allowed" :key="v.suite" :value="v.suite">{{v.suite}} · {{v.revision.slice(0,10)}}</option></select></label><SourceLink kind="drafts" label="Aktive Suite" @refresh="refreshChoices"/></div>
      <div class="linked-field" v-if="suite==='order-demo'"><label>Szenario<select v-model="scenario" aria-label="Szenario"><option v-for="value in ['normal','missing','mfa','no-detail','empty','warning','wrong-object']" :key="value" :value="value">{{options[value]}}</option></select></label><SourceLink label="Szenario"/></div>
      <div class="linked-field" v-if="suite==='order-create'"><label>Buchungssimulation
        <select v-model="booking" aria-label="Buchungssimulation"><option v-for="value in ['normal','lost','delayed','uncertain','not-sent','rejected','fail-after']" :key="value" :value="value">{{value==='normal'?'Bestätigte Buchung':options[value]}}</option></select>
        <small>Legt ausschließlich lokale Testdaten an.</small>
      </label><SourceLink label="Buchungssimulation"/></div>
      <button :disabled="busy||!variant" @click="start">{{busy?'Startet …':'Test starten'}}</button>
    </div>
    <span v-else>Keine aktive Suite mit passender Zuordnung.</span>
  </div>
  <fieldset class="selection" v-if="allowed.length">
    <legend>Testdaten</legend>
    <div class="row">
      <div class="linked-field"><label>Umgebung<select v-model="environment" @change="reset"><option v-for="env in environments" :key="env.key" :value="env.key">{{env.key}} · {{env.title}}</option></select></label><SourceLink kind="environment" label="Umgebung" @refresh="refreshChoices"/></div>
      <label>Kennung oder Bezeichnung<input v-model="search" type="search" @input="chooseCompany"></label>
      <div class="linked-field"><label>Buchungskreis<select v-model="company" @change="chooseArea"><option disabled value="">Bitte auswählen</option><option v-for="[id,title] in companies" :key="id" :value="id">{{id}} · {{title}}</option></select></label><SourceLink kind="mapping" label="Buchungskreis" @refresh="refreshChoices"/></div>
      <div class="linked-field"><label>Vertriebsbereich<select v-model="area"><option disabled value="">Bitte auswählen</option><option v-for="a in areas" :key="a.key" :value="a.key">{{a.organization}} / {{a.channel}} / {{a.division}}</option></select></label><SourceLink kind="mapping" label="Vertriebsbereich" @refresh="refreshChoices"/></div>
    </div>
    <p v-if="variant">1 Ausführung · {{variant.customer}} · {{variant.product}} · Parameterstand {{revision.slice(0,10)}}</p>
    <p v-else>{{areas.length?'Vertriebsbereich auswählen.':'Keine passende Zuordnung.'}}</p>
  </fieldset>
  <p v-if="message" role="alert">{{message}}</p>
</section>
  <section class="latest" v-if="selected">

    <div class="summary">
      <div class="row"><b>{{options[selected.scenario]}} · {{selected.state}}</b><span>{{format(selected.ready||selected.accepted)}}</span></div>
      <p><b v-if="selected.channel==='probe'">Probe · </b>{{selected.suite_id}} · Git {{selected.revision}}</p>
      <p v-if="selected.variant">{{selected.variant.environment}} · {{selected.variant.company}} · {{selected.variant.organization}} / {{selected.variant.channel}} / {{selected.variant.division}} · {{selected.variant.customer}} · {{selected.variant.product}} · {{selected.settings_revision?.slice(0,10)}}</p>
      <p>Ausführung {{selected.execution_id}}</p>
      <section v-if="selected.operation" class="operation">
        <h3>Schreibjournal · {{selected.operation.target}} · Simulation</h3>
        <p>{{selected.operation.action}} · Bestellreferenz <code>{{selected.operation.business_key}}</code></p>
        <p>Prüfquelle {{selected.operation.check_ref}} · {{effects[selected.operation.effect]}} · {{selected.operation.attempts}} {{selected.operation.attempts===1?'Versand':'Versandversuche'}}</p>
        <small>Erfasst {{format(selected.operation.recorded)}} <span v-if="selected.operation.checked">· Geprüft {{format(selected.operation.checked)}}</span></small>
        <p>„Suite neu starten“ prüft dieselbe Referenz. „Test starten“ erzeugt eine neue Schreibabsicht.</p>
      </section>
      <Findings v-if="selected.channel==='web'&&selected.ended" :key="selected.execution_id" :execution="selected.execution_id" :admin="isAdmin"/>
      <section v-if="selected.summary" class="process-report" aria-label="Prozessbericht">
        <h3>Gesamtergebnis · {{selected.summary.verdict||'Noch offen'}}</h3>
        <p>Ursachen {{selected.summary.causes.length}} · Abbruchfolgen {{selected.summary.counts.exit}} · Übersprungen {{selected.summary.counts.skipped}}</p>
        <p>Blockiert {{selected.summary.counts.blocked}} · Verpasst {{selected.summary.counts.missed}} · Abgebrochen {{selected.summary.counts.aborted}}</p>
        <p>Robot Framework · PASS {{selected.summary.counts.passed}} · FAIL {{selected.summary.counts.native_fail}} · SKIP {{selected.summary.counts.skipped}}</p>
        <div class="row">
          <button v-for="cause in selected.summary.causes" :key="cause.cause_id" class="secondary" @click="show(cause.execution_id)">
            {{cause.kind}} · {{cause.label}} · {{cause.source}}
          </button>
        </div>
      </section>
      <p v-else-if="selected.expiry?.details_expired">Details abgelaufen · {{selected.retained?.verdict}} · Ursachen {{selected.retained?.causes}}</p>
      <p v-else>Älterer Ergebnisstand ohne belegte Ursachen.</p>
      <p>Laufzustand · {{selected.run_state}} · Laufdauergrenze {{selected.duration_seconds}} s</p>
      <p v-if="selected.ready&&selected.deadline">Bereit {{format(selected.ready)}} · Start vor {{format(selected.deadline)}}</p>
      <strong v-if="selected.error_class">{{selected.error_class}} · </strong>
      <template v-if="isAdmin||own">
        <button v-if="!selected.expiry?.details_expired&&selected.channel!=='probe'&&!['Geplant','Wartend','Laufend'].includes(selected.run_state)" :disabled="busy" @click="runAction('restart')">{{selected.siblings.length>1?'Scope neu starten':'Suite neu starten'}}</button>
        <button v-else-if="selected.siblings.length>1" :disabled="busy" class="secondary" @click="runAction('stop-all')">Gesamten Lauf abbrechen</button>
      </template>
      <template v-if="selected.siblings?.length>1">
        <h3>Scope · {{selected.run_id}}</h3>
        <div class="row">
          <button v-for="entry in selected.siblings" :key="entry.execution_id" class="secondary" @click="show(entry.execution_id)">
            {{entry.suite_id}} · {{entry.state}} {{entry.blocked_by?' · Ursache '+selected.siblings.find(e=>e.execution_id===entry.blocked_by)?.suite_id:''}}
          </button>
        </div>
        <p v-for="v in selected.bindings" :key="v.target">{{v.target}} · {{v.value}} · {{v.source_id?'Quelle '+v.source_id+' / '+v.field:'Eigene Testdaten'}}</p>
      </template>
      <p v-if="selected.session_id">Browsersitzung {{selected.session_id}}</p>
      <p v-if="selected.manual"><b>Manuell beeinflusst</b></p>
      <p v-for="entry in selected.influence" :key="entry.started">{{entry.actor}} · {{format(entry.started)}} – {{entry.ended?format(entry.ended):'jetzt'}}</p>
      <strong v-if="selected.reason">{{selected.reason}}</strong>
      <p v-if="selected.phase==='starting'">Browser startet …</p>
      <div v-if="selected.phase==='login'">Anmeldung erforderlich · {{selected.variant?.environment}} · noch {{remaining}} Sekunden</div>
      <div v-if="selected.state==='Laufend'" class="row">
        <button v-if="permitted&&!live&&['view','login'].includes(selected.phase)" @click="live=true">Browser live öffnen</button>
        <button v-if="selected.phase==='login'&&selected.actor===user.name&&!control" @click="command('login')">Jetzt anmelden</button>
        <button v-if="selected.phase==='view'&&(isAdmin||own)&&!control" @click="command('take')">Steuerung übernehmen</button>
        <button v-if="control" @click="command('release')">Zurückgeben</button>
        <button v-if="live" class="secondary" @click="close">Ansicht schließen</button>
        <button v-if="isAdmin||own" class="secondary" @click="request('runs/'+selected.execution_id+'/stop','POST')">Abbrechen</button>
      </div>
      <button v-if="['Geplant','Wartend'].includes(selected.state)&&(isAdmin||own)" @click="request('runs/'+selected.execution_id+'/stop','POST')">Abbrechen</button>
      <div v-if="live">
        <p>{{control?'Steuerung aktiv · Der Test läuft weiter':'Schreibgeschützte Ansicht'}}</p>
        <img v-if="frame" :src="frame" alt="Live-Browser" tabindex="0" draggable="false" @click="click" @keydown="type" @wheel.prevent="send('scroll',{delta:Math.sign($event.deltaY)*180})">
        <p v-else>Geschützte Sitzung · Bild noch nicht freigegeben</p>
      </div>
      <p v-for="event in selected.events.filter(e=>e.kind==='step')" :key="event.sequence">Schritt · {{event.detail}}</p>
      <template v-if="selected.result">
        <details v-for="test in selected.result.tests" :key="test.name" open>
          <summary><b>{{test.status}} · {{test.name}}</b></summary>
          <p v-if="test.tags.includes('robot:exit')">Abbruchbedingt nicht ausgeführt</p>
          <p>{{test.tags.join(' · ')}}</p>
          <div v-for="step in test.steps" :key="step.id||step.name" class="measurement">
            <b>{{step.status}} · {{step.name}}</b>
            <div v-if="step.expected">{{step.id}} · Aufruf {{step.invocation||1}} · {{step.expected}}</div>
            <div v-if="step.source">Quelle {{step.source}} · Wert {{step.observed}}</div>
            <small>Gesamt {{step.duration_ms.toLocaleString('de-DE')}} ms · Reaktion {{step.reaction_ms==null?'nicht ermittelt':step.reaction_ms.toLocaleString('de-DE')+' ms'}}</small>
          </div>
        </details>
        <p v-if="selected.expiry?.raw_expired">Rohbelege abgelaufen</p>
        <div v-else class="row"><a v-for="file in ['report.html','log.html','output.xml']" :key="file" :href="'/api/v1/runs/'+selected.execution_id+'/files/'+file">{{file}}</a></div>
      </template>
    </div>
    <h2>Letzte Testläufe</h2>
    <button class="history row" v-for="run in runs" :key="run.execution_id" @click="show(run.execution_id)">
      <span>{{format(run.ready||run.accepted)}} · {{run.actor}}</span><span>{{run.channel==='probe'?'Probe · '+run.suite_id:options[run.scenario]}}</span><b>{{run.state}}</b>
    </button>
  </section>
  <div class="work-groups">
    <section class="work-group">
      <h2>Tests vorbereiten</h2>
      <Authoring ref="author" v-if="isAdmin||props.user.apps.includes('SAP')" :allowed="isAdmin||props.user.apps.includes('Salesforce')" :settings="revision" :selection="variant?selection(variant):undefined" @opened="show"/>
      <Recorder v-if="isAdmin||props.user.apps.includes('SAP')"/>
      <Scopes :admin="isAdmin" :suites="allowed.map(v=>v.suite)" :selection="variant?selection(variant):undefined" :revision="revision" :uuid="uuid" @show="show"/>
    </section>
    <section class="work-group reports" v-if="report">
      <h2>Berichte</h2>
      <a :href="report.url" target="_blank" rel="noopener">Metabase-Bericht öffnen</a>
      <small>{{report.email}}</small>
      <div class="board-links">
        <a v-for="board in report.boards" :key="board.url" :href="board.url" target="_blank" rel="noopener">{{board.title}}</a>
      </div>
      <HistoryQuestion/>
    </section>
  </div>
  <p v-if="!runs.length" class="no-runs">Es liegen noch keine Testläufe vor.</p>
</div>
</template>
<style scoped>
.measurement{margin:10px 0;padding:10px 16px;border-left:3px solid #26716e;background:#f1f6f8}
.row select{width:auto;margin:0}
.summary{padding:20px;background:#f1f6fa;border-radius:12px;margin:20px 0;overflow-wrap:anywhere}
.summary .row{margin:12px 0}
img{aspect-ratio:16/9;width:100%;display:block;border:1px solid #7995aa}
.history{width:100%;padding:16px 4px;border-radius:0;border-top:1px solid #d7e1ea;background:white;color:#234760;font-weight:400}
.history:hover{background:#edf8f5}
h2{font-size:18px;margin:26px 0 12px}
</style>
