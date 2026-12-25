import {readFileSync} from 'node:fs'
import {stripTypeScriptTypes} from 'node:module'
import assert from 'node:assert/strict'
import {calculate,capture} from './tools.mjs'
const code=stripTypeScriptTypes(readFileSync(new URL('./data.ts',import.meta.url),'utf8').replace(/^import .*$/m,'const window={},invoke=globalThis.bridge'))
let events=[],sent=[]
globalThis.bridge=async(_,p)=>{if(p.body){sent.push(p.body);return ''}return events.join('\n')}
const {sync,visible,edit,connect,disconnect,receive,conflicts}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'))
const key=crypto.getRandomValues(new Uint8Array(32))
const invite='SAYDO1:mine:sd'+'b'.repeat(30)+':'+Buffer.from(key).toString('base64url')+':QQ:-:QQ'
let s=connect({tasks:{},pending:{}},invite)
const n={id:'1',title:'Paper',body:'परीक्षा',topic:'a',people:['A'],url:''}
const full={'n:1':n,'g:a':{id:'a',name:'Work'},'n:2':{id:'2',url:'https://example.org'},'t:3':{id:'3',title:'Review'},'rl:2026-01-01':['work']}
async function phone(type,ops){
 const iv=crypto.getRandomValues(new Uint8Array(12))
 const cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv},await crypto.subtle.importKey('raw',key,'AES-GCM',false,['encrypt']),Buffer.from(JSON.stringify({type,ops,v:1,from:'android'})))
 events.push(JSON.stringify({id:String(events.length),time:Math.floor(Date.now()/1000),topic:s.topic,event:'message',message:Buffer.concat([iv,Buffer.from(cipher)]).toString('base64')}))
}
await phone('full',full)
await sync(s)
assert.deepEqual(visible(s),full)
const off=disconnect(s)
assert(!off.key)
edit(off,{...n,body:'Offline'},'n')
s=connect(off,invite)
await phone('full',full)
await sync(s)
assert(s.pending['n:1'].sent)
assert.equal(visible(s)['n:1'].body,'Offline')
await phone('ops',{'n:1':{...n,body:'Phone'}})
await sync(s)
assert.deepEqual(conflicts(s),['n:1'])
await phone('ops',{'n:1':{...n,body:'Offline'},'n:2':null})
await sync(s)
assert.deepEqual(s.pending,{})
assert(!visible(s)['n:2'])
const shared={tasks:{},project:'a',pending:{}}
receive(shared,{type:'full',ops:{...full,'t:m':{id:'m',project:'a'}}})
assert.deepEqual(Object.keys(shared.tasks),['t:m'])
assert.throws(()=>edit(shared,n,'n'))
assert.throws(()=>receive(s,{type:'full',ops:{'n:wrong':n}}))
assert.equal(s.tasks['n:1'].body,'Offline')
assert.equal(calculate('2 × (4 + 5) − 20%'),'17.8')
assert.throws(()=>calculate('1 / 0'))
assert.throws(()=>calculate('alert(0)'))
assert.equal(new Date(capture('Call tomorrow at 5:30 pm').dueAt).getHours(),17)
assert.equal(capture('Call today 27:00'),null)
console.log('Sync, offline edits, conflicts, scope, calculator and capture passed')
const {previewBackup}=await import('./tools.mjs')
assert.deepEqual(previewBackup(JSON.stringify({app:'saydo',tasks:[],notes:{notes:[n]},settings:{test:true},keys:[{}]})),{'n:1':n})
assert.throws(()=>previewBackup('{}'))
