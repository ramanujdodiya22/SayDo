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
 await page.getByText('Add a task…').click()
 await page.locator('[name=title]').fill('Check proposal')
 await page.getByText('Save',{exact:true}).click()
 await page.waitForSelector('.check')
 await page.reload()
 await page.getByText('Check proposal').waitFor({timeout:5000})
 await page.locator('.check').click()
 await page.getByText('Completed',{exact:true}).click()
 await page.getByText('Check proposal').waitFor()
 await page.getByText('Start',{exact:true}).click()
 await page.getByText('Pause',{exact:true}).click()
 for(const name of ['Home','Tray','Tools','Widgets','Settings','Widgets'])await page.locator('header').getByLabel(name,{exact:true}).click()
 await page.getByRole('button',{name:'Pair phone',exact:true}).click()
 await page.locator('input[name=code]').fill('invalid')
 await page.getByText('Pair and sync',{exact:true}).click()
 await page.getByText('Invalid invite',{exact:true}).waitFor({timeout:3000})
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
 if(await page.locator('.card').count()!==4||errors.length)throw Error(errors.join(';')||'cards')
 console.log('Persistence, task completion, focus, navigation and 12 animation reversals passed')
} finally{await browser.close();server.httpServer.close()}

