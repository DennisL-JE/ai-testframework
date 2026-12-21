<script setup lang="ts">
import {ref,onUnmounted} from 'vue'
import {request} from './client'
const props=defineProps<{cause:string,admin:boolean}>()
type Ticket={key:string,status:string,title:string,url:string,similarity:number}
type Draft={id:string,state:string,kind:string,validation?:string,revision?:string,response?:string,draft:{title:string,body:string,diff?:string,enabled?:boolean,matches:Ticket[]}}
type Job={id:string,owner_name:string,action:{title:string,body:string}}
const item=ref<Draft>()
const title=ref('')
const body=ref('')
const operation=ref('')
const ticket=ref('')
const loading=ref(false)
const message=ref('')
const inbox=ref<Job[]>()
let disposed=false,timer:number
async function run(fn:()=>Promise<void>){
  loading.value=true
  message.value=''
  try{await fn()}catch(e){message.value=(e as Error).message}
  finally{loading.value=false}
}
async function begin(kind:string){
  clearTimeout(timer)
  item.value=undefined
  const doc=await request<Draft>('followup/causes/'+props.cause,'POST',{kind})
  title.value=doc.draft.title
  body.value=doc.draft.body
  ticket.value=''
  operation.value=kind==='Jira'?'Anlegen':kind==='Korrektur'?'Speichern':'Weitergeben'
  item.value=doc
}
function poll(doc:Draft){
  if(disposed)return
  item.value=doc
  if(doc.state==='Bestätigt'||['running','queued'].includes(doc.validation||'')){
    timer=window.setTimeout(()=>run(async()=>poll(await request<Draft>('followup/drafts/'+doc.id))),900)
  }
}
async function decide(approved:boolean){
  if(!item.value)return
  const action=approved?{approved,operation:operation.value,key:operation.value==='Ergänzen'||operation.value==='Verknüpfen'?ticket.value:undefined,title:title.value,body:body.value}:{approved}
  poll(await request<Draft>('followup/drafts/'+item.value.id,'POST',action))
}
async function toggle(enabled:boolean){
  await request('followup/write','PUT',{enabled})
  message.value=enabled?'Jira-Schreibzugang lokal aktiviert. Für jede Aktion ist eine neue Bestätigung nötig.':'Jira-Schreibzugang gesperrt.'
}
const validation:Record<string,string>={passed:'Entwurfsprüfung bestanden',policy:'Import nicht zugelassen',lint:'Robocop meldet Fehler',dryrun:'Dry-Run fehlgeschlagen',error:'Prüfung abgebrochen',queued:'Prüfung vorgemerkt',running:'Prüfung läuft'}
onUnmounted(()=>{disposed=true;clearTimeout(timer)})
</script>
<template>
<details>
  <summary>Folgeaktion vorbereiten</summary>
  <fieldset :disabled="loading||item?.state==='Bestätigt'">
    <legend>Lokale Simulation</legend>
    <div class="row">
      <button class="secondary" @click="run(()=>begin('Korrektur'))">Korrektur anfordern</button>
      <button class="secondary" @click="run(()=>begin('Übergabe'))">Übergabe vorbereiten</button>
      <button class="secondary" @click="run(()=>begin('Jira'))">Offene Jira-Tickets suchen</button>
    </div>
    <p role="status">{{loading?'Bitte warten …':message}}</p>
    <template v-if="item">
      <h4>{{item.kind}} · {{item.state}}</h4>
      <template v-if="item.state==='Entwurf'">
        <template v-if="item.kind==='Korrektur'">
          <p>{{title}} Die Änderung betrifft die Wartebedingung oder Fehlerdiagnose. Die fachliche Prüfung bleibt erhalten. Der Entwurf erhält keine Freigabe.</p>
          <pre>{{item.draft.diff}}</pre>
        </template>
        <template v-else>
          <p v-if="item.kind==='Übergabe'">Empfänger ist der interne Entwicklungseingang der Portaladmins.</p>
          <template v-else>
            <p v-if="!item.draft.matches.length">Keine offenen ähnlichen Tickets gefunden.</p>
            <p v-for="hit in item.draft.matches" :key="hit.key">
              <a :href="hit.url" target="_blank" rel="noopener">{{hit.key}} · {{hit.title}}</a>
              · {{hit.status}} · Ähnlichkeit {{Math.round(hit.similarity*100)}} %
            </p>
            <p v-if="!item.draft.enabled">Jira-Schreibzugang gesperrt. Nach Aktivierung die Suche erneut starten.</p>
            <label>Jira-Aktion<select v-model="operation"><option>Anlegen</option><option v-if="item.draft.matches.length">Ergänzen</option><option v-if="item.draft.matches.length">Verknüpfen</option></select></label>
            <label v-if="operation!=='Anlegen'">Offenes Ticket<select v-model="ticket"><option disabled value="">Auswählen</option><option v-for="entry in item.draft.matches" :key="entry.key">{{entry.key}}</option></select></label>
          </template>
          <label>Betreff<input v-model.trim="title" maxlength="200"></label>
          <label>Auftrag und Belege<textarea rows="5" v-model.trim="body" maxlength="4000"></textarea></label>
        </template>
        <div class="row">
          <button :disabled="!title||!body||(item.kind==='Jira'&&(!item.draft.enabled||(operation!=='Anlegen'&&!ticket)))" @click="run(()=>decide(true))">{{operation}} bestätigen</button>
          <button class="secondary" @click="run(()=>decide(false))">Entwurf ablehnen</button>
        </div>
      </template>
      <p v-if="item.validation">Git {{item.revision?.slice(0,10)}} · {{validation[item.validation]}}</p>
      <a v-if="item.response" :href="'/api/v1/followup/tickets/'+item.response" target="_blank" rel="noopener">Ticket {{item.response}}</a>
      <p v-if="item.state==='Ausgang ungeklärt'">Jira prüfen. Keine automatische Wiederholung.</p>
    </template>
    <details v-if="admin">
      <summary>Entwicklungseingang und Jira-Zugang</summary>
      <div class="row">
        <button class="secondary" @click="run(async()=>{inbox=await request<Job[]>('followup/inbox')})">Eingang öffnen</button>
        <button class="secondary" @click="run(()=>toggle(true))">Jira-Schreibzugang aktivieren</button>
        <button class="secondary" @click="run(()=>toggle(false))">Jira-Schreibzugang sperren</button>
      </div>
      <p v-if="inbox&&!inbox.length">Noch keine Übergaben.</p>
      <article v-for="job in inbox" :key="job.id"><b>{{job.action.title}} · {{job.owner_name}}</b><p>{{job.action.body}}</p></article>
    </details>
  </fieldset>
</details>
</template>
<style scoped>
textarea, input{width:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style>
