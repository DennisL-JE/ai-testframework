import {inject, reactive, type InjectionKey} from 'vue'
import {request} from './client'

export type Answer={message:string,dialog?:string,timestamp?:string,source?:{url:string,name:string},filters?:{start:string,end:string,suite?:string,environment?:string},metric?:string,rows?:{suite:string,count:number}[]}

export function conversation(){
  const state=reactive({
    entries:[] as {text:string,answer:Answer}[],
    dialog:undefined as string|undefined,
    busy:false,
    error:''
  })
  async function ask(text:string){
    if(state.busy)return
    state.busy=true
    state.error=''
    try{
      const answer=await request<Answer>('insights/report','POST',{text,dialog:state.dialog})
      if(answer.dialog)state.dialog=answer.dialog
      state.entries.push({text,answer})
    }catch(e){state.error=(e as Error).message}
    finally{state.busy=false}
  }
  function clear(){
    state.dialog=undefined
    state.entries=[]
    state.error=''
  }
  return {state,ask,clear}
}

export const reportKey:InjectionKey<ReturnType<typeof conversation>>=Symbol('Berichtsfragen')
export function useReport(){
  const report=inject(reportKey)
  if(!report)throw Error('Berichtsdialog fehlt')
  return report
}
