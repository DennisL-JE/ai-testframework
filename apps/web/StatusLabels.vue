<script setup lang="ts">
import {onMounted,ref} from 'vue'
import {request} from './client'
const labels=ref<Record<string,string>>({})
const message=ref(''),error=ref(''),busy=ref(false)
async function update(code?:string){
  busy.value=true
  message.value=error.value=''
  try{
    if(code){
      await request('releases/labels','PUT',{code,label:labels.value[code]})
      message.value='Bezeichnung gespeichert · '+code
    }else labels.value=(await request<{labels:Record<string,string>}>('releases')).labels
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
onMounted(()=>update())
</script>
<template>
<section class="config-page">
  <h1>Statusbezeichnungen</h1>
  <p v-if="error" role="alert">{{error}}</p>
  <p v-if="busy||message" role="status">{{busy?'Bitte warten …':message}}</p>
  <form v-for="(_,code) in labels" :key="code" class="row" @submit.prevent="update(String(code))">
    <label>{{code}}<input required maxlength="60" v-model="labels[code]" :disabled="busy"></label>
    <button class="secondary" :disabled="busy">Bezeichnung speichern</button>
  </form>
</section>
</template>
<style scoped>form{align-items:end;max-width:670px;margin-block:16px}label{flex:auto}</style>
