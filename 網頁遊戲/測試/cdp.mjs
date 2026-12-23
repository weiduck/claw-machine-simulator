// 用無畫面的 Chrome 開一個網址，跑一段 JS（可回傳 Promise），可選截圖。
// 用法：node cdp.mjs <url> <js檔或-> [截圖.png] [寬] [高]
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const [url, jsFile, shot, W = '1280', H = '720'] = process.argv.slice(2);
const js = jsFile && jsFile !== '-' ? readFileSync(jsFile, 'utf8') : 'null';
const prof = mkdtempSync(join(tmpdir(), 'f17q-chrome-'));
const port = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
  '--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, `--window-size=${W},${H}`,
  '--no-first-run', '--no-default-browser-check', '--mute-audio', '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', 'about:blank',
], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let code = 0;
try {
  let tabs;
  for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (tabs.length) break; } catch { } await sleep(200); }
  const tab = tabs.find(t => t.type === 'page');
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0; const pend = new Map(); const logs = [];
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
    else if (m.method === 'Runtime.consoleAPICalled') logs.push('[console.' + m.params.type + '] ' + m.params.args.map(a => a.value ?? a.description ?? '').join(' '));
    else if (m.method === 'Runtime.exceptionThrown') logs.push('[exception] ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    else if (m.method === 'Network.loadingFailed') logs.push('[net fail] ' + m.params.errorText);
  };
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Runtime.enable'); await send('Page.enable'); await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  for (let i = 0; i < 100; i++) {
    const r = await send('Runtime.evaluate', { expression: "!!window.__game||/載入失敗/.test(document.getElementById('load')?.textContent||'')", returnByValue: true });
    if (r.result?.result?.value) break; await sleep(200);
  }
  const r = await send('Runtime.evaluate', { expression: js, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) { console.log('EVAL ERROR:', r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text); code = 2; }
  else console.log(typeof r.result?.result?.value === 'string' ? r.result.result.value : JSON.stringify(r.result?.result?.value));
  if (shot) { await sleep(300); const s = await send('Page.captureScreenshot', { format: 'jpeg', quality: 82 }); writeFileSync(shot, Buffer.from(s.result.data, 'base64')); console.log('shot', shot); }
  if (logs.length) console.log(logs.slice(0, 20).join('\n'));
  ws.close();
} catch (e) { console.log('DRIVER ERROR', e); code = 1; }
chrome.kill('SIGKILL'); await sleep(300);
try { rmSync(prof, { recursive: true, force: true }); } catch { }
process.exit(code);
