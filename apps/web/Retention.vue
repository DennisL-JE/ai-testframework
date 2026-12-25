<script setup lang="ts">
import {ref,onMounted} from 'vue'
import {request} from './client'
type Rule={kind:string,label:string,amount:number,unit:string}
const rules=ref<Rule[]>([])
const last=ref<{finished:string,removed:number}>()
const busy=ref(false)
const error=ref('')
const status=ref('')
async function submit(rule?:Rule){
  busy.value=true
  error.value=''
  status.value=''
  try{
    if(rule){
      rules.value=await request<Rule[]>('retention/'+rule.kind,'PUT',{amount:rule.amount})
      status.value='Frist gespeichert · '+rule.label
    }else {
      const data=await request<{rules:Rule[],last?:typeof last.value}>('retention')
      rules.value=data.rules
      last.value=data.last
    }
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(()=>submit())
</script>
<template>
<section class="config-page"><h1>Aufbewahrungsfristen</h1>
  <p>Abgelaufene Daten werden täglich gelöscht. Für gemeinsame Rohbelege gilt die kürzeste Frist. Ungeklärte Buchungen bleiben gesperrt.</p>
  <p v-if="last">Letzte Bereinigung · {{last.finished}} · {{last.removed}} Belegsätze</p>
  <p v-else>Noch kein Löschlauf protokolliert.</p>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="status||busy" role="status">{{busy?'Bitte warten …':status}}</p>
  <form v-for="rule in rules" :key="rule.kind" class="row" @submit.prevent="submit(rule)">
    <label>{{rule.label}} ({{rule.unit}})<input type="number" required :max="rule.unit==='Tage'?36500:100" min="1" v-model.number="rule.amount"></label>
    <button :disabled="busy" class="secondary">Frist speichern</button>
  </form>
</section>
</template>
<style scoped>
form{padding:.5rem 0;border-bottom:1px solid #c5d4dc}
label{flex:1;min-width:15rem}
</style>
