import React,{useState as state,useEffect as effect,useLayoutEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {motion,Reorder,useDragControls} from 'motion/react'
import {listen} from '@tauri-apps/api/event'
import {invoke} from '@tauri-apps/api/core'
import {getCurrentWebview} from '@tauri-apps/api/webview'
import {House,Inbox,PanelsTopLeft,LayoutGrid,Settings,Plus,Clock3,RotateCcw,Pause,Play,SkipBack,SkipForward,Music,ListMusic,Pin,Bell,Calculator as Calc,Check,Search,X,ChevronLeft,Clipboard,Folder,RefreshCw,NotebookPen,Timer,CalendarDays} from 'lucide-react'
import {native,read,save,visible,edit,sync,connect,disconnect,conflicts,sys,http} from './data'
import './style.css'
import {Library,Calculator} from './Library'
import {capture} from './tools.mjs'
let db:any,prefs:any,busy=false,locked=false,installing=false
const pad=n=>String(n).padStart(2,'0'),fmt=n=>pad(Math.floor(n/60))+':'+pad(Math.floor(n%60))
const date=(n=Date.now())=>new Date(n).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})
const hhmm=n=>new Date(n).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'})
const pages=['Home','Tray','Widgets','Library','Tools'],icons=[House,Inbox,PanelsTopLeft,NotebookPen,LayoutGrid]
import {position,findLyrics} from './lyrics.mjs'
const LyricScroll=React.memo(function LyricScroll({lines,idx,still,onSeek}){
 const rail=useRef<HTMLDivElement>(null)
 const last=useRef(-1)
 useLayoutEffect(()=>{
  const el=rail.current!
  const active=el.children[Math.max(0,idx)] as HTMLElement
  const place=()=>{
   const offset=active.offsetTop+active.offsetHeight/2-Math.min(19,Math.max(0,62-active.offsetHeight/2))
   el.style.transform='translate3d(0,'+(-offset)+'px,0)'
  }
  el.style.transition=still||last.current<0||Math.abs(idx-last.current)>1?'none':'transform 350ms cubic-bezier(.2,.82,.24,1)'
  last.current=idx
  place()
  const observer=new ResizeObserver(place)
  observer.observe(el)
  return ()=>observer.disconnect()
 },[idx,lines,still])
 return <div className="rolling"><div ref={rail} className="lyric-rail">
  {lines.map(([at,line],i)=><button tabIndex={i===idx?0:-1} key={i} aria-current={i===idx?'true':undefined} className={i===idx?'current':i===idx+1?'upcoming':''} onClick={()=>onSeek(at)}>{line}</button>)}
 </div></div>
})
const lyricCache=new Map<string,any[]>()
function Lyrics({song,still,retry,enabled,onSeek}){
 const [lines,setLines]=state<any[]>([]),[label,setLabel]=state(''),[idx,index]=state(-1)
 effect(()=>{
  let cancelled=false
  setLines([]);index(-1)
  if(!song.title||!enabled)return
  setLabel('Finding lyrics…')
  const key=song.id+'|'+song.end
  const cached=lyricCache.get(key)
  if(cached){setLines(cached);setLabel('');return}
  findLyrics(song,http).then(rows=>{
   if(rows.length&&!cancelled){
    if(lyricCache.size>=6)lyricCache.delete(lyricCache.keys().next().value)
    lyricCache.set(key,rows)
   }
   if(!cancelled){setLines(rows);setLabel(rows.length?'':'No synced lyrics found')}
  }).catch(()=>{if(!cancelled)setLabel('Couldn’t reach LRCLIB')})
  return ()=>{cancelled=true}
 },[song.id,song.title,song.artist,retry,enabled])
 effect(()=>{
  if(!lines.length)return
  let timeout
  function tick(){
   const pos=position(song,performance.now())
   const next=lines.findIndex(row=>row[0]>pos)
   index(next<0?lines.length-1:next-1)
   if(song.playing&&next>=0&&(!song.end||lines[next][0]<=song.end))
    timeout=setTimeout(tick,Math.max(10,(lines[next][0]-pos)*1000+2))
  }
  tick()
  return ()=>clearTimeout(timeout)
 },[lines,song])
 if(!song.title||!enabled||!lines.length)return <div className="lyric-lines"><b>{!song.title?'Play a song':!enabled?'Lyrics are off':label}</b><p>{!song.title?'Open Spotify or YouTube':!enabled?'Enable in Settings → Media':'Synced by LRCLIB'}</p></div>
 return <LyricScroll lines={lines} idx={idx} still={still} onSeek={onSeek}/>
}

function Updates(){
 const [result,show]=state<any>({})
 async function checkBuild(){
  show({text:'Checking…'})
  try{
   const r:any=await invoke('updates')
   show({...r,text:r.number?'Build '+r.number+' available. Save the ZIP to Downloads. SayDo will verify it and restart.':'Up to date · Build '+r.current})
  }catch{show({text:'Could not check GitHub. Try again.'})}
 }
 return <div className="setting-line"><div><b>Windows preview</b><p>{result.text||'Updates from windows-preview'}</p></div>
 {result.artifact&&result.digest?<button disabled={result.waiting||busy} onClick={async()=>{
   if(installing||busy)return
   installing=true
   show({...result,waiting:true,text:'Waiting for verified setup in Downloads…'})
   try{
    await save('state',db);await save('desktop',prefs)
    await invoke('upgrade',{artifact:result.artifact})
   }catch(e){show({text:String(e)})}finally{installing=false}
  }}>Install update</button>:result.artifact?<button onClick={()=>sys('download',result.run+'/'+result.artifact).catch(()=>show({text:'Could not open GitHub'}))}>Download setup</button>:<button disabled={result.text==='Checking…'} onClick={checkBuild}>Check for updates</button>}</div>
}
const topics={'General':'hover clipboard pin','Appearance':'motion performance balanced still','Behavior':'escape drag files','Media':'lyrics music synced','Spotlight & tools':'calculator shelf tray notifications','Shortcuts':'keyboard','System':'cpu ram startup windows updates','Account':'android phone pair sync'}

