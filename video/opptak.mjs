// Tar opp index.html i sanntid med Chrome DevTools-screencast:
//   node opptak.mjs <videomappe> <ut.mp4> [maks-sekunder]
// Hver frame lagres med tidsstempel, og ffmpeg setter dem sammen til 30 fps.
// (Playwrights egen videoopptaker trenger en ffmpeg-build som ikke virket her.)
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const [mappe, ut, maks] = process.argv.slice(2);
const frames = path.join(mappe, 'raa');
fs.rmSync(frames, { recursive: true, force: true });
fs.mkdirSync(frames, { recursive: true });

const browser = await chromium.launch({ executablePath: process.env.CHR, headless: process.env.SYNLIG !== '1', args: ['--window-size=1280,1000', '--window-position=0,0'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
await page.goto('file://' + path.resolve(mappe, 'index.html'));
await page.waitForFunction(() => typeof window.startVideo === 'function');
await page.waitForTimeout(1500); // bildene lastes

const cdp = await page.context().newCDPSession(page);
const liste = [];
let start = null;
cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
  const t = metadata.timestamp;
  if (start === null) start = t;
  const fil = `f${String(liste.length).padStart(6, '0')}.jpg`;
  fs.writeFileSync(path.join(frames, fil), Buffer.from(data, 'base64'));
  liste.push({ fil, t: t - start });
  cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
});
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 1280, maxHeight: 720, everyNthFrame: 1 });
await page.waitForTimeout(300);
const t0 = Date.now();
const total = await page.evaluate(() => window.startVideo());
const lengde = maks ? Math.min(Number(maks), total) : total;
console.log(`tar opp ${lengde.toFixed(1)} s ...`);
await page.waitForTimeout(lengde * 1000 + 600);
await cdp.send('Page.stopScreencast');
await browser.close();

// Frame-forsinkelse: når startVideo ble kalt, målt i screencast-tid.
const forsinkelse = 0.3; // vi ventet 300 ms før start
const varighet = (Date.now() - t0) / 1000;
let concat = '';
for (let i = 0; i < liste.length; i++) {
  const neste = i + 1 < liste.length ? liste[i + 1].t : liste[i].t + 0.5;
  concat += `file '${liste[i].fil}'\nduration ${Math.max(0.001, neste - liste[i].t).toFixed(4)}\n`;
}
concat += `file '${liste[liste.length - 1].fil}'\n`;
fs.writeFileSync(path.join(frames, 'liste.txt'), concat);
execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(frames, 'liste.txt'),
  '-ss', String(forsinkelse), '-t', String(lengde), '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:0:color=0x07140e,fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', ut]);
console.log(`${liste.length} frames, ${varighet.toFixed(1)} s -> ${ut}`);
