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
export function edit(s,t,kind='t'){
 const k=kind+':'+t.id
 if(!['n','t','fs','g'].includes(kind)||s.project&&(kind!=='t'||t.project!==s.project))throw Error('Scope')

 if(!s.topic)s.tasks[k]=t
 else {
  const old=s.pending[k]
  s.pending[k]={base:old?old.base:s.tasks[k]??null,value:t,previous:old?.sent?old.value:old?.previous}
 }
}
const canon=v=>JSON.stringify(v??null,(_,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.entries(x).sort(([a],[b])=>a.localeCompare(b))):x)

// Android expands new tasks with default fields and omits empty attribution.
function matches(actual,expected){
 if(!actual||!expected)return actual==expected
 return Object.keys(expected).every(k=>canon(actual[k]??(k==='doneBy'?'':null))===canon(expected[k]))
}
export function receive(s,msg){
 if(!msg.ops||typeof msg.ops!=='object'||Array.isArray(msg.ops))throw SyntaxError()
 const full=msg.type==='full'
 const records=full?{}:{...s.tasks}
 for(const [k,v] of Object.entries(msg.ops) as any){
  const [kind,id]=k.split(':')
  if(!id||!['t','n','g','p','r','h','hl','rl','e','x','fs','ft'].includes(kind))continue
  if(s.project&&!(kind==='p'&&id===s.project||kind==='t'&&(!v||v.project===s.project)))continue
  if(v===null){delete records[k];continue}
  if(typeof v!=='object'||(kind==='rl'?!Array.isArray(v):kind==='hl'?Array.isArray(v):k!==kind+':'+v.id))throw SyntaxError()
  records[k]=v
 }
 if(full&&!Object.keys(records).length)throw SyntaxError()
 s.tasks=records
 if(full){s.ready=true;s.libraryVersion=1;delete s.requestTime}
 s.lastReceived=Date.now()
 for(const [k,p] of Object.entries(s.pending) as any){
  if(!full&&!(k in msg.ops))continue
  if(matches(records[k],p.value))delete s.pending[k]
  else if(p.previous&&matches(records[k],p.previous)){p.base=records[k];delete p.previous}
  else if(full&&p.sent&&Date.now()-p.sent>60000) p.review=true
 }
}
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
 if((!s.libraryVersion&&s.ready)||(s.since&&start-s.since>39600)){s.want=true;s.ready=false;s.since=0}
 if(s.ready&&Object.values(s.pending).some((p:any)=>p.sent&&!p.review)&&start-(s.requested||0)>=60)s.want=true
 if(s.want||(!s.ready&&start-(s.requested||0)>=60)){await send({type:'want'});s.want=false;s.requested=start;s.requestTime??=start}
 const events=await http(api+'/json?poll=1&since='+(s.since?s.since-2:'2m'))
 for(const line of events.trim().split('\n').filter(Boolean)){
  const e=JSON.parse(line)
  if(e.topic!==s.topic||e.event!=='message'||s.seen.includes(e.id))continue
  const url=e.attachment?.url
  if(url&&!/^https:\/\/ntfy\.sh\/file\/[\w.-]+$/.test(url))continue
  const bytes=raw(url?await http(url):e.message)
  const msg=JSON.parse(dec.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(0,12)},key,bytes.slice(12))))
  if(msg.from!==s.device&&msg.v===1&&['full','ops'].includes(msg.type)){
   // Never use a cached snapshot from before this pairing as a fresh copy.
   if(msg.type!=='full'||e.time>=s.requestTime-2||!s.requestTime)receive(s,msg)
  }
  s.seen=[...s.seen.slice(-1999),e.id]
 }
 s.since=start
 if(!s.ready)return 'Waiting for phone'
 for(const k of Object.keys(s.pending)){
  const p=s.pending[k]
  if(p.sent||p.review||canon(s.tasks[k])!==canon(p.base))continue
  await send({type:'ops',ops:{[k]:p.value}})
  if(s.pending[k]===p)p.sent=Date.now()
  else if(s.pending[k])s.pending[k].previous=p.value
 }
 s.lastSync=Date.now()
 if(conflicts(s).length)return 'Review changes'
 if(Object.keys(s.pending).length)return 'Waiting for phone confirmation'
 return 'Up to date'
}


export function conflicts(s){
 return Object.keys(s.pending).filter(k=>s.pending[k].review||canon(s.tasks[k])!==canon(s.pending[k].base)&&canon(s.tasks[k])!==canon(s.pending[k].value))
}
export function disconnect(s){
 // Keep the common baseline and unsent edits, never the relay key.
 return {tasks:visible(s),pending:{},project:s.project,offline:{device:s.device,topic:s.topic,base:s.tasks,pending:s.pending}}
}
export function connect(s,code){
 const next=pair(code)
 const prior=s.topic?disconnect(s):s
 const previous=prior.offline
 const local=Object.entries(visible(prior))
 if(previous?.topic===next.topic){
  if(next.project!==prior.project)throw Error('List mismatch')
  next.device=previous.device||next.device
  next.tasks=previous.base
  next.pending=previous.pending
  for(const [k,t] of local)if(canon(t)!==canon(next.pending[k]?.value??next.tasks[k]))edit(next,t,k.split(":")[0])
 }else{
  if(next.project&&local.length)throw Error('Use a personal invite')
  if(previous&&local.length)throw Error("Different library")
  for(const [k,t] of local)edit(next,t,k.split(":")[0])
 }
 return next
}
