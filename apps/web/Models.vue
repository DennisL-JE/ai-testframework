<script setup lang="ts">
import {ref,onMounted,computed} from 'vue'
import {request} from './client'
type Config={name:string,provider:string,base:string,model:string,version:string,reference:string,active:boolean,input_bytes:number,output_tokens:number,parallel:number,timeout:number,retries:number,text:boolean,images:boolean,price_in:number|null,price_out:number|null,limit:number|null}
type Access={config:Config,verified:string[],revision:number}
type Usage={provider:string,model:string,skill:string,requests:number,pictures:number,latency:number,errors:number,inputs:number|null,outputs:number|null,cost:string|null}
type Info={access:Access[],skills:Record<string,boolean>,bases:Record<string,string>,assignments:{skill:string,revision:number|null,version:number}[],usage:Usage[],policy:{send_images:boolean,private_fields:string[]}}
const data=ref<Info>()
const config=ref<Config>({name:'Labor',provider:'OpenAI',base:'http://model:8000/v1',model:'text-local',version:'v1',reference:'model_key',active:true,input_bytes:65536,output_tokens:1024,parallel:2,timeout:8,retries:1,text:true,images:false,price_in:null,price_out:null,limit:null})
const busy=ref(false),error=ref(''),notice=ref(''),fields=ref(''),allowed=ref(false)
const chosen=ref<Record<string,number|null>>({})
const usable=computed(()=>data.value?.access.filter(a=>a.config.active&&a.verified.includes('text'))||[])
function display(value:number|null){return value===null||String(value)===''?null:value}
async function act(path='',method='GET',payload?:unknown,success=''){
  busy.value=true
  error.value=''
  notice.value=''
  try{
    if(path)await request('ai/'+path,method,payload)
    notice.value=success
  }catch(e){error.value=(e as Error).message}
  try{
    const result=await request<Info>('ai')
    data.value=result
    allowed.value=result.policy.send_images
    fields.value=result.policy.private_fields.join(', ')
    for(const skill of Object.keys(result.skills)){
      const current=result.assignments.find(a=>a.skill===skill)?.revision
      chosen.value[skill]=usable.value.find(x=>x.revision===current)?.revision??null
    }
  }catch(e){error.value=(e as Error).message}
  finally{busy.value=false}
}
function save(){
  const c=config.value
  act('access','POST',{...c,price_in:display(c.price_in),price_out:display(c.price_out),limit:display(c.limit)},'Neue Version gespeichert. Bitte Zugang prüfen und zuordnen.')
}
onMounted(()=>act())
</script>
<template>
<details>
 <summary>KI-Zugänge und Verbrauch</summary>
 <p>Lokaler Simulator · Alle Aufgaben sind gesperrt, bis ein geprüfter Zugang zugeordnet ist.</p>
 <p v-if="error" role="alert">{{error}}</p>
 <p v-if="notice||busy" role="status">{{busy?'KI-Einstellungen werden verarbeitet …':notice}}</p>
 <fieldset v-if="data" :disabled="busy">
  <legend>Übermittlung für alle Anwendungen</legend>
  <form @submit.prevent="act('policy','PUT',{send_images:allowed,private_fields:fields.split(',').map(x=>x.trim()).filter(Boolean)},'Datenregeln gespeichert')">
    <label><input type="checkbox" v-model="allowed"> Bildschirmbilder an KI erlauben</label>
    <label>Zusätzlich geschützte Felder, durch Komma getrennt<input v-model="fields" placeholder="Adresse, Telefon"></label>
    <button>Datenregeln speichern</button>
  </form>
  <h3>Modellzugang</h3>
  <form @submit.prevent="save">
   <label>Anzeigename<input required v-model="config.name" maxlength="48"></label>
   <label>Anbieter<select v-model="config.provider" @change="config.base=data.bases[config.provider]"><option v-for="(_,p) in data.bases" :key="p">{{p}}</option></select></label>
   <label>API-Endpunkt<input required v-model="config.base"></label>
   <label>API-Version<input required v-model="config.version"></label>
   <label>Modellkennung<input required v-model="config.model" list="modelnames"></label>
   <datalist id="modelnames"><option>text-local</option><option>vision-local</option><option>search-local</option></datalist>
   <label>Geheimnisreferenz<select v-model="config.reference"><option>model_key</option></select></label>
   <label>Eingabe in Byte<input type="number" min="128" required v-model.number="config.input_bytes"></label>
   <label>Ausgabe in Token<input type="number" min="8" required v-model.number="config.output_tokens"></label>
   <label>Timeout in Sekunden<input type="number" min="1" max="60" required v-model.number="config.timeout"></label>
   <label>Technische Wiederholungen<input type="number" min="0" max="4" required v-model.number="config.retries"></label>
   <label>Parallele Anfragen<input type="number" min="1" max="16" required v-model.number="config.parallel"></label>
   <label>Eingabe je Mio. Token (€)<input type="number" step="any" min="0" v-model.number="config.price_in"></label>
   <label>Ausgabe je Mio. Token (€)<input type="number" step="any" min="0" v-model.number="config.price_out"></label>
   <label>Limit je Auftrag (€)<input type="number" step="any" min="0" v-model.number="config.limit"></label>
   <label><input type="checkbox" v-model="config.active"> Aktiv</label>
   <label><input type="checkbox" v-model="config.text"> Textgenerierung</label>
   <label><input type="checkbox" v-model="config.images"> Modell erkennt Bilder</label>
   <button>Zugang versionieren</button>
  </form>
  <p v-if="!data.access.length">Noch kein Zugang eingerichtet.</p>
  <div class="row" v-for="a in data.access" :key="a.revision">
    <strong>{{a.config.name}} · V{{a.revision}} · {{a.config.model}}</strong>
    <span>{{!a.config.active?'Inaktiv':a.verified.includes('images')?'Text und Bilder geprüft':a.verified.length?'Text geprüft':'Ungeprüft'}}</span>
    <button class="secondary" @click="config={...a.config}">Laden</button>
    <button :disabled="!a.config.active" @click="act('test/'+a.revision,'POST',undefined,'Verbindung und Fähigkeiten geprüft')">Verbindung prüfen</button>
  </div>
  <h3>Zuordnung je Skill</h3>
  <div class="row" v-for="(vision,skill) in data.skills" :key="skill">
    <label>{{skill}}<select v-model="chosen[skill]">
     <option :value="null">Gesperrt</option>
     <option v-for="a in usable" :key="a.revision" :value="a.revision" :disabled="vision&&!a.verified.includes('images')">{{a.config.name}} · V{{a.revision}}</option>
    </select></label>
    <button class="secondary" @click="act('assignment','PUT',{skill,revision:chosen[skill]},'Zuordnung gespeichert')">Zuordnen</button>
  </div>
  <h3>Anfragenachweis</h3>
  <p v-if="!data.usage.length">Noch keine Modellanfragen.</p>
  <div class="stats" v-for="u in data.usage" :key="JSON.stringify([u.model,u.provider,u.skill])">
   <strong>{{u.skill}} · {{u.provider}} · {{u.model}}</strong>
   <span>{{u.requests}} Versuche · {{u.pictures}} mit Bild · Ø {{u.latency}} ms · {{u.errors}} % Fehler</span>
   <span>Token ein / aus · {{u.inputs??'–'}} / {{u.outputs??'–'}} · {{u.cost===null?'Kosten unbekannt':u.cost+' €'}}</span>
  </div>
  <div class="row">
    <button class="secondary" @click="act()">Zahlen aktualisieren</button>
    <button class="secondary" @click="act('simulation','PUT',{online:false},'Simulator ausgeschaltet')">Ausfall simulieren</button>
    <button class="secondary" @click="act('simulation','PUT',{online:true},'Simulator eingeschaltet')">Simulator einschalten</button>
  </div>
 </fieldset>
</details>
</template>
<style scoped>
fieldset{min-width:0;border:0;padding:0;margin:1rem 0}
legend,h3{font-size:1rem;font-weight:650;margin:1rem 0 .6rem}
form{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem;align-items:end}
form label,input:not([type=checkbox]),select{min-width:0;max-width:100%}
.row,.stats{padding:.55rem 0;border-top:1px solid #dce5e9;overflow-wrap:anywhere}
.row label{flex:1}
.stats{display:grid;gap:.25rem;font-size:.93rem}
</style>
