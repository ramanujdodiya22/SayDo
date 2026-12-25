import {chromium} from '@playwright/test'
import './lyric-test.mjs'
import {preview} from 'vite'
const server=await preview({preview:{port:4173}})
const browser=await chromium.launch({channel:'msedge'})
try{
 const page=await browser.newPage({viewport:{width:1280,height:600}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',m=>{if(m.type()==='error')console.log(m.text())})
 await page.goto('http://localhost:4173')
 await page.waitForSelector('.cards',{timeout:8000})
 await page.waitForTimeout(400)
 await page.locator('.island').screenshot({path:'SayDo.png'})
 for(const [pageName,file] of [['Home','Music'],['Tray','Clipboard'],['Tools','Tools'],['Settings','Settings']]){
  await page.locator('header').getByLabel(pageName,{exact:true}).click()
  await page.waitForTimeout(350)
  await page.locator('.island').screenshot({path:'SayDo-'+file+'.png'})
 }
 await page.locator('header').getByLabel('Widgets',{exact:true}).click()
 await page.getByLabel('Tools',{exact:true}).click()
 await page.getByText('Calculator',{exact:true}).click()
 await page.getByLabel('Expression').fill('40 + 2')
 await page.getByLabel('Expression').press('Enter')
 await page.getByText('40 + 2 = 42',{exact:true}).waitFor({timeout:4000})
 await page.getByLabel('Library',{exact:true}).click()
 await page.getByText('+ New note').click()
 await page.getByPlaceholder('Title',{exact:true}).fill('Travel plans')
 await page.getByPlaceholder('Write a note').fill('Offline draft')
 await page.getByText('Save',{exact:true}).click()
 await page.reload()
 await page.getByLabel('Library',{exact:true}).click()
 await page.locator('article').filter({hasText:'Offline draft'}).waitFor({timeout:5000})
 await page.getByRole('button',{name:/Bookmarks/}).click()
 await page.getByText('+ New bookmark').click()
 await page.getByPlaceholder('https://').fill('https://example.org/')
 await page.getByText('Save',{exact:true}).click()
 await page.getByText('Open link',{exact:true}).waitFor()
 await page.locator('.island').screenshot({path:'SayDo-Library.png'})
 await page.locator('input[type=file]').setInputFiles({name:'test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({app:'saydo',tasks:[],notes:{notes:[{id:'a',title:'Preview only',url:'https://example.com/'}]}}))})
 await page.getByText('Close preview').waitFor({timeout:4000})
 if(await page.getByText('Edit',{exact:true}).count())throw Error('Writable backup')
 await page.getByText('Close preview').click()
 await page.getByLabel('Widgets',{exact:true}).click()
 await page.getByText('Add a task…').click()
 await page.locator('[name=title]').fill('Check proposal')
 await page.getByText('Save',{exact:true}).click()
 await page.waitForSelector('.check')
 await page.reload()
 await page.getByText('Check proposal').waitFor({timeout:5000})
 await page.locator('[title="Focus for 25 minutes"]').click()
 await page.locator('.mini').filter({hasText:'Check proposal'}).waitFor({timeout:4000})
 await page.locator('.compact').evaluate(e=>e.click())
 await page.getByLabel('Reset timer').click()
 await page.locator('.check').click()
 await page.getByText('Completed',{exact:true}).click()
 await page.getByText('Check proposal').waitFor()
 await page.getByText('Start',{exact:true}).click()
 await page.getByText('Pause',{exact:true}).click()
 for(const name of ['Home','Tray','Tools','Widgets','Settings','Widgets'])await page.locator('header').getByLabel(name,{exact:true}).click()
 await page.getByRole('button',{name:'Connect phone',exact:true}).click()
 await page.locator('input[name=code]').fill('invalid')
 await page.locator('.phone input[type=checkbox]').check()
 await page.getByText('Pair and sync',{exact:true}).click()
 await page.getByText('Invalid invite',{exact:true}).waitFor({timeout:3000})
 const invite='SAYDO1:mine:sd'+'a'.repeat(30)+':'+'A'.repeat(43)+':QQ:-:QQ'
 await page.locator('input[name=code]').fill(invite)
 await page.getByText('Pair and sync',{exact:true}).click()
 await page.getByText('Sync now',{exact:true}).waitFor()
 await page.getByText('Reconnect phone',{exact:true}).click()
 await page.getByText('Cancel',{exact:true}).click()
 await page.getByText('Disconnect',{exact:true}).click()
 await page.getByText('Confirm disconnect',{exact:true}).click()
 await page.locator('input[name=code]').waitFor()
 const offline=await page.evaluate(()=>JSON.parse(localStorage.getItem('state')))
 if(offline.key||offline.topic||!Object.values(offline.tasks).some(t=>t.title==='Check proposal'))throw Error('Disconnect did not preserve local tasks')
 await page.getByLabel('Settings',{exact:true}).click()
 await page.getByLabel('Search settings').fill('updates')
 await page.locator('.settings-sidebar button').filter({hasText:'System'}).click()
 await page.getByText('Check for updates',{exact:true}).waitFor()
 await page.locator('.settings-sidebar button').filter({hasText:'Behavior'}).click()
 const drops=page.getByRole('switch',{name:'Accept dropped files'})
 await drops.click()
 if(await drops.getAttribute('aria-checked')!=='false')throw Error('Drop preference')
 await drops.click()
 await page.getByText('Done',{exact:true}).click()
 await page.getByLabel('Tray',{exact:true}).click()
 for(const width of [720,1280]){
  await page.setViewportSize({width,height:600})
  await page.waitForTimeout(450)
  if(!await page.evaluate(()=>{
   const rect=s=>document.querySelector(s).getBoundingClientRect()
   return rect('header').bottom<=rect('.tray-head').top+1&&rect('header [title=Pin]').right<=rect('header [aria-label=Close]').left
  }))throw Error('Tray overlap')
 }
 await page.locator('header [title=Pin]').click()
 await page.getByLabel('Close',{exact:true}).click()
 await page.waitForTimeout(450)
 if(await page.locator('.compact').count()!==1)throw Error('Close failed')
 await page.locator('.compact').evaluate(e=>e.click())
 await page.getByLabel('Widgets',{exact:true}).click()
 for(let i=0;i<12;i++){await page.keyboard.press('Escape');await page.waitForTimeout(55);await page.locator('.island').evaluate(e=>e.click());await page.waitForTimeout(65)}
 await page.waitForTimeout(500)
 // Exercise the real React screens against an isolated Windows bridge fixture.
 const mock=await browser.newPage({viewport:{width:1130,height:520}})
 mock.setDefaultTimeout(6500)
 mock.on('pageerror',e=>errors.push(e.message))
 await mock.addInitScript(()=>{
  window.ops=[]
  const handlers={}
  let seq=0
  window.__TAURI_INTERNALS__={
   metadata:{currentWindow:{label:'main'},currentWebview:{label:'main'}},
   transformCallback(fn){handlers[++seq]=fn;return seq},
   unregisterCallback(){},
   invoke:async(cmd,p={})=>{
    if(cmd==='storage')return '{}'
    if(cmd==='media')return {title:'Sunrise',artist:'North',id:'North1',end:120,pos:5,playing:false}
    if(cmd==='http')return JSON.stringify([{trackName:'Sunrise',artistName:'North',duration:120,syncedLyrics:'[00:01.00]Light on the horizon\n[00:05.00]Let the morning in\n[00:10.00]Take the long way home'}])
    if(cmd==='seek')window.ops.push(p.seconds)
    if(cmd==='updates')return {current:3,number:4,run:10,artifact:20}
    if(cmd==='system'){
     window.ops.push(p.op)
     if(p.op==='stats')return '{"cpu":24,"ram":52}'
     return ''
    }
    if(cmd==='plugin:event|listen')return seq
    return null
   }
  }
 })
 await mock.goto('http://localhost:4173')
 await mock.locator('.compact').click()
 await mock.getByText('CPU 24%').waitFor()
 await mock.getByLabel('Home',{exact:true}).click()
 await mock.locator('.lyric-rail .current').filter({hasText:'Let the morning in'}).waitFor()
 await mock.waitForTimeout(650)
 const geometry=await mock.evaluate(()=>{
  const rect=s=>document.querySelector(s).getBoundingClientRect()
  const panel=rect('.island')
  return [panel.width,panel.height,rect('.media-right').left-panel.left,rect('.cover').top-panel.top]
 })
 console.log('Music geometry',geometry)
 if(geometry.some((v,i)=>Math.abs(v-[940,238,596,45][i])>3))throw Error('Music layout changed')
 await mock.locator('.island').screenshot({path:'SayDo-Lyrics.png'})
 await mock.locator('.lyric-rail .current').click()
 for(const name of ['Previous','Play or pause','Next'])await mock.getByLabel(name,{exact:true}).click()
 if(!await mock.evaluate(()=>[5,'prev','play','next'].every(key=>window.ops.includes(key))))throw Error('Media actions')
 await mock.getByLabel('Settings',{exact:true}).click()
 await mock.locator('.settings-sidebar button').filter({hasText:'System'}).click()
 await mock.getByText('Check for updates',{exact:true}).click()
 await mock.getByText('Download setup',{exact:true}).click()
 if(!await mock.evaluate(()=>window.ops.includes('download')))throw Error('Download action')
 await mock.close()
 const frames=await page.evaluate(async()=>{
  const samples=[]
  for(let i=0;i<45;i++)samples.push(await new Promise(resolve=>requestAnimationFrame(resolve)))
  return Math.round(44000/(samples.at(-1)-samples[0]))
 })
 console.log('Browser frame sampling Hz',frames)
 if(await page.locator('.card').count()!==4||errors.length)throw Error(errors.join(';')||'cards')
 console.log('Persistence, task completion, focus, navigation and 12 animation reversals passed')
} finally{await browser.close();server.httpServer.close()}

