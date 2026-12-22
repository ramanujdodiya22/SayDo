import {chromium} from '@playwright/test'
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
 for(let i=0;i<12;i++){await page.keyboard.press('Escape');await page.waitForTimeout(55);await page.locator('.island').evaluate(e=>e.click());await page.waitForTimeout(65)}
 await page.waitForTimeout(500)
 if(await page.locator('.card').count()!==4||errors.length)throw Error(errors.join(';')||'cards')
 console.log('Persistence, task completion, focus, navigation and 12 animation reversals passed')
} finally{await browser.close();server.httpServer.close()}
