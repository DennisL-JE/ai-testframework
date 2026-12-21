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
