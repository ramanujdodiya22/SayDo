import React,{useState,useMemo} from 'react'
import {calculate,previewBackup} from './tools.mjs'
import {native,sys} from './data'
const copy=text=>native?sys('copy',text):navigator.clipboard.writeText(text)
const labels={n:'Notes',b:'Bookmarks',g:'Folders',t:'Tasks',p:'Projects',r:'Routines',h:'Habits',e:'Expenses',x:'Recurring expenses',fs:'Focus history',ft:'Focus topics',hl:'Habit log',rl:'Routine log'}
const stamp=n=>n?new Date(n).toLocaleString():''
const title=v=>v.title||v.name||v.what||v.intention||v.url||v.body?.slice(0,50)||'Untitled'
export function Library({records:live,store,linked,pair}){
 const [backup,preview]=useState(null)
 const records=backup||live
 async function readBackup(e){
  const file=e.target.files?.[0]
  if(!file)return
  try{
   if(file.size>32*1024*1024)throw Error()
   preview(previewBackup(await file.text()));search('');filter('*');select('');warn('')
  }catch{warn('Choose a SayDo JSON backup under 32 MB.')}
  e.target.value=''
 }
 const [kind,choose]=useState('n'),[q,search]=useState(''),[folder,filter]=useState('*')
 const [key,select]=useState(''),[draft,set]=useState<any>(null),[error,warn]=useState('')
 const [base,remember]=useState(null)
 const groups=useMemo(()=>{
  const out:any=Object.fromEntries(Object.keys(labels).map(k=>[k,[]]))
  for(const [k,v] of Object.entries(records) as any){
   const type=k.startsWith('n:')&&v.url?'b':k.split(':')[0]
   out[type]?.push([k,v])
  }
  for(const rows of Object.values(out) as any)rows.sort(([a,x],[b,y])=>Number(!!y.pinned)-Number(!!x.pinned)||(y.updated||y.at||y.start||0)-(x.updated||x.at||x.start||0)||b.localeCompare(a))
  return out
 },[records])
 const names=(prefix,ids)=>ids.map(id=>records[prefix+':'+id]?.name||'Unknown').join(', ')
 function detail(k,v){
  switch(k.split(':')[0]){
   case 't':return [v.done?'Completed':'To do',stamp(v.dueAt),v.notes,v.subtasks?.map(t=>(t.done?'✓ ':'○ ')+t.text).join('\n')].filter(Boolean).join('\n')
   case 'n':return [v.url,v.body,v.people?.join(', '),v.archived?'Archived':'',stamp(v.updated)].filter(Boolean).join('\n\n')
   case 'r':return v.steps?.map(s=>s.name+' · '+s.min+' min').join('\n')
   case 'h':return 'Daily goal · '+v.target
   case 'e':case 'x':return [v.amount?.toLocaleString('en-IN'),v.cat,v.paidBy,stamp(v.at),v.day?'Day '+v.day:'',v.with?.join(', ')].filter(Boolean).join(' · ')
   case 'fs':return [stamp(v.start),Math.round(v.seconds/60)+' min',v.note,records['ft:'+v.topic]?.name].filter(Boolean).join('\n')
   case 'hl':return Object.entries(v).map(([id,count])=>names('h',[id])+' · '+count).join('\n')
   case 'rl':return names('r',v)
   case 'g':return [...groups.n,...groups.b].filter(([,n])=>n.topic===v.id).map(([,n])=>title(n)).join('\n')
   case 'p':return Object.entries(records).filter(([k,t]:any)=>k.startsWith('t:')&&t.project===v.id).map(([,t]:any)=>(t.done?'✓ ':'○ ')+t.title).join('\n')
   case 'ft':return groups.fs.filter(([,s])=>s.topic===v.id).map(([,s])=>stamp(s.start)+' · '+Math.round(s.seconds/60)+' min').join('\n')
  }
 }
 const note=['n','b'].includes(kind)
 const rows=groups[kind].filter(([k,v])=>(!note||folder==='*'||(v.topic||'')===folder)&&[title(v),v.body,v.url,v.cat,k.slice(k.indexOf(':')+1)].join(' ').toLowerCase().includes(q.toLowerCase()))
 const [id,v]=rows.find(([k])=>k===key)||rows[0]||[]
 const heading=(k,v)=>['rl','hl'].includes(kind)?k.slice(3):title(v)
 function edit(value=null){
  remember(value);warn('')
  set(value||{id:crypto.randomUUID(),title:'',body:'',url:'',site:'',topic:folder==='*'?'':folder,people:[],todos:[],created:Date.now(),source:'Windows'})
 }
 function submit(e){
  e.preventDefault()
  if(base&&JSON.stringify(records['n:'+base.id])!==JSON.stringify(base))return warn('Phone copy changed. Copy your draft before reopening.')
  const next={...draft,updated:Date.now()}
  if(kind==='b'){
   try{const url=new URL(next.url);if(!['https:','http:'].includes(url.protocol))throw Error();if(next.url!==base?.url)next.site=url.hostname}
   catch{return warn('Enter an http or https link.')}
  }
  if(!next.title.trim()&&!next.body.trim()&&!next.url)return warn('Enter a title or note.')
  if(!store(next,'n'))return warn('Please wait for pairing to finish.')
  set(null);search('');filter('*');select('n:'+next.id)
 }
 const folders=groups.g.map(([,g])=><option key={g.id} value={g.id}>{g.name}</option>)
 return <div className="library">
 <div className="collections"><h2>{backup?'Backup preview':'My library'}</h2>{backup?<button className="primary" onClick={()=>{preview(null);filter('*');search('');select('');warn('')}}>Close preview</button>:<label className="backup" title="Read-only · no settings or API keys imported">View backup<input type="file" disabled={!!draft} hidden accept=".json" onChange={readBackup}/></label>}{Object.entries(labels).map(([k,label])=><button key={k} disabled={!!draft} className={k===kind?'chosen':''} onClick={()=>{choose(k);select('');filter('*');search('');warn('')}}>{label}<small>{groups[k].length}</small></button>)}</div>
 <div className="records"><input placeholder={'Search '+labels[kind].toLowerCase()} disabled={!!draft} value={q} onChange={e=>search(e.target.value)}/>
 {note&&<select aria-label="Filter folder" disabled={!!draft} value={folder} onChange={e=>filter(e.target.value)}><option value="*">All folders</option><option value="">Inbox</option>{folders}</select>}
 <div>{rows.map(([k,r])=><button key={k} disabled={!!draft} className={id===k?'chosen':''} onClick={()=>{select(k);warn('')}}>{r.pinned?'★ ':''}{heading(k,r)}<small>{r.archived?'Archived · ':''}{r.url||r.body||r.cat||stamp(r.start)}</small></button>)}</div>
 {note&&!backup&&<button disabled={!!draft} className="primary" onClick={()=>edit()}>+ New {kind==='b'?'bookmark':'note'}</button>}</div>
 <div className="reader">{draft?<form onSubmit={submit}>
 <input placeholder="Title" autoFocus value={draft.title} onChange={e=>set({...draft,title:e.target.value})}/>
 {kind==='b'&&<input placeholder="https://" type="url" required value={draft.url} onChange={e=>set({...draft,url:e.target.value})}/>}
 <select aria-label="Folder" value={draft.topic} onChange={e=>set({...draft,topic:e.target.value})}><option value="">Inbox</option>{folders}</select>
 <textarea placeholder="Write a note" value={draft.body} onChange={e=>set({...draft,body:e.target.value})}/>
 <div><button className="primary">Save</button><button type="button" onClick={()=>{set(null);warn('')}}>Cancel</button></div></form>:v?<><small>{backup?'Read only · ':''}{note?(records['g:'+v.topic]?.name||'Inbox'):labels[kind]}</small><h1>{heading(id,v)}</h1>
 {note&&!backup&&<button onClick={()=>edit(v)}>Edit</button>}{v.url&&<button onClick={()=>sys('open-link',v.url).catch(()=>warn('Cannot open link'))}>Open link</button>}
 <button onClick={()=>copy(v.url||v.body||detail(id,v)||title(v)).then(()=>warn('Copied'),()=>warn('Copy failed'))}>Copy</button>
 <article>{detail(id,v)}</article></>:<><h1>{q?'No matches':'No '+labels[kind].toLowerCase()+' here yet'}</h1><p>{backup?'Read-only backup preview':linked?'Keep SayDo open on Android during sync.':'Connect your personal Android library or work offline.'}</p>{!backup&&<button onClick={pair}>{linked?'Phone sync':'Connect phone'}</button>}</>}
 <small role="status">{error}</small></div></div>
}
export function Calculator(){
 const [value,set]=useState(''),[history,log]=useState([]),[msg,show]=useState('')
 function run(){
  try{const result=calculate(value);log([[value,result],...history].slice(0,12));set(result);show('')}
  catch{show('Check expression')}
 }
 return <div className="calc"><div><input autoFocus aria-label="Expression" value={value} maxLength={200} placeholder="0" onKeyDown={e=>{if(e.key==='Enter')run()}} onChange={e=>{show('');set(e.target.value)}}/>
 <div className="keys">{['C','(',')','÷','7','8','9','×','4','5','6','−','1','2','3','+','%','0','.','=','⌫'].map(t=><button key={t} className={t==='='?'primary':''} onClick={()=>{show('');if(t==='=')run();else set(t==='C'?'':t==='⌫'?value.slice(0,-1):(value+t).slice(0,200))}}>{t}</button>)}</div></div>
 <div><h2>History</h2><small>{msg||'Select a result to reuse it'}</small>{history.map(([q,r],i)=><button key={i} onClick={()=>set(r)}>{q} = {r}</button>)}<button disabled={!value} onClick={()=>copy(value).then(()=>show('Copied'),()=>show('Copy failed'))}>Copy display</button></div></div>
}
