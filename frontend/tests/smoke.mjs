import { chromium } from '@playwright/test'
const browser = await chromium.launch()
try {
 const page = await browser.newPage()
 const external = [], errors = []
 page.on('request', r => { if (!['127.0.0.1','localhost'].includes(new URL(r.url()).hostname)) external.push(r.url()) })
 page.on('pageerror', e => errors.push(String(e)))
 await page.goto('http://127.0.0.1:5173')
 await page.getByRole('status').filter({hasText:'Backend connected'}).waitFor()
 await page.getByRole('button', {name:'Run offline experiment',exact:true}).click()
 await page.getByText('completed', {exact:true}).first().waitFor({timeout:30000})
 await page.getByRole('button', {name:'Model arena',exact:true}).click()
 await page.getByRole('button', {name:'Compare configurations',exact:true}).click()
 await page.getByText('paired_difference', {exact:false}).waitFor()
 if (external.length || errors.length) throw new Error(JSON.stringify({external,errors}))
 console.log('PASS: real offline experiment completed, measured comparison rendered, zero external requests or browser errors')
} finally {await browser.close()}
