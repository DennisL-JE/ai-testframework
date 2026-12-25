<script setup lang="ts">
import {onMounted,ref} from 'vue'
import {categories,type Category,type SourceRequest} from './sources'
import {request,uuid,type User} from './client'
import Icon from './Icon.vue'
import Parameters from './Parameters.vue'
import Accounts from './Accounts.vue'
import References from './References.vue'
import StatusLabels from './StatusLabels.vue'
import Skills from './Skills.vue'
import Profiles from './Profiles.vue'
import Drafts from './Drafts.vue'
import Catalog from './Catalog.vue'
import Models from './Models.vue'
import Scopes from './Scopes.vue'
import Recorder from './Recorder.vue'
const props=defineProps<{panel:SourceRequest,user:User}>()
defineEmits<{close:[]}>()
const dialog=ref<HTMLDialogElement>()
const error=ref('')
const suites=ref<string[]>()
onMounted(async()=>{
  dialog.value?.showModal()
  if(props.panel.kind==='scopes'){
    try{
      const result=await request<{versions:{suite:string,enabled:boolean,permitted:boolean}[]}>('releases')
      suites.value=result.versions.filter(v=>v.enabled&&v.permitted).map(v=>v.suite)
    }catch(e){error.value=(e as Error).message}
  }
})
</script>
<template>
<dialog ref="dialog" class="source-dialog" :aria-label="panel.name" @close="$emit('close')">
  <div class="row source-heading"><strong>Definitionen · {{panel.name}}</strong>
    <button type="button" class="secondary" @click="dialog?.close()">Zurück zum Formular <Icon name="close"/></button>
  </div>
  <p v-if="error" role="alert">{{error}}</p>
  <Parameters v-if="panel.kind&&panel.kind in categories" :initial="panel.kind as Category"/>
  <References v-else-if="panel.kind==='reference'" :source="panel.source"/>
  <Accounts v-else-if="panel.kind==='users'" :actor="user"/>
  <Skills v-else-if="panel.kind==='skills'"/>
  <Models v-else-if="panel.kind==='models'"/>
  <Profiles v-else-if="panel.kind==='profiles'"/>
  <StatusLabels v-else-if="panel.kind==='labels'"/>
  <Drafts v-else-if="panel.kind==='drafts'" :user="user" source-only/>
  <Catalog v-else-if="panel.kind==='catalog'" admin/>
  <Scopes v-else-if="panel.kind==='scopes'&&suites" open admin :suites="suites" revision="" :uuid="uuid"/>
  <Recorder v-else-if="panel.kind==='recordings'" open/>
  <section v-else-if="!panel.kind">
    <h1>{{panel.name}}</h1>
    <p>{{panel.source||'Diese Auswahl wird vom lokalen Simulator vorgegeben.'}}</p>
    <ul><li v-for="entry in panel.values" :key="entry">{{entry}}</li></ul>
  </section>
</dialog>
</template>
