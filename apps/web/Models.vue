<script setup lang="ts">
import {ref,onMounted,computed} from 'vue'
import SourceLink from './SourceLink.vue'
import {request} from './client'
type Config={name:string,provider:string,base:string,model:string,version:string,reference:string,active:boolean,input_bytes:number,output_tokens:number,parallel:number,timeout:number,retries:number,text:boolean,images:boolean,price_in:number|null,price_out:number|null,limit:number|null}
type Access={config:Config,verified:string[],revision:number}
type Usage={provider:string,model:string,skill:string,requests:number,pictures:number,latency:number,errors:number,inputs:number|null,outputs:number|null,cost:string|null}
type Info={references:string[],access:Access[],skills:Record<string,boolean>,bases:Record<string,string>,assignments:{skill:string,revision:number|null,version:number}[],usage:Usage[],policy:{send_images:boolean,private_fields:string[]}}
const data=ref<Info>()
const editor=ref<HTMLElement>()
const config=ref<Config>({name:'Labor',provider:'OpenAI',base:'http://model:8000/v1',model:'text-local',version:'v1',reference:'model_key',active:true,input_bytes:65536,output_tokens:1024,parallel:2,timeout:8,retries:1,text:true,images:false,price_in:null,price_out:null,limit:null})
const busy=ref(false),error=ref(''),notice=ref(''),fields=ref(''),allowed=ref(false)
const references=ref<string[]>([])
const assigned=(skill:string)=>data.value?.assignments.find(a=>a.skill===skill)?.revision
function toggle(skill:string,revision:number,event:Event){
  const input=event.target as HTMLInputElement
  const next=input.checked?revision:null
  input.checked=!input.checked
  act('assignment','PUT',{skill,revision:next},next?'Zuordnung gespeichert · '+skill:'Zuordnung entfernt · '+skill)
}
function providerChanged(){
  if(data.value&&Object.values(data.value.bases).includes(config.value.base))config.value.base=data.value.bases[config.value.provider]
}
async function refreshSources(){
  try{
    const result=await request<Info>('ai')
    references.value=result.references
    if(data.value)data.value.skills=result.skills
  }catch(e){error.value=(e as Error).message}
}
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
    if(!data.value&&result.access.length){
      const newest=result.access.reduce((a,b)=>a.revision>b.revision?a:b)
      config.value={...newest.config}
    }
    references.value=result.references
    data.value=result
    if(!path||path==='policy'){
      allowed.value=result.policy.send_images
      fields.value=result.policy.private_fields.join(', ')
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
<section class="config-page">
 <h1>KI-Zugänge und Verbrauch</h1>
 <p>Eigene Endpunkte können gespeichert werden. Die lokale Demo prüft und verwendet ausschließlich den freigegebenen Simulator.</p>
 <p v-if="error" role="alert">{{error}} <button v-if="!data" class="secondary" @click="act()">Erneut laden</button></p>
 <p v-if="notice||busy" role="status">{{busy?'KI-Einstellungen werden verarbeitet …':notice}}</p>
 <fieldset v-if="data" :disabled="busy">
  <h2 ref="editor">Modellzugang</h2>
  <p class="hint">Jedes Speichern erzeugt eine neue Version. Bestehende Skills mit diesem Zugang müssen anschließend neu zugeordnet werden.</p>
  <form @submit.prevent="save">
   <label>Anzeigename<input required v-model="config.name" maxlength="48"></label>
   <div class="linked-field"><label>Anbieter<select v-model="config.provider" @change="providerChanged"><option v-for="(_,p) in data.bases" :key="p">{{p}}</option></select></label><SourceLink label="Anbieter" source="Installierte Anbieteradapter. Weitere Anbieter benötigen einen geprüften Adapter."/></div>
   <label class="endpoint">API-Endpunkt<input type="text" required maxlength="512" v-model.trim="config.base" autocomplete="off" spellcheck="false"></label>
   <label>API-Version<input required v-model="config.version"></label>
   <label>Modellkennung<input type="text" required maxlength="200" v-model.trim="config.model" spellcheck="false" autocomplete="off"></label>
   <div class="linked-field">
    <label>Geheimnisreferenz<select required aria-label="Geheimnisreferenz" v-model="config.reference"><option v-for="key in references" :key="key">{{key}}</option></select></label>
    <SourceLink kind="reference" label="Geheimnisreferenz" source="model_key" @refresh="refreshSources"/>
   </div>
   <div class="hint wide" v-if="config.base!==data.bases[config.provider]">Nur Speicherung · Erlaubtes Simulationsziel für {{config.provider}} ist {{data.bases[config.provider]}}.</div>
   <details class="wide"><summary>Kapazität und Kosten</summary><div class="capacity">
   <label>Eingabe in Byte<input type="number" min="128" required v-model.number="config.input_bytes"></label>
   <label>Ausgabe in Token<input type="number" min="8" required v-model.number="config.output_tokens"></label>
   <label>Timeout in Sekunden<input type="number" min="1" max="60" required v-model.number="config.timeout"></label>
   <label>Technische Wiederholungen<input type="number" min="0" max="4" required v-model.number="config.retries"></label>
   <label>Parallele Anfragen<input type="number" min="1" max="16" required v-model.number="config.parallel"></label>
   <label>Eingabe je Mio. Token (€)<input type="number" step="any" min="0" v-model.number="config.price_in"></label>
   <label>Ausgabe je Mio. Token (€)<input type="number" step="any" min="0" v-model.number="config.price_out"></label>
   <label>Limit je Auftrag (€)<input type="number" step="any" min="0" v-model.number="config.limit"></label>
   </div></details>
   <label><input type="checkbox" v-model="config.active"> Aktiv</label>
   <label><input type="checkbox" v-model="config.text"> Textgenerierung</label>
   <label><input type="checkbox" v-model="config.images"> Modell erkennt Bilder</label>
   <button>Zugang versionieren</button>
  </form>
  <h2>Gespeicherte Zugänge</h2>
  <p v-if="!data.access.length">Noch kein Zugang eingerichtet.</p>
  <div class="row" v-for="a in data.access" :key="a.revision">
    <div class="address"><strong>{{a.config.name}} · V{{a.revision}} · {{a.config.model}}</strong><small>{{a.config.base}} · {{a.config.reference}}</small></div>
    <span>{{!a.config.active?'Inaktiv':a.config.base!==data.bases[a.config.provider]?'Nur gespeichert':a.verified.includes('images')?'Text und Bilder geprüft':a.verified.length?'Text geprüft':'Ungeprüft'}}</span>
    <button class="secondary" @click="config={...a.config};editor?.scrollIntoView()">Laden</button>
    <button :disabled="!a.config.active||a.config.base!==data.bases[a.config.provider]" @click="act('test/'+a.revision,'POST',undefined,'Verbindung und Fähigkeiten geprüft')">Verbindung prüfen</button>
  </div>
  <div class="skill-heading"><h2>Zuordnung je Skill</h2><SourceLink kind="skills" @refresh="refreshSources"/></div>
  <p class="hint">Pro Skill ist ein Zugang möglich. Ein Häkchen speichert die Zuordnung sofort. Entfernen sperrt den Skill.</p>
  <p v-if="!usable.length">Noch kein geprüfter Zugang. Bitte zuerst die Verbindung prüfen.</p>
  <div class="matrix">
    <table>
      <thead><tr><th scope="col">Skill</th><th scope="col" v-if="!usable.length">Modellzugang</th><th v-for="a in usable" :key="a.revision" scope="col">{{a.config.name}} · V{{a.revision}}<small>{{a.config.model}}</small></th><th scope="col">Status</th></tr></thead>
      <tbody>
        <tr v-for="(vision,skill) in data.skills" :key="skill">
          <th scope="row">{{skill}}<small v-if="vision">Bild erforderlich</small></th>
          <td v-if="!usable.length"><input type="checkbox" disabled :aria-label="skill+' · kein geprüfter Zugang'" title="Zuerst einen Zugang prüfen"></td>
          <td v-for="a in usable" :key="a.revision">
            <label :title="vision&&!a.verified.includes('images')?'Bildfähigkeit fehlt':a.config.model">
              <input type="checkbox" :aria-label="skill+' · '+a.config.name" :checked="assigned(skill)===a.revision"
                     :disabled="vision&&!a.verified.includes('images')" @change="toggle(skill,a.revision,$event)">
            </label>
          </td>
          <td>{{usable.some(a=>a.revision===assigned(skill)&&(!vision||a.verified.includes('images')))?'Zugeordnet':'Gesperrt'}}</td>
        </tr>
      </tbody>
    </table>
  </div>
  <h3>Übermittlung für alle Anwendungen</h3>
  <form @submit.prevent="act('policy','PUT',{send_images:allowed,private_fields:fields.split(',').map(x=>x.trim()).filter(Boolean)},'Datenregeln gespeichert')">
    <label><input type="checkbox" v-model="allowed"> Bildschirmbilder an KI erlauben</label>
    <label>Zusätzlich geschützte Felder, durch Komma getrennt<input v-model="fields" placeholder="Adresse, Telefon"></label>
    <button>Datenregeln speichern</button>
  </form>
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
</section>
</template>
<style scoped>
fieldset{min-width:0;border:0;padding:0;margin:1rem 0}
h3{font-size:1rem;font-weight:650;margin:1rem 0 .6rem}
form,.capacity{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem;align-items:end}
form label,input:not([type=checkbox]),select{min-width:0;max-width:100%}
.row,.stats{padding:.55rem 0;border-top:1px solid #dce5e9;overflow-wrap:anywhere}
.row label{flex:1}
.stats{display:grid;gap:.25rem;font-size:.93rem}
.endpoint{grid-column:span 2}
.wide{grid-column:1/-1}
.capacity{padding:12px 0}
summary{cursor:pointer;font-weight:600}
.hint,small{font-size:14px;color:var(--muted);display:block}
.address{flex:1 1 290px}
.skill-heading{display:flex;align-items:center;gap:10px;margin-top:20px}
.skill-heading h2{margin:0}
.matrix{overflow:auto;border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;width:100%;font-size:14px}
td,th{padding:6px 12px;text-align:center;border-bottom:1px solid var(--line);min-width:115px}
th:first-child{text-align:left;background:white;position:sticky;left:0}
thead th,thead th:first-child{background:#edf5f8}
tbody tr:hover,tbody tr:hover th{background:#edfaf7}
td label{display:block;width:100%;margin:0;cursor:pointer}
td input{width:17px;height:17px;accent-color:#00695b;cursor:pointer;vertical-align:middle}
td input:disabled{cursor:not-allowed}
form label{margin:0}
@media(max-width:980px){.endpoint{grid-column:1/-1}}
</style>
