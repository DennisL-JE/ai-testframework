<script setup lang="ts">
import {computed,nextTick,onMounted,onUnmounted,ref} from 'vue'
import type {components} from './api'
import {request,type User} from './client'
import {useReport} from './report'
import ReportAnswer from './ReportAnswer.vue'
import Icon from './Icon.vue'

defineProps<{user:User,title:string}>()
const emit=defineEmits<{profile:[],logout:[],proposal:[id:string],test:[id:string]}>()
type Agent=components['schemas']['PromptAgent']
type Mode=Agent['agent']|'Suche'
type SearchTest={id:string,name:string,goal:string,tags:string[],steps:{keyword:string,expect:string}[]}
type TestCatalog={suites:{id:string,tests:SearchTest[]}[]}
type Proposal={id:string,guide:{description:string},questions:string[]}
const names={Bericht:'Report',Erstellen:'Test erstellen',Suche:'Suche'}
const icons={Bericht:'report',Erstellen:'drafts',Suche:'agent'}
const bar=ref<HTMLElement>(),input=ref<HTMLInputElement>(),selector=ref<HTMLButtonElement>(),avatar=ref<HTMLButtonElement>()
const popup=ref<'agents'|'profile'|'result'>()
const mode=ref<Mode>('Suche')
const agents=ref<Agent[]>([])
const loading=ref(false),agentError=ref('')
const texts=ref<Record<Mode,string>>({Bericht:'',Erstellen:'',Suche:''})
const search=ref<{query:string,items:{id:string,name:string,suite:string,goal:string}[]}>()
const proposals=ref<{text:string,proposal:Proposal}[]>([])
const pending=ref(false),failure=ref('')
const report=useReport()
const busy=computed(()=>pending.value||report.state.busy)
const hasOutput=computed(()=>mode.value==='Bericht'?report.state.entries.length||report.state.error:mode.value==='Erstellen'?proposals.value.length:search.value)
const limit=computed(()=>mode.value==='Erstellen'?16000:mode.value==='Bericht'?500:400)
const canSend=computed(()=>!busy.value&&texts.value[mode.value].trim().length>=(mode.value==='Bericht'?2:1))

