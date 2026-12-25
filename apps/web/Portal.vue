<script setup lang="ts">
import {onMounted,ref} from 'vue'
import {request,type User} from './client'
import Workspace from './Workspace.vue'
defineProps<{timezone:string,title:string,version:string}>()
const user=ref<User>()
const name=ref('')
const password=ref('')
const error=ref('')
const busy=ref(true)
function reset(){
  user.value=undefined
  error.value=name.value=password.value=''
  if(location.hash)history.replaceState(null,'',location.pathname+location.search)
}
window.addEventListener('signed-out',()=>{if(user.value)reset()})
onMounted(async()=>{
  try {user.value=await request<User>('session')}
  catch {user.value=undefined}
  finally {busy.value=false}
})
async function login(){
  error.value=''
  busy.value=true
  try {user.value=await request<User>('session','POST',{name:name.value,password:password.value})}
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false;password.value=''}
}
async function logout(){
  try{await request('session','DELETE');reset()}
  catch(e){error.value=(e as Error).message}
}
</script>
<template>
<Workspace v-if="user" :user="user" :timezone="timezone" :title="title" :version="version" :error="error" @logout="logout"/>
<template v-else>
<header><div class="wrap"><b><span class="mark">✓</span> {{title}}</b><span>Lokale Demo</span></div></header>
<main class="wrap">
<section class="login">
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
<footer>Version {{version}} · {{timezone}} <span>● Betriebsbereit</span></footer>
</main>
</template>
</template>
