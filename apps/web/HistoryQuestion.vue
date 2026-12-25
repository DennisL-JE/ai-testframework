<script setup lang="ts">
import {computed,ref} from 'vue'
import {useReport} from './report'
import ReportAnswer from './ReportAnswer.vue'
const {state,ask,clear}=useReport()
const prompt=ref('')
const last=computed(()=>state.entries[state.entries.length-1])
async function submit(){
  await ask(prompt.value)
  if(!state.error)prompt.value=''
}
</script>
<template>
<details>
  <summary>Bericht fragen</summary>
  <p>Zum Beispiel „Fehler je Suite in den letzten 7 Tagen“ und anschließend „Nur QS-A“. Ohne Zeitangabe gelten sieben Kalendertage einschließlich heute.</p>
  <form class="row" @submit.prevent="submit">
    <label>{{state.dialog?'Folgefrage':'Frage an Metabase'}}<input v-model.trim="prompt" required minlength="2" maxlength="500" :disabled="state.busy"></label>
    <button :disabled="state.busy||prompt.length<2">Auswerten</button>
    <button type="button" class="secondary" :disabled="state.busy" @click="clear();prompt=''">Neue Frage</button>
  </form>
  <p v-if="state.busy" role="status">Bericht wird abgerufen …</p>
  <p v-if="state.error" role="alert">{{state.error}} Die manuellen Berichte können Sie oben öffnen.</p>
  <ReportAnswer v-if="last&&!state.busy&&!state.error" :answer="last.answer"/>
</details>
</template>
<style scoped>
input{width:min(32rem,75vw)}
</style>
