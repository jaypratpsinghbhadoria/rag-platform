import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const base = process.env.E2E_BASE_URL || 'http://127.0.0.1:5173';
const outDir = '/tmp/rag_e2e_artifacts';
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 1400, height: 900 } });
const page = await context.newPage();

try {
  // App opens directly (no login)
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  if (await page.locator('button:has-text("Retry")').isVisible().catch(()=>false)) {
    await page.click('button:has-text("Retry")');
    await page.waitForTimeout(1500);
  }
  await page.screenshot({ path: path.join(outDir, 'home.png'), fullPage: true });
  console.log('home_ok');

  // Upload document
  // Already on documents (default). Ensure nav is present.
  await page.waitForSelector('a:has-text("Documents")', { timeout: 15000 });
  await page.click('a:has-text("Documents")');
  await page.waitForTimeout(500);
  const fixture = path.join(outDir, 'policy.txt');
  fs.writeFileSync(fixture, 'PTO Policy\nEmployees receive 15 days of paid time off per year.\nPTO requests must be approved by a manager.\nUnused PTO may carry over up to 5 days.');
  const [chooser] = await Promise.all([
    page.waitForEvent('filechooser'),
    page.locator('input[type="file"]').click(),
  ]);
  await chooser.setFiles(fixture);
  await page.waitForTimeout(2000);
  // wait for indexed status
  let indexed = false;
  for (let i=0;i<25;i++) {
    await page.reload({ waitUntil: 'networkidle' });
    const content = await page.content();
    if (content.toLowerCase().includes('indexed')) { indexed = true; break; }
    await page.waitForTimeout(1000);
  }
  await page.screenshot({ path: path.join(outDir, 'documents.png'), fullPage: true });
  console.log('upload_indexed=' + indexed);

  // Chat
  await page.click('a:has-text("Chat")');
  await page.waitForURL('**/chat');
  await page.fill('textarea', 'How many PTO days do employees get per year?');
  await page.click('button:has-text("Send")');
  await page.waitForTimeout(4000);
  let hasAnswer = false, hasSource = false;
  for (let i=0;i<20;i++) {
    const body = await page.content();
    hasAnswer = body.includes('15');
    hasSource = body.toLowerCase().includes('s1') || body.toLowerCase().includes('source');
    if (hasAnswer && hasSource) break;
    await page.waitForTimeout(1000);
  }
  await page.screenshot({ path: path.join(outDir, 'chat.png'), fullPage: true });
  console.log('chat_has_15=' + hasAnswer);
  console.log('chat_has_source=' + hasSource);

  // Evaluation page
  await page.click('a:has-text("Evaluation")');
  await page.waitForURL('**/evaluation');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(outDir, 'evaluation.png'), fullPage: true });
  console.log('evaluation_page_ok');

} finally {
  await browser.close();
}
