import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const base = process.env.E2E_BASE_URL || 'http://127.0.0.1:4173';
const outDir = '/tmp/rag_e2e_artifacts';
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 1400, height: 900 } });
const page = await context.newPage();

try {
  // Login
  await page.goto(base + '/login', { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', 'admin@example.com');
  await page.fill('input[type="password"]', 'changeme123');
  await page.click('button:has-text("Sign in")');
  await page.waitForURL('**/');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(outDir, 'dashboard.png'), fullPage: true });
  console.log('login_ok');

  // Upload document
  await page.click('a:has-text("Documents")');
  await page.waitForURL('**/documents');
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
  for (let i=0;i<20;i++) {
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
  // wait for answer
  for (let i=0;i<20;i++) {
    const body = await page.content();
    if (body.includes('15') && body.toLowerCase().includes('source')) break;
    await page.waitForTimeout(1000);
  }
  const bodyText = await page.content();
  const hasAnswer = bodyText.includes('15');
  const hasSource = bodyText.toLowerCase().includes('s1') || bodyText.toLowerCase().includes('source');
  await page.screenshot({ path: path.join(outDir, 'chat.png'), fullPage: true });
  console.log('chat_has_15=' + hasAnswer);
  console.log('chat_has_source=' + hasSource);

  // Evaluation page
  await page.click('a:has-text("Evaluation")');
  await page.waitForURL('**/evaluation');
  await page.screenshot({ path: path.join(outDir, 'evaluation.png'), fullPage: true });
  console.log('evaluation_page_ok');

} finally {
  await browser.close();
}
