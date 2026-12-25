<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {ref,computed,onBeforeUnmount} from 'vue'
import {request,uuid} from './client'
type Selection={environment:string,company:string,organization:string,channel:string,division:string}
type Guide={description:string,expected:string|null,field:string,response:string,rest:boolean,operation:string}
type Proposal={id:string,revision:string|null,guide:Guide,similar:{suite:string}[],questions:string[],fields:string[],keywords:string[],source?:string,diff?:string,status?:string,diagnosis?:string}
const props=defineProps<{settings:string,selection?:Selection,allowed:boolean}>()
const emit=defineEmits<{opened:[id:string]}>()
const text=ref(''),page=ref(''),recording=ref(''),file=ref<File>(),busy=ref(false),error=ref('')
const records=ref<{id:string,steps:unknown[]}[]>([]),items=ref<{id:string,title:string}[]>([])
const proposal=ref<Proposal>(),original=ref(''),waiting=ref(false)
const root=ref<HTMLDetailsElement>()
let timer:number
const changed=computed(()=>JSON.stringify(proposal.value?.guide)!==original.value)
const ready=computed(()=>!!(proposal.value?.status==='passed'&&!changed.value&&props.allowed&&props.selection))
function update(data:Proposal){
  proposal.value=data
  original.value=JSON.stringify(data.guide)
  waiting.value=['queued','running'].includes(data.status||'')
  clearTimeout(timer)
  if(waiting.value)timer=window.setTimeout(()=>run('load',data.id),950)
}
async function encoded(){
 const value=file.value
 if(!value)return {}
 if(value.size>3000000)throw Error('Die Datei darf höchstens 3 MB groß sein.')
 const content=await new Promise<string>((ok,fail)=>{
   const reader=new FileReader()
   reader.onload=()=>ok(String(reader.result).split(',')[1])
   reader.onerror=()=>fail(Error('Datei nicht lesbar'))
   reader.readAsDataURL(value)
 })
 return {filetype:value.name.split('.').pop()?.toLowerCase(),content}
}
async function load(){
 items.value=await request('authoring')
 records.value=await request('recordings')
}
async function run(action:string,id=''){
 if(busy.value)return
 busy.value=true
 error.value=''
 const row=proposal.value
 try{
  if(action==='list')await load()
  else if(action==='load')update(await request<Proposal>('authoring/'+id))
  else if(action==='generate'){
   const generated=await request<Proposal>('authoring','POST',{text:text.value,page:page.value||null,recording:recording.value||null,...await encoded()})
   update(generated)
   await load()
  }else if(row&&action==='save'){
   update(await request<Proposal>('authoring/'+row.id,'PUT',{parent:row.revision,guide:row.guide}))
  }else if(row&&ready.value){
   const base='authoring/'+row.id
   const approval=await request<{id:string}>(base+'/decisions','POST',{revision:row.revision,settings_revision:props.settings,selection:props.selection,operation:row.guide.operation,approved:action==='grant'})
   const ticket=await request<{execution_id:string}>(base+'/start','POST',{permission:approval.id,request_id:uuid()})
   if(root.value)root.value.open=false
   emit('opened',ticket.execution_id)
  }
 }catch(e){error.value=(e as Error).message;waiting.value=false}
 finally{busy.value=false}
}
function openProposal(id:string){
 if(!root.value||busy.value||waiting.value)return
 root.value.open=true
 root.value.scrollIntoView({block:'start'})
 run('load',id)
}
defineExpose({openProposal})
onBeforeUnmount(()=>clearTimeout(timer))
</script>
<template>
<details ref="root" @toggle="root?.open&&run('list')">
 <summary>Test mit KI entwerfen</summary>
 <p>Lokale Auftragsprüfung · Quellen eingeben, Soll bestätigen und erst danach eine isolierte Probe starten.</p>
 <p v-if="error" role="alert">{{error}}</p>
 <p v-if="busy||waiting" role="status">{{waiting?'Robot prüft die Datei …':'Bitte warten …'}}</p>
 <fieldset :disabled="busy||waiting">
  <legend>1 · Ausgangsmaterial</legend>
  <label>Fachlicher Ablauf<textarea rows="3" v-model="text" maxlength="16000" placeholder="Auftrag anzeigen und die Nummer mit der REST-Auskunft vergleichen."></textarea></label>
  <div class="grid">
    <label>Dokument oder OpenAPI-Datei<input type="file" accept=".docx,.pdf,.png,.jpg,.jpeg,.json" @change="file=($event.target as HTMLInputElement).files?.[0]"></label>
    <div class="linked-field"><label>Confluence-Seite<select v-model="page"><option value="">Keine</option><option value="100">100 · Auftragskontrolle</option><option value="101">101 · Beispiel mit Sollwert</option></select></label><SourceLink label="Confluence-Seite" source="Freigegebene Seiten der lokalen Confluence-Simulation."/></div>
    <div class="linked-field"><label>Eigene Aufnahme<select v-model="recording"><option value="">Keine</option><option v-for="r in records" :key="r.id" :value="r.id">{{r.id.slice(0,8)}} · {{r.steps.length}} Aktionen</option></select></label><SourceLink kind="recordings" label="Eigene Aufnahme" @refresh="run('list')"/></div>
  </div>
  <p>DOCX, PDF, PNG, JPEG oder OpenAPI 3 als JSON bis 3 MB. Werte aus Abbildungen bitte bestätigen. Ungeprüfte Bildinhalte bleiben lokal.</p>
  <button :disabled="!(text.trim()||file||recording||page)" @click="run('generate')">Vorschlag erstellen</button>
  <div class="linked-field" v-if="items.length"><label>Eigene Erstellungsstände<select :value="proposal?.id||''" @change="run('load',($event.target as HTMLSelectElement).value)"><option value="" disabled>Stand laden</option><option v-for="i in items" :key="i.id" :value="i.id">{{i.id.slice(0,8)}} · {{i.title}}</option></select></label><SourceLink label="Eigene Erstellungsstände" source="Eigene gespeicherte Vorschläge aus „Test mit KI entwerfen“."/></div>
  <p v-else>Keine Erstellungsstände vorhanden.</p>
 </fieldset>
 <template v-if="proposal">
  <fieldset :disabled="busy||waiting">
    <legend>2 · Fachliche Prüfung</legend>
    <p v-for="q in proposal.questions" :key="q" class="question">{{q}}</p>
    <p v-if="proposal.similar.length">Ähnliche Suite · {{proposal.similar[0].suite}}. Eine Zusammenführung prüfen.</p>
    <p>Vorgeschlagene Bausteine · {{proposal.keywords.join(' · ')}}</p>
    <p>{{proposal.fields.join(' · ')}}</p>
    <form @submit.prevent="run('save')">
     <label>Prüfziel<input required maxlength="180" v-model="proposal.guide.description"></label>
     <div class="grid">
       <div class="linked-field"><label>UI-Bezug<select v-model="proposal.guide.field"><option value="id=number">Auftragsnummer · id=number</option></select></label><SourceLink label="UI-Bezug"/></div>
       <label>Erwartete Auftragsnummer<input required pattern="[0-9]{1,8}" v-model="proposal.guide.expected"></label>
       <div class="linked-field"><label>REST-Bezug<select v-model="proposal.guide.response"><option value="number">Auskunft · number</option></select></label><SourceLink label="REST-Bezug"/></div>
       <label>Weitere Aktion<select v-model="proposal.guide.operation"><option value="lesen">Nur lesen</option><option value="anlegen">Auftrag anlegen</option><option value="löschen">Löschung prüfen</option></select></label>
     </div>
     <label><input type="checkbox" v-model="proposal.guide.rest"> Nummer per REST abgleichen</label>
     <button :disabled="!!proposal.revision&&!changed">Speichern und Dry-Run starten</button>
    </form>
    <p v-if="changed">Änderungen noch nicht geprüft. Vorherige Zustimmung gilt für diesen Stand nicht.</p>
    <p v-else-if="proposal.diagnosis">{{proposal.diagnosis}} · {{proposal.revision?.slice(0,10)}}</p>
    <details v-if="proposal.diff"><summary>Änderungen anzeigen</summary><pre>{{proposal.diff}}</pre></details>
    <details v-if="proposal.source"><summary>RF-Datei anzeigen</summary><pre>{{proposal.source}}</pre></details>
  </fieldset>
  <fieldset v-if="proposal.status==='passed'&&!changed" :disabled="busy">
    <legend>3 · Geführte Probe</legend>
    <p>Es werden keine Daten reserviert. Die Probe kann reguläre Läufe mit denselben Daten stören. Die Anmeldung erteilt keine Schreibfreigabe.</p>
    <p v-if="!allowed">Berechtigung für SAP und Salesforce erforderlich.</p>
    <p v-else-if="!selection">Zuerst Testdaten oben auswählen.</p>
    <p v-else>{{selection.environment}} · {{selection.company}} · {{selection.organization}}/{{selection.channel}}/{{selection.division}} · {{settings.slice(0,10)}}</p>
    <p v-if="proposal.guide.operation==='löschen'">Kein berechtigter Löschskill. Löschen bleibt gesperrt.</p>
    <button v-if="proposal.guide.operation==='anlegen'" :disabled="!ready" @click="run('grant')">Einmalige Anlage erlauben und Probe starten</button>
    <button class="secondary" :disabled="!ready" @click="run('deny')">{{proposal.guide.operation==='lesen'?'Lesende Probe starten':'Ablehnen und ohne Schreiben prüfen'}}</button>
  </fieldset>
 </template>
</details>
</template>
<style scoped>
fieldset{min-width:0;border:1px solid #d1dee7;border-radius:8px;margin:1rem 0;padding:1rem}
legend{font-size:1rem;font-weight:650}
label{display:block;margin:.6rem 0}
textarea{display:block;box-sizing:border-box;width:100%;font:inherit;border:1px solid #a7bac8;padding:.7rem;border-radius:.4rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:.7rem}
.question{background:#fff5d9;padding:.8rem;border-left:4px solid #c68b08}
pre{max-height:22rem;overflow:auto}
button{margin:.3rem}
</style>
