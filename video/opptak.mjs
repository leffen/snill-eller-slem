// Tar opp index.html i sanntid med Playwright: node opptak.mjs <videomappe> <ut.webm>
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
const [mappe, ut] = process.argv.slice(2);
const browser = await chromium.launch({ executablePath: process.env.CHR });
const t0 = Date.now();
const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: path.join(mappe, 'raa'), size: { width: 1280, height: 720 } } });
const page = await ctx.newPage();
await page.goto('file://' + path.resolve(mappe, 'index.html'));
await page.waitForFunction(() => typeof window.startVideo === 'function');
await page.waitForTimeout(1500); // bildene lastes
const start = (Date.now() - t0) / 1000;
const total = await page.evaluate(() => window.startVideo());
console.log(`start ${start.toFixed(2)} s, lengde ${total.toFixed(1)} s`);
await page.waitForTimeout(total * 1000 + 800);
const video = page.video();
await ctx.close();
await browser.close();
fs.copyFileSync(await video.path(), ut);
fs.writeFileSync(ut + '.start', String(start));
