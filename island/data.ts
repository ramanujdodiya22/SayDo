import {invoke} from '@tauri-apps/api/core'
export const native=!!(window as any).__TAURI_INTERNALS__
export const sys=(op:string,value?:string)=>native?invoke<string>('system',{op,value}):Promise.resolve('')
export const http=(url:string,body?:string)=>invoke<string>('http',{url,body})
export const read=async(key:string)=>JSON.parse(native?await invoke<string>('storage',{key}):localStorage.getItem(key)||'{}')
let writes=Promise.resolve()
export function save(key:string,obj:any){
 const data=JSON.stringify(obj)
 writes=writes.catch(()=>{}).then(async()=>{if(native)await invoke('storage',{key,data});else localStorage.setItem(key,data)})
 writes.catch(()=>alert('Save failed. Keep SayDo open and check available disk space.'))
 return writes
}
const enc=new TextEncoder(),dec=new TextDecoder()
const raw=(v:string)=>Uint8Array.from(atob(v.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))
const b64=(a:Uint8Array)=>{let s='';for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));return btoa(s)}
export function pair(code:string){
 const m=code.match(/SAYDO1:(mine|project):(sd[a-z0-9]{30}):([A-Za-z0-9_-]{43}):[A-Za-z0-9_-]*:([A-Za-z0-9_-]+):/)
 if(!m||raw(m[3]).length!==32||((m[1]==='mine')!==(m[4]==='-')))throw Error('Invalid invite')
 return {topic:m[2],key:m[3],device:crypto.randomUUID(),project:m[4]==='-'?'':m[4],pending:{},tasks:{},seen:[],since:0,ready:false,want:true}
}
export const visible=s=>({...s.tasks,...Object.fromEntries(Object.entries(s.pending).map(([k,v]:any)=>[k,v.value]))})
export function edit(s,t){
 const k='t:'+t.id
 if(!s.topic)s.tasks[k]=t
 else s.pending[k]={base:k in s.pending?s.pending[k].base:s.tasks[k]??null,value:t}
}
const canon=v=>JSON.stringify(v??null,(_,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.entries(x).sort(([a],[b])=>a.localeCompare(b))):x)
export async function sync(s){
 const api='https://ntfy.sh/'+s.topic
 const key=await crypto.subtle.importKey('raw',raw(s.key),'AES-GCM',false,['encrypt','decrypt'])
 async function send(msg){
  const iv=crypto.getRandomValues(new Uint8Array(12))
  const body=enc.encode(JSON.stringify({...msg,v:1,at:Date.now(),name:'Desktop',from:s.device}))
  const encrypted=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,body)
  await http(api,b64(new Uint8Array([...iv,...new Uint8Array(encrypted)])))
 }
 const start=Math.floor(Date.now()/1000)
 if(s.since&&start-s.since>39600){s.want=true;s.ready=false;s.since=0}
 if(s.want||(!s.ready&&start-(s.requested||0)>=60)){await send({type:'want'});s.want=false;s.requested=start}
 const events=await http(api+'/json?poll=1&since='+(s.since?s.since-2:'2m'))
 for(const line of events.trim().split('\n').filter(Boolean)){
  const e=JSON.parse(line)
  if(e.topic!==s.topic||e.event!=='message'||s.seen.includes(e.id))continue
  const url=e.attachment?.url
  if(url&&!/^https:\/\/ntfy\.sh\/file\/[\w.-]+$/.test(url))continue
  const bytes=raw(url?await http(url):e.message)
  const msg=JSON.parse(dec.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(0,12)},key,bytes.slice(12))))
  s.seen=[...s.seen.slice(-1999),e.id]
  if(msg.from===s.device||!['full','ops'].includes(msg.type))continue
  s.lastReceived=Date.now()
  if(msg.type==='full'){s.tasks={};s.ready=true}
  for(const [k,t] of Object.entries(msg.ops) as any){
   if(!k.startsWith('t:'))continue
   if(t===null)delete s.tasks[k]
   else if(k==='t:'+t.id&&(!s.project||s.project===t.project))s.tasks[k]=t
  }
 }
 s.since=start
 if(!s.ready)return 'Waiting for phone'
 for(const k of Object.keys(s.pending)){
  const p=s.pending[k]
  if(canon(s.tasks[k])!==canon(p.value)){
   if(canon(s.tasks[k])!==canon(p.base))continue
   await send({type:'ops',ops:{[k]:p.value}})
   s.tasks[k]=p.value
  }
  if(s.pending[k]===p)delete s.pending[k]
  else if(s.pending[k])s.pending[k].base=p.value
 }
 if(Object.keys(s.pending).length)return 'Changes pending'
 s.lastSync=Date.now()
 return 'Up to date'
}


export function conflicts(s){
 return Object.keys(s.pending).filter(k=>canon(s.tasks[k])!==canon(s.pending[k].base)&&canon(s.tasks[k])!==canon(s.pending[k].value))
}
export function disconnect(s){
 // Keep the common baseline and unsent edits, never the relay key.
 return {tasks:visible(s),pending:{},project:s.project,offline:{topic:s.topic,base:s.tasks,pending:s.pending}}
}
export function connect(s,code){
 const next=pair(code)
 const prior=s.topic?disconnect(s):s
 const previous=prior.offline
 const local=Object.entries(visible(prior))
 if(previous?.topic===next.topic){
  if(next.project!==prior.project)throw Error('List mismatch')
  next.tasks=previous.base
  next.pending=previous.pending
  for(const [k,t] of local)if(canon(t)!==canon(next.pending[k]?.value??next.tasks[k]))edit(next,t)
 }else{
  if(next.project&&local.length)throw Error('Use a personal invite')
  for(const [,t] of local)edit(next,t)
 }
 return next
}
