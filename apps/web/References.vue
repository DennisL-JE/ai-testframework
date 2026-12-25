<script setup lang="ts">
import {ref,onMounted} from 'vue'
import {request} from './client'
type State={revision:string,references:Record<string,string>}
const props=defineProps<{source?:string}>()
const state=ref<State>()
const name=ref(''),source=ref(props.source||'model_key')
const error=ref(''),notice=ref(''),busy=ref(false)
async function update(add=false){
  busy.value=true
  error.value=notice.value=''
  try{
    state.value=add
      ?await request<State>('parameters/references','POST',{key:name.value,source:source.value,parent:state.value?.revision})
      :await request<State>('parameters')
    if(add){notice.value='Referenz gespeichert · '+name.value;name.value=''}
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(()=>update())
</script>
<template>
<section class="config-page">
  <div class="row"><h1>Geheimnisreferenzen</h1><button class="secondary" :disabled="busy" @click="update()">Neu laden</button></div>
  <p>Ein neuer Name verweist dauerhaft auf einen freigegebenen lokalen Zugang. Nur den Namen eintragen. Schlüssel und Passwörter bleiben im Geheimnisspeicher.</p>
  <form v-if="state" @submit.prevent="update(true)">
    <fieldset :disabled="busy"><legend>Quelle im lokalen Geheimnisspeicher</legend>
      <label v-for="(label,id) in {model_key:'Modellsimulator', 'sim-A':'Anmeldung QS-A','sim-B':'Anmeldung QS-B'}" :key="id">
        <input type="radio" v-model="source" :value="id">{{label}} · {{id}}
      </label>
    </fieldset>
    <div class="row">
      <label>Neuer Referenzname<input required v-model.trim="name" maxlength="40" pattern="[A-Za-z][A-Za-z0-9_\-]{0,39}" placeholder="z. B. Labor_KI" autocomplete="off"></label>
      <button :disabled="busy">Referenz anlegen</button>
    </div>
  </form>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="busy||notice" role="status">{{busy?'Bitte warten …':notice}}</p>
  <div v-if="state">
    <h2>Verfügbare Namen</h2>
    <div class="row entry" v-for="(target,key) in state.references" :key="key"><b>{{key}}</b><span>{{target===key?'Vorgegeben':'Verweis auf '+target}}</span></div>
  </div>
</section>
</template>
<style scoped>
form{max-width:none;display:grid;gap:14px;margin-block:20px}
form .row{justify-content:flex-start;align-items:end}
.entry{padding:12px 0;border-top:1px solid var(--line)}
fieldset{display:flex;gap:10px;flex-wrap:wrap}
fieldset input[type=radio]{width:16px;margin:0;flex:none;accent-color:#00695b}
fieldset label{display:inline-flex;align-items:center;gap:6px;padding:5px}
</style>