const digits=['0e11111111110e','040c040404040e','0e11010204081f','1e01010e01011e','02060a121f0202','1f10101e01011e','0e10101e11110e','1f010204080808','0e11110e11110e','0e11110f01010e']
function Dots({time}){
 return <svg viewBox="0 0 134 35" className="dots">{[...time].map((c,i)=>Array.from({length:35},(_,j)=>{
 const r=Math.floor(j/5),k=j%5,code=c===':'?[2,4].includes(r)?4:0:parseInt(digits[+c].slice(r*2,r*2+2),16)
 return <circle key={j} cx={i*27+k*5+3} cy={r*5+2} r="1.83" fill="white" opacity={(code&(16>>k))?1:.11}/>
 }))}</svg>
}
function Widget({children,k,saveOrder,still}){
 const drag=useDragControls()
 return <Reorder.Item value={k} className={'card '+k} dragControls={drag} dragListener={false} whileDrag={{scale:still?1:1.025,zIndex:10}} transition={still?{duration:0}:{type:'spring',stiffness:480,damping:38}} onDragEnd={saveOrder} dragMomentum={false}>
 <i className="grip" title="Drag to rearrange" onPointerDown={e=>drag.start(e)}/>{children}
 </Reorder.Item>
}
function PhoneSync({status,check,replace,resolve}){
 const [mode,setMode]=state('main'),[error,fail]=state('')
 const linked=!!db.topic
 const pending=Object.keys(db.pending).length
 const blocked=linked&&db.ready?conflicts(db):[]
 const stamp=t=>t?new Date(t).toLocaleString():'None recorded'
 const begin=async e=>{
  e.preventDefault()
  if(busy)return
  try{
   const next=connect(db,String(new FormData(e.currentTarget).get('code')))
   if(await replace(next)){setMode('main');fail('');check()}else fail('Save failed. Pairing unchanged.')
  }catch(err){fail(err.message==='Different library'?'Reconnect the original library to protect your local records.':err.message==='Use a personal invite'?'Use a personal invite to keep local tasks private.':'Invalid invite')}
 }
 const cancel=()=>{fail('');setMode('main')}
 if(!linked||mode==='connect')return <form className="phone" onSubmit={begin}>
  <h1>{linked?'Reconnect phone':'Connect phone'}</h1>
  <p>On Android, tap your initials → Pair Windows → Continue → Copy invite code. Transfer it privately to this PC.</p>
  <input autoFocus aria-label="Private invite" type="password" autoComplete="off" name="code" placeholder="Paste SAYDO1 invite" required/>
  <button className="primary" disabled={busy}>Pair and sync</button>
  {linked&&<button type="button" onClick={cancel}>Cancel</button>}
  {!!Object.keys(visible(db)).length&&<label><input type="checkbox" required/> Share local tasks, notes, bookmarks and pending edits with this list. Only use an invite you trust.</label>}
  <p role="status">{error||(!linked&&status.startsWith('Save failed')?status:'')}</p>
 </form>
 return <section className="phone">
  <h1>Phone sync</h1>
  <div className="sync-line"><b>{db.ready?'Linked':'Invite saved'}</b><span role="status">{status}</span></div>
  <div className="sync-line">Last relay check <time>{stamp(db.lastSync)}</time></div>
  <div className="sync-line">Last phone data received <time>{stamp(db.lastReceived)}</time></div>
  <p>{pending?pending+' local change'+(pending===1?'':'s')+' waiting. ':''}{db.ready?'Sync checks the relay. Phone delivery is not confirmed.':'Keep Android open. Waiting for a full phone copy.'}</p>
  {mode==='disconnect'?<><p>Stop syncing and remove the saved invite from this PC? Records and pending edits stay here. You’ll need an invite to reconnect.</p>
  <button disabled={busy} onClick={async()=>{if(await replace(disconnect(db)))cancel()}}>Confirm disconnect</button><button onClick={cancel}>Cancel</button></>:<>
  <button disabled={busy} className="primary" onClick={()=>check()}>Sync now</button>
  <button disabled={busy} onClick={()=>check(true)}>Request fresh phone copy</button>
  <button disabled={busy} onClick={()=>setMode('connect')}>Reconnect phone</button>
  <button disabled={busy} onClick={()=>setMode('disconnect')}>Disconnect</button>
  {blocked.length>0&&<div className="conflicts"><p>Review each change before sending it again or accepting the phone copy.</p>
   {blocked.map(k=><div className="choice" key={k}>
    <div>Windows · {db.pending[k].value.title||db.pending[k].value.intention} {db.pending[k].value.url} {db.pending[k].value.body} ({db.pending[k].value.done?'done':'open'})</div>
    <div>Phone · {db.tasks[k]?[db.tasks[k].title,db.tasks[k].url,db.tasks[k].body,db.tasks[k].intention,db.tasks[k].done?'Done':''].join(' '):'Deleted'}</div>
    <button disabled={busy} onClick={()=>resolve(k,true)}>Keep Windows</button>
    <button disabled={busy} onClick={()=>resolve(k,false)}>Use phone</button>
   </div>)}</div>}
  </>}
 </section>
}