async function pick(){
  if(popup.value==='agents'){popup.value=undefined;return}
  popup.value='agents'
  if(loading.value)return
  agents.value=[]
  loading.value=true
  agentError.value=''
  try{agents.value=await request<Agent[]>('ai/agents')}
  catch(e){agentError.value=(e as Error).message}
  finally{loading.value=false}
}
function choose(value:Mode){
  mode.value=value
  failure.value=''
  popup.value=hasOutput.value?'result':undefined
  nextTick(()=>input.value?.focus())
}
function dismiss(event:Event){
  if(!bar.value?.contains(event.target as Node))popup.value=undefined
}
function escape(){
  const source=popup.value==='profile'?avatar:popup.value==='agents'?selector:input
  popup.value=undefined
  source.value?.focus()
}
onMounted(()=>{
  document.addEventListener('pointerdown',dismiss)
  document.addEventListener('focusin',dismiss)
})
onUnmounted(()=>{
  document.removeEventListener('pointerdown',dismiss)
  document.removeEventListener('focusin',dismiss)
})
async function find(query:string){
  const catalog=await request<TestCatalog>('catalog')
  const words=query.toLocaleLowerCase('de').split(/\s+/)
  const items=catalog.suites.flatMap(s=>s.tests.filter(t=>{
    const haystack=[s.id,t.name,t.goal,t.id,...t.tags,...t.steps.flatMap(step=>[step.keyword,step.expect])].join(' ').toLocaleLowerCase('de')
    return words.every(word=>haystack.includes(word))
  }).map(t=>({id:t.id,name:t.name,goal:t.goal,suite:s.id})))
  search.value={query,items}
}
async function send(){
  if(!canSend.value||popup.value==='agents')return
  const target=mode.value
  const text=texts.value[target].trim()
  popup.value='result'
  failure.value=''
  pending.value=true
  try{
    if(target==='Suche')await find(text)
    else if(target==='Bericht'){
      await report.ask(text)
      if(report.state.error)return
    }else{
      const proposal=await request<Proposal>('authoring','POST',{text})
      proposals.value.unshift({text,proposal})
    }
    texts.value[target]=''
  }catch(e){failure.value=(e as Error).message}
  finally{pending.value=false}
}
function clear(){
  if(mode.value==='Bericht')report.clear()
  else if(mode.value==='Erstellen')proposals.value=[]
  else search.value=undefined
  texts.value[mode.value]=''
  failure.value=''
  escape()
}
</script>
<template>
<header class="topbar" ref="bar" @keydown.esc="escape">
  <b class="brand"><span class="mark">✓</span>{{title}}</b>
  <form class="command" @submit.prevent="send" role="search" aria-label="Katalogsuche und KI">
    <button type="button" class="circle agent-trigger" ref="selector" aria-label="Agent auswählen" :title="'Agent auswählen · '+names[mode]"
            :aria-expanded="popup==='agents'" :disabled="busy" @click="pick"><Icon :name="icons[mode]"/></button>
    <span v-if="mode!=='Suche'" class="active-agent">{{names[mode]}}</span>
    <input ref="input" v-model="texts[mode]" autocomplete="off" placeholder="mein Prompt oder Suche"
           :aria-label="mode==='Suche'?'Testkatalog durchsuchen':'Prompt für '+names[mode]" :maxlength="limit" :readonly="busy"
           @click="popup=hasOutput||busy?'result':undefined">
    <button v-if="hasOutput" type="button" class="circle history-button" title="Verlauf anzeigen" aria-label="Verlauf anzeigen"
            :aria-expanded="popup==='result'" @click="popup=popup==='result'?undefined:'result'"><Icon name="chat"/></button>
    <button class="circle send" :disabled="!canSend" :aria-label="mode==='Suche'?'Suchen':'Senden'" :title="mode==='Suche'?'Suchen':'Senden'">
      <Icon :name="mode==='Suche'?'search':'send'"/>
    </button>
    <div v-if="popup==='agents'" class="popover options" role="group" aria-label="Agentenauswahl">
      <strong>Agent auswählen</strong>
      <button type="button" :aria-pressed="mode==='Suche'" @click="choose('Suche')">
        <Icon name="search"/>Ohne Agent suchen<Icon v-if="mode==='Suche'" name="check"/>
      </button>
      <p v-if="loading" role="status">Zuordnungen werden geprüft …</p>
      <p v-if="agentError" role="alert">{{agentError}}</p>
      <button type="button" v-for="item in agents" :key="item.agent" :aria-label="names[item.agent]" :disabled="!!item.reason"
              :aria-pressed="mode===item.agent" :aria-describedby="item.reason?'reason-'+item.agent:undefined" @click="choose(item.agent)">
        <Icon :name="icons[item.agent]"/><span>{{names[item.agent]}}<small v-if="item.reason" :id="'reason-'+item.agent">{{item.reason}}</small></span>
        <Icon v-if="mode===item.agent" name="check"/>
      </button>
    </div>
  </form>
  <div class="profile-anchor">
    <span class="demo-label">Lokale Demo</span>
    <button class="circle avatar" ref="avatar" aria-label="Profilmenü" :title="user.name+' · '+user.role"
            :aria-expanded="popup==='profile'" @click="popup=popup==='profile'?undefined:'profile'">{{user.name.slice(0,1).toUpperCase()}}</button>
    <div v-if="popup==='profile'" class="popover options account-options">
      <strong>{{user.name}} · {{user.role}}</strong>
      <button @click="popup=undefined;emit('profile')"><Icon name="profile"/>Profil</button>
      <button @click="popup=undefined;emit('logout')"><Icon name="logout"/>Abmelden</button>
    </div>
  </div>
  <div v-if="popup==='result'" class="popover output" role="region" :aria-label="mode==='Suche'?'Suchergebnisse':'Unterhaltung'">
    <div class="row output-title">
      <strong>{{mode==='Suche'?'Suchergebnisse':names[mode]}}</strong>
      <button class="reset" v-if="hasOutput" :disabled="busy" @click="clear">{{mode==='Suche'?'Leeren':'Neue Unterhaltung'}}</button>
      <button class="circle" aria-label="Schließen" @click="escape"><Icon name="close"/></button>
    </div>
    <p v-if="busy" role="status">{{mode==='Suche'?'Katalog wird durchsucht …':mode==='Bericht'?'Bericht wird abgerufen …':'Vorschlag wird erstellt …'}}</p>
    <p v-else-if="failure" role="alert">{{failure}}</p>
    <template v-else-if="mode==='Suche'&&search">
      <p v-if="!search.items.length" role="status">Keine Tests für „{{search.query}}“ gefunden.</p>
      <p v-else role="status">{{search.items.length}} Treffer für „{{search.query}}“</p>
      <button v-for="item in search.items" :key="item.id" class="hit" @click="popup=undefined;emit('test',item.id)">
        <b>{{item.name}}</b><small>{{item.suite}} · {{item.goal}}</small>
      </button>
    </template>
    <template v-else-if="mode==='Bericht'">
      <p v-if="report.state.error" role="alert">{{report.state.error}}</p>
      <article v-for="(entry,i) in [...report.state.entries].reverse()" :key="i">
        <b>{{entry.text}}</b>
        <ReportAnswer :answer="entry.answer"/>
      </article>
    </template>
    <template v-else>
    <article v-for="entry in proposals" :key="entry.proposal.id">
      <b>{{entry.text}}</b>
      <p>{{entry.proposal.guide.description}}</p>
      <p v-for="q in entry.proposal.questions" :key="q">{{q}}</p>
      <button @click="popup=undefined;emit('proposal',entry.proposal.id)">Entwurf bearbeiten</button>
    </article>
    </template>
  </div>
</header>
</template>
