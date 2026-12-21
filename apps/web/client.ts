import type {components} from './api'
export type User = components['schemas']['User']
export async function request<T>(route:string,method='GET',data?:unknown):Promise<T>{
  const result=await fetch('/api/v1/'+route,{
    method,headers:{'Content-Type':'application/json','X-Portal':'1'},body:JSON.stringify(data)
  })
  if(result.status===401) window.dispatchEvent(new Event('signed-out'))
  if(!result.ok) throw Error((await result.json().catch(()=>null))?.detail || 'Dienst nicht erreichbar')
  return result.status===204?undefined as T:result.json()
}

export function uuid(){
  const bytes=crypto.getRandomValues(new Uint8Array(16))
  bytes[6]=(bytes[6]&15)|64
  bytes[8]=(bytes[8]&63)|128
  return Array.from(bytes,(b,i)=>([4,6,8,10].includes(i)?'-':'')+b.toString(16).padStart(2,'0')).join('')
}
