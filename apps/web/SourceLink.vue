<script setup lang="ts">
import {inject} from 'vue'
import Icon from './Icon.vue'
import {sources,sourceKey,type SourceName} from './sources'
const props=defineProps<{kind?:SourceName,label?:string,source?:string}>()
const emit=defineEmits<{refresh:[]}>()
const open=inject(sourceKey,undefined)
function show(event:MouseEvent){
  const select=(event.currentTarget as HTMLElement).parentElement?.querySelector('select')
  const values=select?Array.from(select.options).filter(o=>o.value).map(o=>o.text):[]
  open?.({name:props.kind?sources[props.kind]:props.label||'Auswahl',kind:props.kind,source:props.source,values,refresh:()=>emit('refresh')})
}
</script>
<template>
<button v-if="open" type="button" class="source-link" aria-haspopup="dialog" @click="show"
        :title="'Quelle öffnen · '+(label||(kind&&sources[kind]))">
  <Icon name="source"/><span>Quelle öffnen · {{label||(kind&&sources[kind])}}</span>
</button>
</template>
