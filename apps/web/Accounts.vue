<script setup lang="ts">
import {ref,onMounted} from 'vue'
import {request,type User} from './client'
const props=defineProps<{actor:User}>()
const users=ref<User[]>([])
const applications=ref<string[]>([])
const selected=ref<User>()
const password=ref('')
const creating=ref(false)
const busy=ref(false)
const message=ref('')
const credential=ref<{email:string,password:string}>()
async function issue(name:string){
  credential.value=undefined
  busy.value=true
  try{credential.value=await request('reports/'+name+'/password','POST')}
  catch(e){message.value=(e as Error).message}
  finally{busy.value=false}
}
async function load(){
  const data=await request<{rows:{kind:string,key:string}[]}>('parameters')
  applications.value=data.rows.filter(r=>r.kind==='app').map(r=>r.key)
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
  <aside v-if="credential">
    <h2>Persönlicher Metabase-Erstzugang</h2>
    <p>Nur einmal sichtbar. Vertraulich übergeben und beim ersten Anmelden ändern lassen.</p>
    <p>{{credential.email}}</p><code>{{credential.password}}</code>
    <button @click="credential=undefined">Ausblenden</button>
  </aside>
  <form v-if="selected" @submit.prevent="save">
    <label>Benutzername<input v-model="selected.name" required pattern="[a-z][a-z0-9_\-]{1,39}" :disabled="!creating"></label>
    <label v-if="creating">Passwort (mindestens 12 Zeichen)<input v-model="password" type="password" autocomplete="new-password" required minlength="12"></label>
    <label>Rolle<select v-model="selected.role"><option>Fachanwender</option><option>Admin</option></select></label>
    <fieldset><legend>Anwendungen</legend>
      <label v-for="app in applications" :key="app"><input v-model="selected.apps" type="checkbox" :value="app">{{app}}</label>
    </fieldset>
    <label><input v-model="selected.active" type="checkbox"> Aktiv</label>
    <div class="row"><button :disabled="busy">{{busy?'Speichert …':'Speichern'}}</button>
    <button type="button" class="secondary" @click="selected=undefined;password=''">Abbrechen</button></div>
  </form>
  <div v-for="user in users" :key="user.name" class="row account">
    <b>{{user.name}}</b><span>{{user.role}}</span><span>{{user.role==='Admin'?'Alle Anwendungen':user.apps.join(', ')||'Keine Anwendungen'}}</span>
    <span>{{user.active?'Aktiv':'Gesperrt'}}</span>
    <button v-if="user.active" class="secondary" :disabled="busy" @click="issue(user.name)">Metabase-Passwort neu setzen</button>
    <button class="secondary" :disabled="user.name===props.actor.name" @click="edit(user)">Bearbeiten</button>
  </div>
</section>
</template>
