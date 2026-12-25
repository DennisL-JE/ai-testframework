<script setup lang="ts">
import {ref,inject} from 'vue'
import Icon from './Icon.vue'
import {sourceKey,sources,type SourceName} from './sources'
const open=inject(sourceKey)!
const query=ref('')
const lists:{title:string,items:SourceName[]}[]=[
  {title:'Zugänge und Berechtigungen',items:['reference','users','login','models','skills']},
  {title:'Systeme und Testdaten',items:['app','environment','connection','mapping','parameter']},
  {title:'Testabläufe',items:['labels','profiles','scopes','catalog','drafts','recordings']}
]
function matches(name:SourceName){return sources[name].toLowerCase().includes(query.value.trim().toLowerCase())}
</script>
<template>
<section class="config-page">
  <div class="row"><h1>Definitionen</h1><input class="filter" type="search" v-model="query" placeholder="Quelle suchen" aria-label="Quelle suchen"></div>
  <p>Hier pflegen Sie die Einträge für die Auswahllisten. Das Symbol <Icon name="source"/> am Feld öffnet dieselbe Quelle direkt im Formular.</p>
  <p v-if="!lists.some(group=>group.items.some(matches))" role="status">Keine passende Quelle gefunden.</p>
  <div class="definition-list" v-for="group in lists" :key="group.title" v-show="group.items.some(matches)">
    <h2>{{group.title}}</h2>
    <button v-for="key in group.items.filter(matches)" :key="key" class="secondary" @click="open({kind:key,name:sources[key]})">
      <Icon :name="['reference','users','skills','models','catalog','profiles','labels','drafts'].includes(key)?key:'settings'"/>
      {{sources[key]}}<Icon name="right"/>
    </button>
  </div>
</section>
</template>
<style scoped>
.definition-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(260px,100%),1fr));gap:10px;margin:22px 0}
h2{grid-column:1/-1;font-size:17px;margin:6px 0}
button{display:flex;align-items:center;text-align:left;gap:12px;padding:16px 14px}
button svg:last-child{margin-left:auto}
</style>
