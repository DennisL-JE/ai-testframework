<script setup lang="ts">
import {computed, nextTick, ref, provide, onUnmounted} from 'vue'
import type {User} from './client'
import Accounts from './Accounts.vue'
import Catalog from './Catalog.vue'
import Drafts from './Drafts.vue'
import Icon from './Icon.vue'
import Parameters from './Parameters.vue'
import Records from './Records.vue'
import Runs from './Runs.vue'
import ServiceHealth from './ServiceHealth.vue'
import TopBar from './TopBar.vue'
import {conversation,reportKey} from './report'
import Profiles from './Profiles.vue'
import Thresholds from './Thresholds.vue'
import Retention from './Retention.vue'
import Skills from './Skills.vue'
import Models from './Models.vue'
import Findings from './Findings.vue'
import JiraSettings from './JiraSettings.vue'
import StatusLabels from './StatusLabels.vue'
import Definitions from './Definitions.vue'
import SourceDialog from './SourceDialog.vue'
import {sourceKey,type SourceRequest} from './sources'
import './workspace.css'

provide(reportKey,conversation())

const props=defineProps<{user:User,timezone:string,title:string,version:string,error:string}>()
defineEmits<{logout:[]}>()
const admin=props.user.role==='Admin'
const groups=[
  {title:'Arbeitsbereich',items:[
    {id:'runs',label:'Testläufe'},
    {id:'catalog',label:'Testkatalog'},
    {id:'drafts',label:'Entwürfe'}
  ]},
  {title:'Stammdaten',items:[
    {id:'definitions',label:'Definitionen'},
    {id:'settings',label:'Parameter verwalten'},
    {id:'users',label:'Benutzer verwalten'},
    {id:'labels',label:'Statusbezeichnungen'}
  ]},
  {title:'Teststeuerung',items:[
    {id:'profiles',label:'Zeitgrenzen verwalten'},
    {id:'thresholds',label:'Stabilität und Laufzeit bewerten'},
    {id:'rules',label:'Analyseregeln'}
  ]},
  {title:'KI und Integration',items:[
    {id:'models',label:'KI-Zugänge und Verbrauch'},
    {id:'skills',label:'Skills und Lesequellen'},
    {id:'jira',label:'Jira und Übergaben'}
  ]},
  {title:'Betrieb',items:[
    {id:'records',label:'Erzeugte Daten'},
    {id:'retention',label:'Aufbewahrungsfristen'},
    {id:'service',label:'Dienstzustand und Neustarts'}
  ]}
] as const
type Page=typeof groups[number]['items'][number]['id']|'profile'
const page=ref<Page>('runs')
const folded=ref<Record<string,boolean>>({})
const panels=ref<SourceRequest[]>([])
if(admin)provide(sourceKey,(source)=>panels.value.push(source))
function closePanel(){
  const source=panels.value.pop()
  source?.refresh?.()
}
const narrow=window.matchMedia('(max-width: 850px)')
const compact=ref(narrow.matches)
function adapt(){compact.value=narrow.matches}
narrow.addEventListener('change',adapt)
onUnmounted(()=>narrow.removeEventListener('change',adapt))
const toggleText=computed(()=>compact.value?'Menü ausklappen':'Menü einklappen')
const main=ref<HTMLElement>()
const runs=ref<InstanceType<typeof Runs>>()
const catalog=ref<InstanceType<typeof Catalog>>()
async function navigate(to:Page){
  page.value=to
  const group=groups.find(group=>group.items.some(item=>item.id===to))
  if(group)folded.value[group.title]=false
  await nextTick()
  main.value?.focus({preventScroll:true})
  window.scrollTo(0,0)
}
async function proposal(id:string){
  await navigate('runs')
  runs.value?.openProposal(id)
}
async function findTest(id:string){
  await navigate('catalog')
  catalog.value?.reveal(id)
}
function openProbe(id:string){
  location.hash=id
  navigate('runs')
}
</script>
<template>
<div class="workspace" :class="{compact}">
  <TopBar :user="user" :title="title" @profile="navigate('profile')" @logout="$emit('logout')" @proposal="proposal" @test="findTest"/>
  <nav class="rail" aria-label="Hauptmenü">
    <div id="actions">
      <div v-for="(group,index) in groups.slice(0,admin?groups.length:1)" :key="group.title" class="nav-group">
        <button class="nav-toggle" :aria-label="group.title" :aria-expanded="!folded[group.title]" :aria-controls="'nav-'+index"
                :title="group.title" @click="folded[group.title]=!folded[group.title]">
          <span v-if="!compact">{{group.title}}</span><Icon :name="folded[group.title]?'right':'down'"/>
        </button>
        <div v-show="!folded[group.title]" :id="'nav-'+index">
          <button v-for="item in group.items" :key="item.id" :aria-label="item.label" :title="compact?item.label:undefined"
                  :aria-current="page===item.id?'page':undefined" @click="navigate(item.id)">
            <Icon :name="item.id"/><span v-if="!compact">{{item.label}}</span>
          </button>
        </div>
      </div>
    </div>
    <div class="rail-bottom">
      <button class="circle" :title="toggleText" :aria-label="toggleText" aria-controls="actions" :aria-expanded="!compact" @click="compact=!compact">
        <Icon :name="compact?'right':'left'"/>
      </button>
    </div>
  </nav>
  <main ref="main" class="workspace-main" tabindex="-1">
    <p v-if="error" role="alert">{{error}}</p>
    <section v-if="page==='profile'" class="my-profile">
      <h1>Mein Profil</h1>
      <dl>
        <dt>Benutzername</dt><dd>{{user.name}}</dd>
        <dt>Rolle</dt><dd>{{user.role}}</dd>
        <dt>Anwendungen</dt><dd>{{admin?'Alle Anwendungen':user.apps.join(', ')||'Keine Anwendungen'}}</dd>
        <dt>Zeitzone</dt><dd>{{timezone}}</dd>
      </dl>
    </section>
    <Definitions v-else-if="page==='definitions'&&admin"/>
    <StatusLabels v-else-if="page==='labels'&&admin"/>
    <Profiles v-else-if="page==='profiles'&&admin"/>
    <Thresholds v-else-if="page==='thresholds'&&admin"/>
    <Findings v-else-if="page==='rules'&&admin" :admin="true"/>
    <JiraSettings v-else-if="page==='jira'&&admin"/>
    <Models v-else-if="page==='models'&&admin"/>
    <Skills v-else-if="page==='skills'&&admin"/>
    <Retention v-else-if="page==='retention'&&admin"/>
    <Records v-else-if="page==='records'&&admin" :timezone="timezone"/>
    <Parameters v-else-if="page==='settings'&&admin"/>
    <Accounts v-else-if="page==='users'&&admin" :actor="user"/>
    <ServiceHealth v-else-if="page==='service'&&admin"/>
    <Drafts v-else-if="page==='drafts'" @probe="openProbe" :user="user"/>
    <Catalog v-else-if="page==='catalog'" ref="catalog" :admin="admin"/>
    <Runs v-else ref="runs" :user="user" :timezone="timezone"/>
    <footer>Version {{version}} · {{timezone}} <span>● Betriebsbereit</span></footer>
  </main>
  <SourceDialog v-for="(panel,index) in panels" :key="index" :panel="panel" :user="user" @close="closePanel"/>
</div>
</template>
