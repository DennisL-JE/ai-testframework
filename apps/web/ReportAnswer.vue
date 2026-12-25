<script setup lang="ts">
import {computed} from 'vue'
import type {Answer} from './report'
const props=defineProps<{answer:Answer}>()
const maximum=computed(()=>Math.max(1,...(props.answer.rows??[]).map(item=>item.count)))
</script>
<template>
    <p role="status">{{answer.message}}</p>
    <template v-if="answer.filters&&answer.source&&answer.timestamp">
      <h3>{{answer.metric}}</h3>
      <p>{{answer.filters.start.slice(0,10)}} bis vor {{answer.filters.end.slice(0,10)}} (UTC) · Umgebung {{answer.filters.environment||'alle'}} · Suite {{answer.filters.suite||'alle'}}</p>
      <table v-if="answer.rows?.length">
        <thead><tr><th>Suite</th><th>Anzahl</th><th>Vergleich</th></tr></thead>
        <tbody><tr v-for="item in answer.rows" :key="item.suite"><th scope="row">{{item.suite}}</th><td>{{item.count}}</td><td><meter min="0" :max="maximum" :value="item.count" :aria-label="item.suite"/></td></tr></tbody>
      </table>
      <p><a :href="answer.source.url" target="_blank" rel="noopener">Quelle · {{answer.source.name}}</a> · Abgerufen am {{new Date(answer.timestamp).toLocaleString('de-DE')}}</p>
    </template>
</template>
<style scoped>
meter{width:min(15rem,22vw)}table{width:100%;text-align:left}
</style>
