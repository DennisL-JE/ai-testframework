<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {computed,nextTick,ref,onMounted} from 'vue'
import Icon from './Icon.vue'
import {request,type User} from './client'
const props=defineProps<{actor:User}>()
const users=ref<User[]>([])
const applications=ref<string[]>([])
const selected=ref<User>()
const password=ref('')
const creating=ref(false)
const busy=ref(false)
const message=ref('')
const error=ref('')
const loading=ref(true)
const query=ref('')
const editor=ref<HTMLFormElement>()
const visible=computed(()=>users.value.filter(user=>
  [user.name,user.role,...user.apps].some(field=>field.toLocaleLowerCase('de').includes(query.value.trim().toLocaleLowerCase('de')))
))
const access=ref<HTMLElement>()
const credential=ref<{email:string,password:string}>()
async function issue(name:string){
  message.value=error.value=''
  credential.value=undefined
  busy.value=true
  try{
    credential.value=await request('reports/'+name+'/password','POST')
    await nextTick()
    access.value?.focus()
  }
  catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
async function load(){
  const data=await request<{rows:{kind:string,key:string}[]}>('parameters')
  applications.value=data.rows.filter(r=>r.kind==='app').map(r=>r.key)
  users.value=await request<User[]>('users')
}
async function reload(){
  loading.value=true
  error.value=''
  users.value=[]
  try{await load()}
  catch(e){error.value=(e as Error).message}
  finally{loading.value=false}
}
function edit(user?:User){
  message.value=error.value=''
  credential.value=undefined
  password.value=''
  creating.value=!user
  selected.value=user?{...user,apps:[...user.apps]}:{name:'',apps:[],active:true,role:'Fachanwender'}
  nextTick(()=>editor.value?.querySelector<HTMLElement>('input:not(:disabled),select')?.focus())
}
async function save(){
  message.value=error.value=''
  busy.value=true
  try {
    await request('users','PUT',{...selected.value,password:creating.value?password.value:undefined})
    selected.value=undefined
    query.value=''
    message.value='Konto gespeichert'
    await reload()
  } catch(e){error.value=(e as Error).message}
  finally{password.value='';busy.value=false}
}
onMounted(reload)
</script>
<template>
<section class="accounts">
  <div class="row">
    <div><h1>Benutzerverwaltung</h1><p>Lokale Konten, Rollen und Anwendungsrechte</p></div>
    <button v-if="!selected" class="add" :disabled="loading||busy||!!error&&!users.length" @click="edit()"><Icon name="plus"/>Konto anlegen</button>
  </div>
  <p v-if="loading||message" role="status">{{loading?'Konten werden geladen …':message}}</p>
  <div v-if="error" role="alert" class="row">
    {{error}}
    <button v-if="!selected" class="secondary" @click="reload">Erneut laden</button>
  </div>
  <aside ref="access" v-if="credential" tabindex="-1">
    <h2>Persönlicher Metabase-Erstzugang</h2>
    <p>Nur einmal sichtbar. Vertraulich übergeben und beim ersten Anmelden ändern lassen.</p>
    <p>{{credential.email}}</p><code>{{credential.password}}</code>
    <button @click="credential=undefined">Ausblenden</button>
  </aside>
  <form v-if="selected" ref="editor" @submit.prevent="save">
    <h2>{{creating?'Neues Konto':'Konto bearbeiten'}}</h2>
    <label>Benutzername<input v-model="selected.name" required pattern="[a-z][a-z0-9_\-]{1,39}" :disabled="!creating"></label>
    <label v-if="creating">Passwort (mindestens 12 Zeichen)<input v-model="password" type="password" autocomplete="new-password" required minlength="12"></label>
    <div class="linked-field"><label>Rolle<select v-model="selected.role"><option>Fachanwender</option><option>Admin</option></select></label><SourceLink label="Rolle" source="Die Plattform unterscheidet Fachanwender und Admins. Anwendungsrechte werden je Konto zugewiesen."/></div>
    <fieldset v-if="selected.role!=='Admin'"><legend>Anwendungen <SourceLink kind="app" @refresh="reload"/></legend>
      <label v-for="app in applications" :key="app"><input v-model="selected.apps" type="checkbox" :value="app">{{app}}</label>
    </fieldset>
    <p v-else>Admins haben Zugriff auf alle Anwendungen.</p>
    <label><input v-model="selected.active" type="checkbox"> Aktiv</label>
    <div class="row"><button :disabled="busy">{{busy?'Speichert …':'Speichern'}}</button>
    <button type="button" class="secondary" :disabled="busy" @click="selected=undefined;password=error=''">Abbrechen</button></div>
  </form>
  <template v-if="!loading&&!selected&&(!error||users.length)">
    <div class="row tools">
      <label><Icon name="search"/><input v-model="query" type="search" aria-label="Konten filtern" placeholder="Name, Rolle oder Anwendung"></label>
      <span>{{visible.length}} von {{users.length}} Konten</span>
    </div>
    <div v-if="visible.length" class="list">
      <div class="columns labels"><span>Benutzername</span><span>Rolle</span><span>Anwendungen</span><span>Status</span><span>Aktionen</span></div>
      <div v-for="user in visible" :key="user.name" class="columns account">
        <div class="name"><span aria-hidden="true">{{user.name.slice(0,1).toUpperCase()}}</span><b>{{user.name}}</b></div>
        <span>{{user.role}}</span>
        <span>{{user.role==='Admin'?'Alle Anwendungen':user.apps.join(', ')||'Keine Anwendungen'}}</span>
        <span class="badge" :class="{blocked:!user.active}">{{user.active?'Aktiv':'Gesperrt'}}</span>
        <div class="actions">
          <button class="secondary" :title="user.name===props.actor.name?'Das eigene Konto kann hier nicht geändert werden.':undefined"
                  :disabled="busy||user.name===props.actor.name" @click="edit(user)">Bearbeiten</button>
          <button v-if="user.active" class="password" :disabled="busy" @click="issue(user.name)">Metabase-Passwort neu setzen</button>
        </div>
      </div>
    </div>
    <p v-else class="no-runs">{{users.length?'Keine passenden Konten.':'Keine Konten vorhanden.'}}</p>
  </template>
</section>
</template>
<style scoped>
.accounts { container-type:inline-size }
.accounts h1 { margin:0 0 3px }
.accounts h1+p,.tools { color:var(--muted); margin:0; font-size:15px }
.add,.name,.tools label { display:flex; align-items:center; gap:9px }
.tools { margin:26px 0 16px }
.tools label { width:min(345px,100%); position:relative }
.tools .icon { position:absolute; left:13px }
.tools input { margin:0; padding:9px 12px 9px 42px; font-size:15px }
form,aside { border:1px solid var(--line); padding:20px; margin:20px 0; border-radius:12px; background:#f6f9fb }
form h2,aside h2 { font-size:20px }
fieldset { border-radius:8px }
.list { border:1px solid var(--line); border-radius:12px; font-size:15px }
.columns { display:grid; grid-template-columns:1fr 1fr 1.25fr .8fr 224px; gap:14px; align-items:center; padding:14px 18px }
.columns>* { min-width:0 }
.labels { color:#48627a; background:#f4f8fb; font-size:14px; font-weight:600; border-radius:12px 12px 0 0 }
.labels span:last-child { text-align:right }
.account { border-top:1px solid #e3eaf0 }
.name span { display:grid; flex:none; place-items:center; width:32px; height:32px; border-radius:50%; color:#215881; font-size:14px; background:#e4f0fa }
.badge { justify-self:start; display:flex; gap:6px; align-items:center; border-radius:16px; background:#e1f6ef; color:#006251; padding:4px 10px; font-size:13px; font-weight:600 }
.badge::before { content:''; width:7px; height:7px; border-radius:50%; background:currentColor }
.blocked { background:#f6eae4; color:#8b3f1a }
.actions { display:grid; justify-items:end; gap:5px }
.actions button { font-size:14px; padding:6px 14px }
.actions button:disabled { cursor:not-allowed }
.actions .password { color:#326079; padding:3px 0; background:none; font-size:13px; font-weight:500 }
.password:hover { text-decoration:underline }
@container (max-width:800px) {
  .labels { display:none }
  .account { display:grid; grid-template-columns:minmax(0,1fr) auto; gap:8px; font-size:14px; padding:15px }
  .labels+.account { border:0 }
  .badge { grid-area:1 / 2; justify-self:end }
  .actions { grid-column:1/-1; display:flex; align-items:center; gap:8px; flex-wrap:wrap; justify-content:space-between }
  .account>span:nth-child(3) { grid-column:1/-1; color:var(--muted) }
}
</style>
