<script setup lang="ts">
import {onMounted,ref} from 'vue'
import {request,type User} from './client'
import Parameters from "./Parameters.vue"
import Drafts from "./Drafts.vue"
import ServiceHealth from './ServiceHealth.vue'
import Catalog from "./Catalog.vue"
import Records from './Records.vue'
import Runs from './Runs.vue'
import Accounts from './Accounts.vue'
defineProps<{timezone:string}>()
const user=ref<User>()
const name=ref('')
const password=ref('')
const error=ref('')
const records=ref(false)
const admin=ref(false)
const settings=ref(false)
const drafts=ref(false)
const catalog=ref(false)
const busy=ref(true)
window.addEventListener('signed-out',()=>{user.value=undefined;records.value=false;admin.value=false;catalog.value=false;drafts.value=false;settings.value=false})
onMounted(async()=>{
  try {user.value=await request<User>('session')}
  catch {user.value=undefined}
  finally {busy.value=false}
})
function openProbe(id:string){location.hash=id;drafts.value=false}
async function login(){
  error.value=''
  busy.value=true
  try {user.value=await request<User>('session','POST',{name:name.value,password:password.value})}
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false;password.value=''}
}
async function logout(){
  try{await request('session','DELETE');user.value=undefined;records.value=false;admin.value=false;catalog.value=false;drafts.value=false;settings.value=false}
  catch(e){error.value=(e as Error).message}
}
</script>
<template>
<section v-if="!user" class="login">
  <div class="intro">
    <small>ROBOT FRAMEWORK</small>
    <h1>Testumgebung</h1>
    <p>Lokale Simulation für die Auftragsprüfung</p>
    <div class="flow" aria-hidden="true"><i>01</i><hr><i>02</i><hr><i>✓</i></div>
  </div>
  <form @submit.prevent="login">
    <h2>Anmelden</h2>
    <label>Benutzername<input v-model="name" required autocomplete="username"></label>
    <label>Passwort<input v-model="password" required type="password" autocomplete="current-password"></label>
    <strong v-if="error" role="alert">{{error}}</strong>
    <button :disabled="busy">{{busy?'Bitte warten …':'Anmelden'}}</button>
  </form>
</section>
<template v-else>
  <nav class="row primary" aria-label="Hauptmenü">
    <b class="identity"><span aria-hidden="true">{{user.name.slice(0,1).toUpperCase()}}</span>{{user.name}} · {{user.role}}</b>
    <button class="secondary" @click="records=false;settings=false;catalog=!catalog;admin=false;drafts=false">{{catalog?'Testläufe':'Testkatalog'}}</button>
    <button class="secondary" @click="records=false;settings=false;drafts=!drafts;admin=false;catalog=false">{{drafts?'Zur Laufansicht':'Entwürfe'}}</button>
    <button class="secondary" v-if="user.role==='Admin'" @click="records=false;settings=false;admin=!admin;catalog=false;drafts=false">{{admin?'Zur Übersicht':'Benutzer verwalten'}}</button>
    <button class="secondary" v-if="user.role==='Admin'" @click="records=false;settings=!settings;admin=catalog=drafts=false">{{settings?'Zu Testläufen':'Parameter verwalten'}}</button>
    <button class="secondary" v-if="user.role==='Admin'" @click="records=!records;settings=admin=catalog=drafts=false">{{records?'Zur Laufübersicht':'Erzeugte Daten'}}</button>
    <button class="secondary exit" @click="logout">Abmelden</button>
  </nav>
  <ServiceHealth v-if="user.role==='Admin'"/>
  <Records v-if="records" :timezone="timezone"/>
  <Parameters v-else-if="settings"/>
  <Accounts v-else-if="admin" :actor="user"/>
  <Drafts v-else-if="drafts" @probe="openProbe" :user="user"/>
  <Catalog v-else-if="catalog" :admin="user.role==='Admin'"/>
  <Runs v-else :user="user" :timezone="timezone"/>
</template>
</template>
