<script setup lang="ts">
import {onMounted,onUnmounted,ref} from 'vue'
import {request} from './client'
type Step={kind:string,value:string}
type State={id:string,tab:string,frame:string|null,steps:Step[],targets:({kind:string,x:number,y:number,width:number,height:number})[]}
type Saved={id:string,source:string,created:string,steps:Step[]}
const state=ref<State>(),saved=ref<Saved[]>([]),draft=ref<Step[]>([])
const busy=ref(false),error=ref(''),msg=ref(''),image=ref(''),field=ref(''),value=ref(''),source=ref('')
const labels:Record<string,string>={ref:'Referenz',region:'Region',row:'Artikel 4711 auswählen',qty:'Menge im Rahmen',open:'Dokumente in neuem Tab öffnen',login:'Erneut anmelden',unknown:'Zeichnung · Aktion klären',upload:'Beleg.txt hochladen',download:'Beleg herunterladen',back:'Zum Auftrag zurück'}
function clearImage(){if(image.value)URL.revokeObjectURL(image.value);image.value=''}
function refresh(data:State){
 clearImage()
 state.value=data
 draft.value=data.steps.map(x=>({...x}))
 if(data.frame){
   const bytes=Uint8Array.from(atob(data.frame),c=>c.charCodeAt(0))
   image.value=URL.createObjectURL(new Blob([bytes],{type:'image/jpeg'}))
   data.frame=null
 }
}
async function run(action='',step?:Step){
 if(busy.value)return
 busy.value=true
 error.value=''
 msg.value=''
 field.value=''
 value.value=''
 try{
   if(action==='open'){
     source.value=''
     refresh(await request<State>('recordings','POST'))
   }else if(action&&state.value){
     const path='recordings/'+state.value.id
     if(action==='save'||action==='close'){
       if(action==='save'){
         source.value=(await request<Saved>(path,'PUT',{steps:draft.value})).source
         msg.value='Aufnahme als RF-Entwurf gespeichert'
       }else await request(path,'POST',{action})
       clearImage()
       state.value=undefined
       draft.value=[]
     }else{
       if(step?.kind==='login')clearImage()
       refresh(await request<State>(path,'POST',{action,step}))
     }
   }
   if(!state.value)saved.value=await request<Saved[]>('recordings')
 }catch(e){error.value=(e as Error).message}
 finally{busy.value=false}
}
function act(kind:string){
 if(busy.value)return
 if(['ref','region','qty'].includes(kind)){
   field.value=kind
   value.value=kind==='region'?'DE':''
 }else run('step',{kind,value:''})
}
function download(){
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([source.value],{type:'text/plain'}))
 link.download='Aufnahme.robot'
 link.click()
 URL.revokeObjectURL(link.href)
}
onMounted(()=>run())
onUnmounted(()=>{clearImage();if(state.value)request('recordings/'+state.value.id,'POST',{action:'close'}).catch(()=>{})})
</script>
<template>
<details>
 <summary>Browserablauf aufzeichnen</summary>
 <p>Eigene Sitzung · SAP-Simulation · maximal 15 Minuten. Nur synthetische Geschäftsdaten verwenden. Keine Kennwörter eingeben.</p>
 <p role="alert" v-if="error">{{error}}</p>
 <p role="status" v-if="busy||msg">{{busy?'Browser wird aktualisiert …':msg}}</p>
 <fieldset :disabled="busy">
  <button v-if="!state" @click="run('open')">Aufnahme beginnen</button>
  <template v-else>
   <div v-if="state.tab==='login'">
    <h3>Aufzeichnung pausiert</h3>
    <p>Die lokale Testanmeldung überträgt keine Anmeldebilder. Zum Fortsetzen den zweiten Faktor simulieren.</p>
    <button @click="run('confirm')">Testanmeldung bestätigen</button>
   </div>
   <div v-else>
    <h3>{{state.tab==='order'?'Auftrag · Tab 1':'Dokumente · Tab 2'}}</h3>
    <svg v-if="image" viewBox="0 0 820 486" aria-label="Aufnahmebrowser">
      <image :href="image" width="820" height="486"/>
      <rect v-for="box in state.targets" :key="box.kind" :x="box.x" :y="box.y" :width="box.width" :height="box.height" @click="act(box.kind)"><title>{{labels[box.kind]}}</title></rect>
    </svg>
    <div class="row">
      <button v-for="box in state.targets" :key="box.kind" class="secondary" @click="act(box.kind)">{{labels[box.kind]}}</button>
      <button v-if="state.tab==='files'" @click="act('back')">{{labels.back}}</button>
    </div>
    <form v-if="field" class="row" @submit.prevent="run('step',{kind:field,value})">
      <label>{{labels[field]}}<select v-if="field==='region'" v-model="value"><option>DE</option><option>AT</option></select><input v-else required maxlength="60" v-model="value"></label>
      <button>Wert übernehmen</button>
    </form>
    <p v-if="!draft.length">Noch keine Aktion aufgenommen.</p>
    <template v-else>
     <h3>{{draft.length}} {{draft.length===1?'Aktion':'Aktionen'}}</h3>
     <p>Zum Abschluss Werte ändern oder Aktionen entfernen. Eine weitere Aufnahme lädt die ursprüngliche Reihenfolge neu.</p>
     <ol><li v-for="(s,i) in draft" :key="i">
       {{labels[s.kind]}}
       <input v-if="['region','ref','qty'].includes(s.kind)" :aria-label="'Wert '+(i+1)" v-model="s.value">
       <button class="secondary" @click="draft.splice(i,1)">Entfernen</button>
     </li></ol>
     <p v-if="draft.some(s=>s.kind==='unknown')" role="alert">Nicht reproduzierbare Aktion. Vor der Ausführung klären.</p>
     <button @click="run('save')">RF-Entwurf speichern</button>
    </template>
   </div>
   <button class="secondary" @click="run('close')">Aufnahme verwerfen</button>
  </template>
  <template v-if="!state">
    <p v-if="!saved.length">Keine gespeicherten Aufnahmen.</p>
    <div class="row"><button v-for="s in saved" :key="s.id" class="secondary" @click="source=s.source">{{s.id.slice(0,8)}} · {{s.steps.length}} Aktionen</button></div>
    <template v-if="source">
      <pre>{{source}}</pre>
      <button @click="download">Aufnahme.robot herunterladen</button>
      <a v-if="source.includes('Beleg.txt')" href="/Beleg.txt" download>Beleg.txt herunterladen</a>
    </template>
  </template>
 </fieldset>
</details>
</template>
<style scoped>
fieldset{border:0;padding:0;min-width:0}
svg{width:100%;max-width:820px;border:1px solid #bdced9;border-radius:8px;display:block}
rect{cursor:pointer;fill:transparent}
rect:hover{stroke:#0d5f9e;stroke-width:3}
button{margin:.35rem 0}
li input{max-width:12rem}
pre{overflow:auto;max-height:24rem;white-space:pre}
</style>
