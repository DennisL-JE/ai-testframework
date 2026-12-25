<script setup lang="ts">
import SourceLink from './SourceLink.vue'
import {ref,computed,onMounted} from 'vue'
import {request} from './client'
type Skill={name:string,purpose:string,agent:string|null,mode:string,images:boolean,sources:string[]}
type State={revision:string,agents:string[],sources:Record<string,string>,table:{sources:string[],skills:Skill[]}}
const emit=defineEmits<{saved:[]}>()
const data=ref<State>()
const selected=ref(0)
const skill=computed(()=>data.value?.table.skills[selected.value])
const error=ref(''),notice=ref(''),busy=ref(false),question=ref('')
const outcome=ref<{revision:string,status:string,answer:string,source?:string,suggestion?:string}>()
async function run(action='read'){
 busy.value=true
 notice.value=''
 error.value=''
 outcome.value=undefined
 try{
  if(action==='preview'){
    outcome.value=await request('skills/preview','POST',{agent:skill.value?.agent,question:question.value})
  }else if(action==='save'){
    data.value=await request<State>('skills','PUT',{parent:data.value!.revision,table:data.value!.table})
    emit('saved')
    notice.value='In Git übernommen'
  }else{
    data.value=await request<State>('skills')
    selected.value=0
  }
 }catch(e){error.value=(e as Error).message}
 finally{busy.value=false}
}
function copy(){
 if(!data.value||!skill.value)return
 data.value.table.skills.push({...skill.value,name:skill.value.name.slice(0,36)+' Kopie',mode:'streng',agent:null,sources:[]})
 selected.value=data.value.table.skills.length-1
 outcome.value=undefined
}
function assign(){
 if(!data.value||!skill.value?.agent)return
 for(const item of data.value.table.skills)if(item!==skill.value&&item.agent===skill.value.agent)item.agent=null
}
function restrict(){
 if(!data.value)return
 for(const item of data.value.table.skills)item.sources=item.sources.filter(key=>data.value!.table.sources.includes(key))
}
onMounted(()=>run())
</script>
<template>
<section class="config-page"><h1>Skills und Lesequellen</h1>
 <p v-if="busy||notice" role="status">{{busy?'Skill-Stand wird verarbeitet …':notice}}</p>
 <p v-if="error" role="alert">{{error}}</p>
 <button class="secondary" :disabled="busy" @click="run()">Aus Git laden</button>
 <fieldset v-if="data&&skill" :disabled="busy">
  <legend>Git-Stand {{data.revision.slice(0,10)}}</legend>
  <h3>Quellen des lokalen Lesekontos</h3>
  <label v-for="(app,key) in data.sources" :key="key"><input type="checkbox" v-model="data.table.sources" :value="key" @change="restrict"> {{app}} · {{key}}</label>
  <h3>Skill bearbeiten</h3>
  <div class="row">
    <div class="linked-field"><label>Fähigkeit auswählen<select v-model="selected" @change="outcome=undefined"><option v-for="(item,i) in data.table.skills" :key="i" :value="i">{{item.name}}</option></select></label><SourceLink label="Fähigkeit auswählen" source="Diese Liste stammt aus dem Skill-Repository. Mit „Skill duplizieren“ legen Sie hier eine weitere Fähigkeit an."/></div>
    <button class="secondary" @click="copy">Skill duplizieren</button>
  </div>
  <form @submit.prevent="run('save')">
   <label>Skillname<input v-model="skill.name" maxlength="48" required></label>
   <label>Zweck<textarea v-model="skill.purpose" required maxlength="600"></textarea></label>
   <label>Interpretationsspielraum<select v-model="skill.mode"><option>streng</option><option>Vorschläge</option></select></label>
   <div class="linked-field"><label>Agent zuweisen<select v-model="skill.agent" @change="assign"><option :value="null">Nicht zugeordnet</option><option v-for="a in data.agents" :key="a">{{a}}</option></select></label><SourceLink label="Agent zuweisen" source="Verfügbare Agenten des KI-Gateways. Die Zuordnung ist im Skill-Editor änderbar."/></div>
   <p>Die Zuordnung ersetzt die bisherige Fähigkeit dieses Agenten. Eine Kopie benötigt eine eigene Modellzuordnung.</p>
   <label><input type="checkbox" v-model="skill.images"> Bildfähigkeit erforderlich</label>
   <p v-if="!data.table.sources.length">Noch keine Lesequelle eingebunden.</p>
   <label v-for="key in data.table.sources" :key="key"><input type="checkbox" v-model="skill.sources" :value="key"> Lesen · {{key}}</label>
   <button>In Git übernehmen</button>
  </form>
  <h3>Gespeicherte Zuordnung prüfen</h3>
  <form @submit.prevent="run('preview')">
    <label>Suchbegriff in der Quelle<input required v-model="question" maxlength="500"></label>
    <button class="secondary" :disabled="!skill.agent||skill.images">Textprüfung starten</button>
  </form>
  <p v-if="outcome">{{outcome.status}} · {{outcome.source}} {{outcome.answer}} · {{outcome.revision.slice(0,10)}}</p>
  <p v-if="outcome?.suggestion">Unbestätigter Vorschlag · {{outcome.suggestion}}</p>
 </fieldset>
</section>
</template>
<style scoped>
fieldset{min-width:0;padding:1rem 0;border:0}
label{margin:.5rem 0;display:block}
textarea,select,input:not([type=checkbox]){max-width:100%;width:100%}
h3{font-size:1rem}
</style>
