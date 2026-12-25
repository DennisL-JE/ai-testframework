import type {InjectionKey} from 'vue'

export const categories={
  app:'Anwendungen',environment:'Umgebungen',connection:'Zielverbindungen',
  login:'Loginprofile',mapping:'Vertriebsbereiche',parameter:'Parameter'
}
export const sources={
  ...categories,reference:'Geheimnisreferenzen',users:'Benutzer',skills:'Skills und Lesequellen',
  labels:'Statusbezeichnungen',drafts:'Suite-Versionen und Entwürfe',catalog:'Testkatalog',
  profiles:'Startprofile',scopes:'Scopes und Datenübergabe',recordings:'Browseraufnahmen',
  models:'Modellzugänge'
}
export type Category=keyof typeof categories
export type SourceName=keyof typeof sources
export type SourceRequest={name:string,kind?:SourceName,values?:string[],refresh?:()=>void,source?:string}
export const sourceKey:InjectionKey<(request:SourceRequest)=>void>=Symbol('Quellen')
