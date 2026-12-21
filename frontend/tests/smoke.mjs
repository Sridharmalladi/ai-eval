import { chromium } from '@playwright/test'
const browser = await chromium.launch()
try {
  const page = await browser.newPage()
  const external = []
  page.on('request', r => { if (!['127.0.0.1', 'localhost'].includes(new URL(r.url()).hostname)) external.push(r.url()) })
  await page.goto('http://127.0.0.1:5173')
  await page.getByRole('heading', { name: 'AgentCrash', exact: true }).waitFor()
  await page.getByRole('status').filter({ hasText: 'Backend connected' }).waitFor()
  if (external.length) throw new Error(`External requests: ${external}`)
  console.log('PASS: shell opens, local API connects, zero external browser requests')
} finally { await browser.close() }
