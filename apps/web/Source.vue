<script setup lang="ts">
import {onBeforeUnmount,onMounted,ref} from 'vue'
import {basicSetup,EditorView} from 'codemirror'
const props=defineProps<{source:string}>()
const emit=defineEmits<{change:[value:string]}>()
const parent=ref<HTMLElement>()
let editor:EditorView|undefined
onMounted(()=>{
  const nonce=document.querySelector<HTMLMetaElement>('meta[name="style-nonce"]')!.content
  editor=new EditorView({parent:parent.value,doc:props.source,extensions:[
    basicSetup,EditorView.cspNonce.of(nonce),
    EditorView.contentAttributes.of({'aria-label':'RF-Datei'}),
    EditorView.updateListener.of(event=>{if(event.docChanged) emit('change',event.state.doc.toString())})
  ]})
})
onBeforeUnmount(()=>editor?.destroy())
</script>
<template><div class="editor" ref="parent"></div></template>
<style scoped>
.editor{border:1px solid #adbfca;margin:12px 0;background:white;overflow:auto}
.editor :deep(.cm-editor){font-size:14px;max-height:55vh}
</style>
