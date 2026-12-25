<script setup lang="ts">
import {ref,onMounted} from 'vue'
import {request} from './client'
type Thresholds={samples:3|5,yellow:number,red:number,minimum_ms:number}
const limits=ref<Thresholds>()
const status=ref('')
const busy=ref(false)
async function exchange(save=false){
  busy.value=true
  status.value=''
  try{
    limits.value=await request('reports/thresholds',save?'PUT':'GET',save?limits.value:undefined)
    if(save)status.value='Vergleichsgrenzen gespeichert'
  }catch(e){status.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(()=>exchange())
</script>
<template>
<section class="config-page"><h1>Stabilität und Laufzeit bewerten</h1>
  <p>Die Ampel vergleicht mit den letzten fünf erfolgreichen Messungen. Die Grenzen gelten für die prozentuale Verlängerung gegenüber dem Median.</p>
  <form v-if="limits" @submit.prevent="exchange(true)" class="row">
    <label>Stabilitätsfenster<select v-model.number="limits.samples"><option :value="3">3 Läufe</option><option :value="5">5 Läufe</option></select></label>
    <label>Gelb über (%)<input type="number" required min="0" max="9999" v-model.number="limits.yellow"></label>
    <label>Rot über (%)<input type="number" required :min="limits.yellow+1" max="10000" v-model.number="limits.red"></label>
    <label>Mindestabweichung (ms)<input type="number" required min="0" max="86400000" v-model.number="limits.minimum_ms"></label>
    <button :disabled="busy">Vergleichsgrenzen speichern</button>
  </form>
  <p role="status" v-if="status||busy">{{busy?'Bitte warten …':status}}</p>
</section>
</template>