function App(){
 const [monitors,displays]=state(0)
 effect(()=>{if(native){import('@tauri-apps/api/window').then(api=>api.availableMonitors()).then(ms=>displays(ms.length)).catch(()=>{})}},[])
 const [startup,setStartup]=state(false)
 effect(()=>{if(native)sys('startup-status').then(v=>setStartup(v==='true')).catch(()=>{})},[])
 async function changeStartup(){try{setStartup((await sys(startup?'startup-off':'startup-on'))==='true')}catch{say('Could not change Windows startup')}}
 const [settingsTab,settingsPage]=state('General'),[stats,stat]=state({cpu:null,ram:null}),[opened,open]=state(!native),[view,set]=state('Widgets'),[now,clock]=state(Date.now()),[status,info]=state(db.topic?'Linked':'Disconnected'),[done,finish]=state(false),[task,form]=state<any>(null),[note,write]=state(prefs.note||''),[items,reorder]=state(prefs.order||['Tasks','Timer','Notepad','Events']),[clips,collect]=state<any[]>([]),[filter,select]=state('All'),[query,search]=state(''),[song,track]=state<any>({}),[retry,reloadLyrics]=state(0),[options,update]=state({...prefs}),[message,say]=state(''),[term,searchSettings]=state(''),[timing,timer]=state(prefs.timer||{mode:'Focus',total:1500,left:1500,end:0}),[draftTitle,titleChange]=state(''),[alertTask,remind]=state<any>(null),[battery,power]=state(''),[count,refresh]=state(0),[pinned,pin]=state(false),[alerts,log]=state<string[]>([])
 const live=useRef<any>({}),box=useRef<HTMLDivElement>(null)
 const records=React.useMemo(()=>visible(db),[count,status])
 const list:any[]=React.useMemo(()=>Object.entries(records).filter(([k])=>k.startsWith('t:')).map(([,t])=>t).sort((a:any,b:any)=>(a.dueAt||1e14)-(b.dueAt||1e14)||b.createdAt-a.createdAt),[records])
 const tasks=list.filter(t=>!!t.done===done),events=list.filter(t=>t.dueAt&&!t.done&&new Date(t.dueAt).toDateString()===new Date(now).toDateString())
 const remain=timing.end?Math.max(0,Math.ceil((timing.end-now)/1000)):timing.left
 const running=!!timing.end
 const level=options.level||'Balanced',still=level==='Still'||options.motion===false
 const change=(v)=>{Object.assign(prefs,v);update({...prefs});save('desktop',prefs)}
 effect(()=>{if(native){sys('display',String(options.display||0));sys('fullscreen',options.fullscreen===false?'off':'on')}},[options.display,options.fullscreen])
 const go=v=>{if(installing)return;open(true);set(v)}
 const reset=(seconds=timing.total,mode=timing.mode)=>timer({mode,total:seconds,left:seconds,end:0})
 const toggle=()=>{
  const t=Date.now()
  clock(t)
  if(timing.finished)return
  if(timing.mode==='Alarm'&&running){timer({...timing,end:0,left:0,total:0});return}
  if(timing.mode==='Alarm'&&!running){
   if(!timing.alarm){say('Choose an alarm time first');setTimeout(()=>say(''),2500);return}
   const [h,m]=timing.alarm.split(':').map(Number),target=new Date(t)
   target.setHours(h,m,0,0)
   if(+target<=t)target.setDate(target.getDate()+1)
   const seconds=Math.ceil((+target-t)/1000)
   timer({...timing,left:seconds,total:seconds,end:+target})
   return
  }
  const left=running?Math.max(0,Math.ceil((timing.end-t)/1000)):timing.left||timing.total
  timer({...timing,left,end:running?0:t+1000*left})
 }
 function notify(text){
   say(text);log(a=>[text,...a].slice(0,30));setTimeout(()=>say(''),5000)
   try{const c=new AudioContext(),o=c.createOscillator(),g=c.createGain();g.gain.value=.08;g.gain.exponentialRampToValueAtTime(.001,c.currentTime+.7);o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+.7);o.onended=()=>c.close()}catch{}
 }
 async function replace(next){
  if(busy)return false
  busy=true;locked=true;info('Saving…')
  try{
   await save('state',next)
   db=next;info(db.topic?'Invite saved':'Disconnected');return true
  }catch{info('Save failed. Pairing unchanged.');return false}
  finally{busy=false;locked=false;refresh(n=>n+1)}
 }
 async function resolve(k,local){
  if(busy||!db.pending[k])return
  const next=structuredClone(db)
  if(local)next.pending[k]={value:next.pending[k].value,base:next.tasks[k]??null}
  else delete next.pending[k]
  if(await replace(next))check()
 }
 async function check(fresh=false){
   if(!db.topic||busy||installing)return
   busy=true;info('Syncing…')
   if(fresh){db.want=true;db.ready=false;db.since=0;delete db.requestTime}
   try{
    let result
    try{result=await sync(db)}
    catch(err){
     const name=err?.name
     result=name==='OperationError'||name==='InvalidCharacterError'?'Cannot read sync data. Check your invite and reconnect.':
       name==='SyntaxError'?'Unexpected relay response. Request a fresh copy.':'Cannot reach ntfy.sh. Check your connection and retry.'
    }
    await save('state',db)
    info(result)
   }catch{info('Save failed. Check available disk space.')}
   finally{busy=false;locked=false;refresh(n=>n+1)}
 }
 function storeRecord(t,kind){
  if(locked||db.project&&kind!=='t')return false
  edit(db,t,kind);refresh(n=>n+1)
  save('state',db).then(()=>check(),()=>info('Save failed'))
  return true
 }
 function commit(t){
   if(locked)return notify("Saving connection. Try again in a moment.")
   if(view==='Edit task'&&task?.title&&JSON.stringify(records['t:'+task.id])!==JSON.stringify(task))return notify('Phone copy changed. Reopen the task before editing.')
   if(t.recurrence&&t.recurrence!=='none')return notify('Edit recurring tasks on Android')
   storeRecord({...t,changedAt:Date.now()},'t');form(null);return true
 }
 function editor(t=null,event=false){
   titleChange(t?.title||'');form(t||{id:crypto.randomUUID(),title:'',done:false,project:db.project||'',createdAt:Date.now(),recurrence:'none',dueAt:event?Math.ceil((Date.now()+60000)/3600000)*3600000:0});go('Edit task')
 }
 const append=(kind,value)=>collect(a=>[{kind,value,pinned:a.find(x=>x.value===value)?.pinned},...a.filter(x=>x.value!==value)].slice(0,40))
 live.current={opened,view,pinned,check,enter:()=>{if(prefs.hover!==false){clock(Date.now());if(!live.current.opened&&alertTask)set('Widgets');else if(!live.current.opened&&prefs.landing)set(prefs.landing);open(true)}},key:(k)=>{if(k==='next')sys('next');else if(k==='timer')toggle();else if(k==='show')go('Widgets');else if(k==='add')editor();else go('Settings')},append}
 effect(()=>{
   let exit:any,disposed=false,un:any[]=[]
   const onInside=(inside:boolean)=>{clearTimeout(exit);if(inside)live.current.enter();else exit=setTimeout(()=>{if(!installing&&!document.querySelector('.reader form')&&!live.current.pinned&&!document.activeElement?.matches('input,textarea,select'))open(false)},0)}
   const block=e=>{if(installing){e.preventDefault();e.stopImmediatePropagation()}}
   window.addEventListener('click',block,true)
   const key=e=>{if(!installing&&e.key==='Escape'&&prefs.escape!==false){(document.activeElement as any)?.blur();pin(false);open(false)}}
   window.addEventListener('keydown',key)
   if(native){
     listen<boolean>('inside',e=>onInside(e.payload)).then(f=>un.push(f))
     listen<string>('shortcut',e=>live.current.key(e.payload)).then(f=>un.push(f))
     getCurrentWebview().onDragDropEvent(e=>{if(e.payload.type==='drop'&&prefs.drops!==false){e.payload.paths.forEach(p=>append('Files',p));select('All');search('');go('Tray')}}).then(f=>un.push(f))
   }
   let last='',pending=false
   const poll=async()=>{
     if(!native||pending||!prefs.clipboard||installing)return
     pending=true
     try{
       if(prefs.clipboard){const v=await sys('read');if(prefs.clipboard&&v&&v!==last&&v.length<50000&&!v.includes('SAYDO1:'))append(/^https?:/.test(v)?'Links':/^#[0-9a-f]{6}$/i.test(v)?'Colors':v.includes('\n')?'Code':'Text',v);last=v}


     }catch{}finally{pending=false}
   }
   const gather=async()=>{if(native&&(prefs.stats!==false||live.current.view==='Settings')&&live.current.opened&&['Widgets','Settings'].includes(live.current.view)){try{stat(JSON.parse(await sys('stats')))}catch{}}}

   const charge=async()=>{if(native)try{power(await sys('battery'))}catch{}}
   charge()
   const batteryPoll=setInterval(charge,60000)
   const d=setInterval(gather,3500)
   const a=setInterval(()=>{const t=Date.now();if(live.current.opened||prefs.timer?.end||Math.floor(t/10000)!==Math.floor((t-1000)/10000))clock(t)},1000),b=setInterval(()=>live.current.check(),30000),c=setInterval(poll,2000)
   poll();check()
   return ()=>{disposed=true;[a,b,c,d,batteryPoll].forEach(clearInterval);clearTimeout(exit);un.forEach(f=>f());window.removeEventListener('click',block,true);window.removeEventListener('keydown',key)}
 },[])
 useLayoutEffect(()=>{if(native&&box.current){const el=box.current;const updateBounds=()=>{invoke('bounds',{w:el.offsetWidth+(el.classList.contains('compact')?26:0),h:el.offsetHeight}).catch(console.error)};const o=new ResizeObserver(updateBounds);o.observe(el);updateBounds();return()=>o.disconnect()}},[opened,view,running,message,song.title])
 effect(()=>{prefs.timer=timing;save('desktop',prefs)},[timing])
 const seen=useRef(new Set())
 effect(()=>{
  if(running&&!remain){
   notify(timing.mode+' complete')
   if(timing.taskId){
    if(!db.project)storeRecord({id:timing.session,start:timing.started,seconds:timing.total,topic:'',kind:'pomo',taskId:timing.taskId,intention:timing.title,note:''},'fs')
    timer({...timing,end:0,left:0,finished:true})
   }else reset(timing.mode==='Alarm'?0:timing.total)
  }
  if(prefs.snooze?.at<=now){const t=list.find(t=>t.id===prefs.snooze.id);change({snooze:null});if(t&&!t.done){remind(t);notify(t.title)}}
  for(const t of list)if(!t.done)for(const v of t.reminders||[])if(now>=v&&now-v<60000&&!seen.current.has(t.id+v)){seen.current.add(t.id+v);remind(t);notify(t.title)}
 },[now])
 effect(()=>{
  if(!native||!opened||view==='Widgets'&&options.stats===false||!['Widgets','Settings'].includes(view))return
  const get=()=>sys('stats').then(s=>stat(JSON.parse(s))).catch(()=>{})
  get()
 },[opened,view])
 const known=useRef('')
 effect(()=>{
  if(!native||(opened&&view!=='Home'))return
  let done=false,timeout
  async function readMedia(){
   try{
    const next:any=await invoke('media',{known:known.current})
    if(done)return
    known.current=next?.id||''
    track(old=>next&&!opened&&old.id===next.id&&old.playing===next.playing?old:next?{...next,sample:performance.now(),art:next.art||(old.id===next.id?old.art:null)}:old.title?{}:old)
   }catch{}finally{if(!done)timeout=setTimeout(readMedia,opened?1000:3000)}
  }
  readMedia()
  return ()=>{done=true;clearTimeout(timeout)}
 },[opened,view])

 function startFocus(t,seconds=1500){
  if(running)return notify('Pause the current timer first')
  if(options.hidden?.includes('Timer'))toggleCard('Timer')
  const started=Date.now()
  timer({mode:'Focus',total:seconds,left:seconds,end:started+seconds*1000,started,session:crypto.randomUUID(),taskId:t.id,title:t.title})
  clock(started);pin(false);open(false)
 }
 const focused=list.find(t=>t.id===timing.taskId)
 const suggested=!task?.title?capture(draftTitle):null
 function row(t){return <div key={t.id} className="row"><button className="check" aria-label="Toggle completion" onClick={()=>commit({...t,done:!t.done,completedAt:t.done?0:Date.now(),doneBy:t.done?'':'Desktop'})}>{t.done&&<Check/>}</button><button onClick={()=>editor(t)}>{t.title}</button>{!t.done&&<button title="Focus for 25 minutes" onClick={()=>startFocus(t)}><Timer/></button>}{!!t.dueAt&&<small>{hhmm(t.dueAt)}</small>}</div>}
 const tabs=(a,selected,fn)=><div className="tabs">{a.map(x=><button className={selected===x?'on':''} key={x} onClick={()=>fn(x)}>{x}</button>)}</div>
 function card(k){
  const taskCard=k==='Tasks'
  return <Widget k={k} key={k} still={still} saveOrder={()=>{prefs.order=live.current.order;save('desktop',prefs)}}>
   <div className="wave"/><div className="land"/>
   {k==='Timer'?<>
    {tabs(['Focus','Timer','Alarm'],timing.mode,v=>{if(!running)reset(v==='Focus'?1500:v==='Alarm'?0:300,v);else{say('Pause before changing timer mode');setTimeout(()=>say(''),2000)}})}
    <Dots time={timing.mode==='Alarm'&&!running?timing.alarm||'00:00':remain>=6000?fmt(remain/60):fmt(remain)}/><center>{running?(remain>=6000?'Hours · Minutes':timing.title||'Running'):timing.mode==='Alarm'?'Local time':remain!==timing.total?'Paused':'Ready'}</center>
    <div className="progress"><i style={{width:(timing.total?100*(1-remain/timing.total):0)+'%'}}/></div>
    <div className="controls">{timing.finished&&focused?<><button onClick={()=>startFocus(focused,300)}>+5 min</button><button onClick={()=>{if(!focused.done)commit({...focused,done:true,completedAt:Date.now(),doneBy:'Desktop'});reset()}}>Finish task</button></>:<button className="start" onClick={toggle}>{timing.mode==='Alarm'?(running?'Cancel':'Set alarm'):running?'Pause':remain===timing.total?'Start':'Resume'}</button>}<button aria-label="Reset timer" onClick={()=>reset(timing.mode==='Alarm'?0:timing.total)}><RotateCcw/></button></div>
    {timing.mode==='Alarm'?<input type="time" aria-label="Alarm time" disabled={running} value={timing.alarm||''} onChange={e=>timer({...timing,alarm:e.target.value})}/>:<div className="presets">{[15,25,45].map(n=><button key={n} className={timing.total===60*n?'on':''} onClick={()=>reset(n*60)}>{n}m</button>)}<button onClick={()=>go('Custom timer')}>Custom</button></div>}
   </>:<>
    <h2>{taskCard?"Today’s tasks":k}</h2>
    {taskCard?<>{tabs(['To do','Completed'],done?'Completed':'To do',x=>finish(x==='Completed'))}<div className="scroll" key={String(done)}>{tasks.length?tasks.map(row):"You’re all caught up."}</div></>:k==='Notepad'?<><small>Local scratchpad</small><textarea aria-label="Quick note" value={note} onChange={e=>{write(e.target.value);prefs.note=e.target.value;save('desktop',prefs)}}/><button disabled={!note.trim()||!!db.project} onClick={()=>{
 const now=Date.now()
 if(storeRecord({id:crypto.randomUUID(),title:note.trim().split('\n')[0].slice(0,60),body:note,url:'',site:'',topic:'',people:[],todos:[],created:now,updated:now,source:'Windows'},'n'))go('Library')
 }}>Copy to library</button></>:<><small>Today · {new Date().toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short'})}</small><div className="scroll">{events.length?events.map(t=><button className="event" key={t.id} onClick={()=>editor(t)}>{t.title}<small>{date(t.dueAt)} · {hhmm(t.dueAt)}</small></button>):'No events today.'}</div></>}
    {k!=='Notepad'&&<button className="add" onClick={()=>editor(null,!taskCard)}><Plus/>{taskCard?'Add a task…':'Add an event…'}<Clock3/></button>}
   </>}
  </Widget>
 }
 live.current.order=items
 const shown=items.filter(k=>!options.hidden?.includes(k))
 const toggleCard=k=>{const hidden=options.hidden||[];if(shown.length>1||hidden.includes(k))change({hidden:hidden.includes(k)?hidden.filter(x=>x!==k):[...hidden,k]})}
 const today=new Date(now),day=today.getDate(),suffix=day>10&&day<14?'th':({1:'st',2:'nd',3:'rd'}[day%10]||'th')
 const filtered=clips.filter(c=>(filter==='All'||(filter==='Pinned'?c.pinned:filter===c.kind))&&c.value.toLowerCase().includes(query.toLowerCase()))
 const seekTo=React.useCallback(async seconds=>{
   try{
    await invoke('seek',{seconds,id:song.id})
    track(prev=>prev.id===song.id?{...prev,pos:seconds,sample:performance.now()}:prev)
   }catch{say('This player does not support seeking');setTimeout(()=>say(''),3000)}
 },[song.id])
 const elapsed=position(song,performance.now())
 function page(){
  switch(view){
   case 'Widgets':return <><div className="heading"><h1>{today.toLocaleDateString('en-US',{weekday:'long'})}, {day}{suffix} {today.toLocaleDateString('en-GB',{month:'long',year:'numeric'})}</h1><div className="stat-pills"><button className="pair" onClick={()=>go('Pair Windows')}>{db.topic?'Phone sync':'Connect phone'}</button>{options.stats!==false&&<><span>CPU {stats.cpu==null?'…':stats.cpu+'%'}</span><span>RAM {stats.ram==null?'…':stats.ram+'%'}</span></>}</div></div>
   {alertTask&&<div className="due">{alertTask.title}<button onClick={()=>{const t=list.find(t=>t.id===alertTask.id);if(t&&!t.done)commit({...t,done:true,completedAt:Date.now(),doneBy:'Desktop'});remind(null)}}>Complete</button><button onClick={()=>{change({snooze:{id:alertTask.id,at:Date.now()+600000}});remind(null)}}>Snooze 10m</button><button onClick={()=>remind(null)}>Dismiss</button></div>}
   <Reorder.Group axis="x" values={shown} onReorder={v=>reorder([...v,...items.filter(k=>!shown.includes(k))])} className={'cards '+(options.large?'large':'')}>{shown.map(card)}</Reorder.Group></>
   case 'Home':return <div className={"music "+(song.playing?"playing":"paused")} style={{'--art':song.art?'url(data:image/jpeg;base64,'+song.art+')':'none'} as any}>
    <section className="media-left">
      <div className="song"><div key={song.id} className="cover">{!song.art&&<Music/>}</div><div className="song-details"><h1>{song.title||'No media playing'}</h1><p>{song.artist||''}</p></div><div className="equalizer"><i/><i/><i/><i/><i/></div></div>
      <div className="seek"><small>{fmt(elapsed).replace(/^0/,"")}</small><button className="progress" aria-label="Seek in song" disabled={!song.end} onClick={e=>{const r=e.currentTarget.getBoundingClientRect();seekTo(song.end*Math.min(1,Math.max(0,(e.clientX-r.left)/r.width)))}}><i style={{width:Math.min(100,elapsed*100/(song.end||1))+'%'}}/></button><small>{fmt(song.end||0).replace(/^0/,"")}</small></div>
      <div className="media-controls"><button title="Open clipboard" onClick={()=>go('Tray')}><ListMusic/></button><div>{[SkipBack,song.playing?Pause:Play,SkipForward].map((Icon,i)=><button key={i} aria-label={["Previous","Play or pause","Next"][i]} onClick={()=>sys(['prev','play','next'][i])}><Icon/></button>)}</div><span style={{width:36}}/></div>
    </section>
    <aside className="media-right">{options.widget==='Clock'?<h1>{hhmm(now)}</h1>:options.widget==='Focus'?<Dots time={fmt(remain)}/>:options.widget==='Calendar'?<h1>{date()}</h1>:<Lyrics key={song.id} onSeek={seekTo} song={song} still={still} retry={retry} enabled={options.autoLyrics!==false}/>}
      <div className="media-actions"><button title="Reload lyrics" disabled={!song.title||options.autoLyrics===false} onClick={()=>{lyricCache.delete(song.id+'|'+song.end);change({widget:'Lyrics'});reloadLyrics(x=>x+1)}}><RefreshCw/></button><button title="Customise Home" onClick={()=>go('Customise')}><LayoutGrid/></button></div>
    </aside></div>
   case 'Customise':return <div className="customise-home"><div className="customise-music"><div className="cover" style={{'--art':song.art?'url(data:image/jpeg;base64,'+song.art+')':'none'} as any}><Music/></div><div><h2>{song.title||'No media playing'}</h2><small>{song.artist||''}</small></div></div><div className="widget-choice"><div><h2>Customise</h2><small>Select a widget</small></div>{[['Focus',Timer],['Calendar',CalendarDays],['Clock',Clock3],['Lyrics',Music]].map(([name,I]:any)=><button key={name} className={options.widget===name?'selected':''} onClick={()=>change({widget:name})}><I/><small>{name}</small></button>)}<button className="done-choice" onClick={()=>go('Home')}>✓ Done</button></div></div>
   case 'Tray':return <div className="tray-page"><div className="tray-head"><div className="tray-search"><Search/><input placeholder="Search" value={query} onChange={e=>search(e.target.value)}/></div><button disabled={!clips.length} onClick={()=>collect(a=>a.filter(c=>c.pinned))}>Clear unpinned</button></div><div className="tray-filters">{['All','Pinned','Links','Text','Code','Colors','Files'].map(t=><button key={t} className={filter===t?'selected':''} onClick={()=>select(t)}>{t} <span>{t==='All'?clips.length:t==='Pinned'?clips.filter(x=>x.pinned).length:clips.filter(x=>x.kind===t).length}</span></button>)}</div><div className="clips tray-board">{filtered.length?filtered.map(c=><div className="clip-tile" key={c.value}><button className="clip-preview" onClick={async()=>{try{await sys('copy',c.value);say('Copied')}catch{say('Copy failed')}setTimeout(()=>say(''),1400)}}><b>{c.kind}</b><span>{c.value.slice(0,170)}</span><small>{c.kind==='Files'?'File path':c.kind} · Copy</small></button><div className="clip-actions"><button title="Pin" onClick={()=>collect(a=>a.map(x=>x.value===c.value?{...x,pinned:!x.pinned}:x))}>{c.pinned?'★':'☆'}</button><button title="Delete" onClick={()=>collect(a=>a.filter(x=>x.value!==c.value))}><X/></button></div></div>):<div className="tray-empty"><Folder/><h2>{clips.length?'No matching items':options.drops===false?'File drops are off':'Drop files here'}</h2><small>{options.clipboard?'Copied text appears here':'Turn on clipboard history in Settings'}</small></div>}</div></div>
   case 'Library':return db.project?<section><h1>Project only</h1><p>A personal phone invite is required to sync notes and bookmarks.</p></section>:<Library records={records} store={storeRecord} linked={!!db.topic} pair={()=>go('Pair Windows')}/>
   case 'Calculator':return <Calculator/>
   case 'Tools':return <div className="utilities"><button onClick={()=>go('Notifications')}><Bell/> Notifications</button><button onClick={()=>go('Calculator')}><Calc/> Calculator</button></div>

   case 'Notifications':return <section><h1>Notifications</h1>{alerts.map((v,i)=><p key={i}>{v}</p>)}<button onClick={()=>sys('notifications')}>Windows notifications</button></section>
   case 'Edit task':return <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);if(!String(f.get('title')).trim())return;const when=e.currentTarget.querySelector('input[type=datetime-local]') as HTMLInputElement;const useHint=!when.value&&suggested;const dueAt=useHint?suggested.dueAt:when.value===when.defaultValue?task.dueAt:Date.parse(when.value)||0;if(commit({...task,title:useHint?suggested.title:String(f.get('title')).trim(),dueAt,...(dueAt===task.dueAt?{}:{allDay:false,reminders:dueAt?[dueAt]:[]})}))go('Widgets')}}><h1>{task.title?'Edit task':'New task'}</h1><input autoFocus name="title" placeholder="What needs doing?" required value={draftTitle} onChange={e=>titleChange(e.target.value)}/>{suggested&&<small>Suggested if time is blank · {new Date(suggested.dueAt).toLocaleString()}</small>}<input type="datetime-local" name="when" defaultValue={task.dueAt?new Date(task.dueAt-new Date(task.dueAt).getTimezoneOffset()*60000).toISOString().slice(0,16):''}/><button>Save</button><small>Changing the time sets one reminder at the deadline.</small></form>
   case 'Custom timer':return <form onSubmit={e=>{e.preventDefault();reset(Number(new FormData(e.currentTarget).get('minutes'))*60);go('Widgets')}}><input type="number" min="1" max="1440" name="minutes" required placeholder="Minutes"/><button>Set timer</button></form>
   case 'Pair Windows':return <PhoneSync status={status} check={check} replace={replace} resolve={resolve}/>
   case 'Settings':return <div className="settings-scene">
     <div className="settings-sidebar"><div className="settings-search"><Search/><input aria-label="Search settings" placeholder="Search settings" value={term} onChange={e=>searchSettings(e.target.value)}/></div>{[['General','⚙'],['Appearance','✦'],['Behavior','▦'],['Media','♫'],['Spotlight & tools','⌕'],['Shortcuts','▤'],['System','⚒'],['Account','♟']].filter(([name])=>(name+' '+topics[name]).toLowerCase().includes(term.trim().toLowerCase())).map(([name,mark])=><button key={name} className={settingsTab===name?'selected':''} onClick={()=>{settingsPage(name);searchSettings('')}}><span>{mark}</span>{name}</button>)}</div>
     <div className="settings-main"><div className="settings-sky"><h1>{settingsTab}</h1><div className="settings-cloud">☁</div></div>
       <div className="settings-paper" key={settingsTab}>
       {settingsTab==='General'?<><small>Startup</small><div className="setting-line"><div><b>Open on hover</b><p>Expand when you point to the island.</p></div><button role="switch" aria-checked={options.hover!==false} className={'toggle '+(options.hover!==false?'enabled':'')} onClick={()=>change({hover:options.hover===false})}/></div><div className="setting-line"><div><b>Clipboard history</b><p>Store copied text until SayDo closes.</p></div><button role="switch" aria-checked={!!options.clipboard} className={'toggle '+(options.clipboard?'enabled':'')} onClick={()=>{if(options.clipboard)collect(a=>a.filter(x=>x.kind==='Files'));change({clipboard:!options.clipboard})}}/></div><div className="setting-line"><b>Display</b><select aria-label="Display" value={options.display||0} onChange={e=>change({display:+e.target.value})}><option value="0">Primary</option>{Array.from({length:monitors},(_,i)=><option key={i} value={i+1}>Display {i+1}</option>)}</select></div><small>Windows</small><div className="setting-line"><div><b>Pin island</b><p>Keep the island expanded while you work.</p></div><button role="switch" aria-checked={pinned} className={'toggle '+(pinned?'enabled':'')} onClick={()=>pin(!pinned)}/></div></>:null}
       {settingsTab==='Appearance'?<><small>Widgets · drag the top of a card to reorder</small><div className="setting-buttons">{items.map(k=><button key={k} onClick={()=>toggleCard(k)}>{shown.includes(k)?'✓ ':''}{k}</button>)}</div>
 <div className="setting-line"><button onClick={()=>change({large:!options.large})}>{options.large?'Standard size':'Larger cards'}</button><button onClick={()=>change({stats:options.stats===false})}>{options.stats===false?'Show':'Hide'} CPU & RAM</button></div>
 <small>Open on hover</small>{tabs(pages,options.landing||'Widgets',landing=>change({landing}))}
 <small>Appearance & animation</small><div className="setting-line"><div><b>Motion</b><p>Turn transitions off to reduce activity.</p></div><button role="switch" aria-checked={!still} className={'toggle '+(!still?'enabled':'')} onClick={()=>change({motion:still,level:still?'Balanced':'Still'})}/></div><small>Performance</small><div className="setting-buttons">{tabs(['Best','Balanced','Light','Still'],level,v=>change({level:v,motion:v!=='Still'}))}</div></>:null}
       {settingsTab==='Behavior'&&[['escape','Escape collapses the island'],['drops','Accept dropped files'],['fullscreen','Hide over fullscreen games and video']].map(([key,label])=><div className="setting-line" key={key}><b>{label}</b><button role="switch" aria-label={label} aria-checked={options[key]!==false} className={'toggle '+(options[key]!==false?'enabled':'')} onClick={()=>change({[key]:options[key]===false})}/></div>)}
       {settingsTab==='Media'&&<><div className="setting-line"><div><b>Automatic lyrics</b><p>Send song title and artist to LRCLIB while viewing lyrics.</p></div><button role="switch" aria-label="Automatic lyrics" aria-checked={options.autoLyrics!==false} className={'toggle '+(options.autoLyrics!==false?'enabled':'')} onClick={()=>change({autoLyrics:options.autoLyrics===false})}/></div><div className="setting-line"><b>Now playing</b><button onClick={()=>go('Home')}>Open music</button></div></>}
       {settingsTab==='Spotlight & tools'?<><small>Tools</small><div className="setting-line"><div><b>Clipboard shelf</b><p>Local text, links, colours and dropped file paths.</p></div><button onClick={()=>go('Tray')}>Open tray</button></div><div className="setting-line"><div><b>Calculator</b><p>Offline arithmetic and percentages.</p></div><button onClick={()=>go('Calculator')}>Calculate</button></div></>:null}
       {settingsTab==='Shortcuts'?<><small>Keyboard shortcuts</small>{[['Ctrl + Alt + Space','Add a task'],['Ctrl + Alt + N','Next track'],['Ctrl + Alt + T','Timer'],['Escape','Collapse island']].map(([k,v])=><div className="setting-line" key={k}><b>{v}</b><code>{k}</code></div>)}</>:null}
       {settingsTab==='System'?<><Updates/><small>Startup</small><div className="setting-line"><div><b>Start with Windows</b><p>Open SayDo when you sign in.</p></div><button aria-label="Start with Windows" role="switch" aria-checked={startup} className={'toggle '+(startup?'enabled':'')} onClick={changeStartup}/></div><small>Resources</small><div className="setting-line"><div><b>RAM usage</b><p>Overall system memory in use.</p></div><span>{stats.ram==null?"…":stats.ram+"%"}</span></div><div className="setting-line"><div><b>Local encryption</b><p>Windows DPAPI protects saved tasks.</p></div><span>Enabled</span></div></>:null}
       {settingsTab==='Account'?<><small>SayDo sync</small><div className="setting-line"><div><b>Android pairing</b><p>{status}</p></div><button onClick={()=>go('Pair Windows')}>{db.topic?'Manage':'Connect phone'}</button></div></>:null}
       </div>
       <div className="settings-footer"><span>Changes save automatically</span><button className="settings-save" onClick={()=>go('Widgets')}>Done</button></div>
     </div>
     </div>
  }
 }
 return <motion.div ref={box} layout className={'island '+(opened?'expanded':(running||message||battery&&!song.title||alertTask?'compact live':song.title?'compact live media-mini':'compact'))+' motion-'+(still?'Still':level)+' view-'+view.replaceAll(' ','-')} transition={still?{duration:0}:{duration:level==='Light'?.13:opened?.29:.20,ease:opened?[.2,.76,.23,1]:[.22,.82,.25,1]}} onMouseEnter={()=>{if(!native&&options.hover!==false)open(true)}} onClick={()=>{if(!opened){clock(Date.now());open(true)}}}>
 {opened&&<header><nav>{icons.map((Icon,i)=><button key={i} aria-label={pages[i]} title={pages[i]} className={view===pages[i]?'active':''} onClick={()=>go(pages[i])}><Icon/></button>)}</nav>{!pages.includes(view)&&<button onClick={()=>go('Widgets')}><ChevronLeft/> Back</button>}<span>{message}</span><button title="Pin" className={pinned?'active':''} onClick={()=>pin(!pinned)}><Pin/></button><button aria-label="Settings" onClick={()=>{searchSettings('');go('Settings')}}><Settings/></button><button aria-label="Close" onClick={()=>{open(false);pin(false)}}><X/></button></header>}
 <motion.div key={opened?view:'collapsed'} className="island-content" initial={{opacity:0,y:opened&&!still?4:0}} animate={{opacity:1,y:0}} transition={{duration:still?0:opened?.16:.11,delay:still?0:opened?.025:.09}}>
 {opened?<>{page()}</>:<div className="mini">{song.title&&!running&&!message&&!alertTask?<>{song.art?<img alt="" src={'data:image/jpeg;base64,'+song.art}/>:<Music/>}<b>{song.title}</b>{song.playing?<div className="equalizer"><i/><i/><i/><i/><i/></div>:<Pause/>}</>:running||message||battery||alertTask?<>{running?<Timer/>:<PanelsTopLeft/>}<b>{message||alertTask?.title||(running?fmt(remain)+' '+(timing.title||''):battery)}</b><small>{hhmm(now)}</small></>:<time>{new Date(now).toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit',hour12:true}).replace(/\u202f/g,' ')}</time>}</div>}
 </motion.div></motion.div>
}
async function boot(){
 db={tasks:{},pending:{},project:'',...await read('state')};prefs=await read('desktop')
 createRoot(document.getElementById('root')!).render(<App/>)
 if(native)requestAnimationFrame(()=>requestAnimationFrame(()=>{if(document.querySelector('.island button,.mini'))invoke('ready')}))
}
boot().catch(()=>document.body.textContent='Cannot read saved SayDo data. No files changed.')
