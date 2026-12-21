<script setup lang="ts">
import {ref,onMounted} from 'vue'
import {request,type User} from './client'
const props=defineProps<{actor:User}>()
const users=ref<User[]>([])
const selected=ref<User>()
const password=ref('')
const creating=ref(false)
const busy=ref(false)
const message=ref('')
async function load(){
  users.value=await request<User[]>('users')
}
function edit(user?:User){
  message.value=''
  password.value=''
  creating.value=!user
  selected.value=user?{...user,apps:[...user.apps]}:{name:'',apps:[],active:true,role:'Fachanwender'}
}
async function save(){
  busy.value=true
  try {
    await request('users','PUT',{...selected.value,password:creating.value?password.value:undefined})
    selected.value=undefined
    await load()
    message.value='Konto gespeichert'
  } catch(e){message.value=(e as Error).message}
  finally{password.value='';busy.value=false}
}
onMounted(()=>load().catch(e=>message.value=e.message))
</script>
<template>
<section>
  <div class="row"><h1>Benutzerverwaltung</h1><button @click="edit()">Konto anlegen</button></div>
  <p role="status">{{message}}</p>
  <form v-if="selected" @submit.prevent="save">
    <label>Benutzername<input v-model="selected.name" required pattern="[a-z][a-z0-9_\-]{1,39}" :disabled="!creating"></label>
    <label v-if="creating">Passwort (mindestens 12 Zeichen)<input v-model="password" type="password" autocomplete="new-password" required minlength="12"></label>
    <label>Rolle<select v-model="selected.role"><option>Fachanwender</option><option>Admin</option></select></label>
    <fieldset><legend>Anwendungen</legend>
      <label v-for="app in ['SAP','Salesforce']" :key="app"><input v-model="selected.apps" type="checkbox" :value="app">{{app}}</label>
    </fieldset>
    <label><input v-model="selected.active" type="checkbox"> Aktiv</label>
    <div class="row"><button :disabled="busy">{{busy?'Speichert …':'Speichern'}}</button>
    <button type="button" class="secondary" @click="selected=undefined;password=''">Abbrechen</button></div>
  </form>
  <div v-for="user in users" :key="user.name" class="row account">
    <b>{{user.name}}</b><span>{{user.role}}</span><span>{{user.role==='Admin'?'Alle Anwendungen':user.apps.join(', ')||'Keine Anwendungen'}}</span>
    <span>{{user.active?'Aktiv':'Gesperrt'}}</span>
    <button class="secondary" :disabled="user.name===props.actor.name" @click="edit(user)">Bearbeiten</button>
  </div>
</section>
</template>
