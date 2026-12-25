<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {ref,onMounted} from 'vue'
import {request} from './client'
type Profile={version:number,window_seconds:number,duration_seconds:number,login_seconds:number}
const profile=ref<Profile>()
const busy=ref(false)
const kind=ref('web')
const error=ref('')
const notice=ref('')
async function update(save=false){
  busy.value=true
  error.value=notice.value=''
  if(!save)profile.value=undefined
  try{
    profile.value=await request<Profile>('profiles/'+kind.value,save?'PUT':'GET',save?profile.value:undefined)
    if(save)notice.value='Profil für neue Starts gespeichert'
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(()=>update())
</script>
<template>
<section class="config-page"><h1>Zeitgrenzen verwalten</h1>
  <div class="linked-field"><label>Startprofil<select v-model="kind" @change="update()" :disabled="busy">
    <option value="web">Manuell</option><option value="probe">Probe</option>
  </select></label><SourceLink label="Startprofil" source="Manuelle Starts und Proben verwenden getrennte, hier bearbeitbare Fristen."/></div>
  <button class="secondary" :disabled="busy" @click="update()">Profil neu laden</button>
  <p v-if="busy">Profil wird geladen …</p>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="notice">{{notice}}</p>
  <form v-if="profile" @submit.prevent="update(true)">
    <p>Alle Angaben in Sekunden. Für die Anmeldung gilt die kürzere Frist aus Startprofil und Loginprofil.</p>
    <div class="row">
      <label>Startfenster<input type="number" min="1" max="604800" required v-model.number="profile.window_seconds"></label>
      <label>Laufdauergrenze<input type="number" min="1" max="604800" required v-model.number="profile.duration_seconds"></label>
      <label>Anmeldefrist<input type="number" min="1" max="86400" required v-model.number="profile.login_seconds"></label>
      <button :disabled="busy">Zeitgrenzen speichern</button>
    </div>
  </form>
</section>
</template>
