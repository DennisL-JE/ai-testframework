<script setup lang="ts">
import {computed,onMounted,ref} from 'vue'
import {request} from './client'
import type {components} from './api'
type Item=components['schemas']['Record']
const props=defineProps<{timezone:string}>()
const stamp=(date:string)=>new Intl.DateTimeFormat('de-DE',{timeZone:props.timezone,dateStyle:'medium',timeStyle:'long'}).format(new Date(date))
const records=ref<Item[]>([])
const pending=ref<number>()
const working=ref(false)
const error=ref('')
const open=ref(true)
const filter=ref('')
const visible=computed(()=>records.value.filter(r=>(!open.value||!r.cleared_by)&&[r.execution_id,r.run_id,r.identifier,r.target,r.application].some(s=>s.toLowerCase().includes(filter.value.trim().toLowerCase()))))
async function perform(key?:number){
  error.value=''
  working.value=true
  try{
    if(key){
      const item=await request<Item>('records/'+key+'/cleared','PUT')
      records.value=records.value.map(r=>r.id===key?item:r)
    }else records.value=await request<Item[]>('records')
    pending.value=undefined
  }catch(e){error.value=(e as Error).message}
  finally{working.value=false}
}
onMounted(()=>perform())
</script>
<template>
<section class="records">
  <div class="row"><h1>Erzeugte Datensätze</h1>
    <button class="secondary" :disabled="working" @click="perform()">Aktualisieren</button>
  </div>
  <p>Die Bestätigung dokumentiert eine bereits durchgeführte Bereinigung. Sie löscht nichts im Zielsystem und lässt das Testergebnis unverändert.</p>
  <div class="row">
    <label>System, Kennung, Lauf oder Ausführung<input v-model="filter" type="search"></label>
    <label><input type="checkbox" v-model="open"> Nur offene Einträge</label>
  </div>
  <strong v-if="error" role="alert">{{error}}</strong>
  <p v-if="working" role="status">Daten werden abgeglichen …</p>
  <p v-else-if="!error&&!visible.length">Keine passenden Datensätze.</p>
  <article v-for="r in visible" :key="r.id" :data-record="r.identifier">
    <div class="row"><b>{{r.application}} · {{r.target}}</b><code>{{r.identifier}}</code><small>{{stamp(r.created)}}</small></div>
    <p>Lauf {{r.run_id}}<br>Ausführung {{r.execution_id}}</p>
    <p v-if="r.cleared_by&&r.cleared_at">Bereinigt · {{r.cleared_by}} · {{stamp(r.cleared_at)}}</p>
    <div v-else-if="pending===r.id" class="row">
      <button :disabled="working" @click="perform(r.id)">Bereinigung bestätigen</button>
      <button :disabled="working" class="secondary" @click="pending=undefined">Zurück</button>
    </div>
    <button v-else :disabled="working" class="secondary" @click="pending=r.id">Als bereinigt markieren</button>
  </article>
</section>
</template>
<style scoped>
.records article{border-top:1px solid #bccbd4;padding:1.2rem 0;overflow-wrap:anywhere}
.records input[type=checkbox]{width:1.2rem;height:1.2rem;vertical-align:middle}
.records code{color:#154d54;background:#e0f2ee;padding:.3rem}
</style>
