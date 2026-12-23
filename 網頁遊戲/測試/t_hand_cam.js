// 體感整條路（真的載 MediaPipe 手部模型）：把手的照片畫在畫布上當成鏡頭畫面，看認不認得出張開／握拳、位置對不對、握拳會不會投幣和下爪。
// 要連網路（抓函式庫和模型）。照片放在網頁同一層的 hands/（只供本機測試，不放進專案）：fist.jpg、left_hands.jpg、thumb_up.jpg、pointing_up.jpg、victory.jpg。
// 網址可加 #shot=1：停在「張開手移動中」的畫面給截圖用。
(async () => {
  const g = window.__game, S = g.S, HD = g.HD, hp = new URLSearchParams(location.hash.slice(1));
  document.getElementById('help').hidden = true; g.reset();
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const load = n => new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => no(new Error('讀不到 ' + n)); im.src = 'hands/' + n; });
  const IM = {}; for (const n of ['fist', 'left_hands', 'thumb_up', 'pointing_up', 'victory']) IM[n] = await load(n + '.jpg');
  const cv = document.createElement('canvas'); cv.width = 640; cv.height = 480; const c = cv.getContext('2d');
  // 現在鏡頭前是什麼：name＝哪張照片（null＝沒有手），cx、cy＝手的中心在畫面的哪裡（比例），h＝照片畫多高（像素）
  let cur = { name: null, cx: 0.5, cy: 0.5, h: 300 }, tick = 0;
  const paint = () => { c.fillStyle = (tick++ & 1) ? '#b9b6ae' : '#b8b5ad'; c.fillRect(0, 0, 640, 480);   // 背景每格差一點點，確保每格都是新畫面
    if (!cur.name) return; const im = IM[cur.name], sw = cur.name === 'left_hands' ? 360 : im.width, k = cur.h / im.height;
    c.drawImage(im, 0, 0, sw, im.height, cur.cx * 640 - sw * k / 2, cur.cy * 480 - cur.h / 2, sw * k, cur.h); };
  paint(); const iv = setInterval(paint, 33);
  HD.test = () => cv.captureStream(30);
  const t0 = performance.now(); g.handStart();
  for (let i = 0; i < 900 && !HD.on && (HD.busy || i < 5); i++) await sleep(100);
  const out = { 開起來: HD.on, 等了秒: +((performance.now() - t0) / 1000).toFixed(1), 提示: document.getElementById('toast').textContent }, bad = [], chk = (n, ok) => { if (!ok) bad.push(n); };
  if (!HD.on) { clearInterval(iv); return JSON.stringify({ bad: ['開不起來'], out }, null, 1); }
  const st = () => ({ state: S.state, money: S.money, presses: HD.presses, ok: HD.ok, fist: HD.fist, curl: +HD.curl.toFixed(2), u: +HD.u.toFixed(2), v: +HD.v.toFixed(2), x: Math.round(S.x), y: Math.round(S.y), n: HD.n, lab: document.getElementById('camt').textContent });
  const show = async (name, cx, cy, ms, h) => { cur = { name, cx, cy, h: h || 300 }; await sleep(ms); return st(); };
  const d = g.dims;
  out['沒有手'] = await show(null, 0.5, 0.5, 700); chk('沒有手時不會亂認', !HD.ok);
  const n0 = HD.n; await sleep(1000); out['每秒判斷幾格'] = HD.n - n0;
  out['張開（中間）'] = await show('left_hands', 0.5, 0.5, 900); chk('認得張開的手', HD.ok && !HD.fist && HD.curl > 1.5 && S.state === 'idle');
  out['握拳（中間）'] = await show('fist', 0.5, 0.5, 700); chk('認得握拳、握拳＝投幣', HD.fist && HD.curl < 1.15 && S.state === 'play' && S.money === 290);
  // 照片畫在鏡頭畫面的左邊（鏡子裡是右邊）偏上：爪子要往右、往裡面
  out['張開（鏡頭畫面左上）'] = await show('left_hands', 0.32, 0.36, 3200); chk('鏡射：手在鏡頭左邊＝爪子往右', HD.u > 0.6); chk('手往上＝往裡面', HD.v > 0.6);
  { const tx = d.X0 + HD.u * (d.X1 - d.X0), ty = d.Y0 + HD.v * (d.Y1 - d.Y0); out['爪子離目標 mm'] = [Math.round(S.x - tx), Math.round(S.y - ty)]; chk('爪子跟到', Math.abs(S.x - tx) < 8 && Math.abs(S.y - ty) < 8); }
  if (hp.get('shot')) { await sleep(300); clearInterval(iv); return JSON.stringify({ bad, out }, null, 1); }
  // 手不動時爪子會不會抖：看 1.5 秒內 u、v 的範圍和爪子有沒有再動
  { let u0 = 9, u1 = -9, v0 = 9, v1 = -9, mv = 0; for (let i = 0; i < 30; i++) { await sleep(50); u0 = Math.min(u0, HD.u); u1 = Math.max(u1, HD.u); v0 = Math.min(v0, HD.v); v1 = Math.max(v1, HD.v); mv = Math.max(mv, Math.hypot(S.vx, S.vy)); }
    out['手不動時'] = { u範圍: +(u1 - u0).toFixed(4), v範圍: +(v1 - v0).toFixed(4), 爪子最快: +mv.toFixed(1) }; chk('手不動爪子不抖', mv < 1); }
  out['張開（鏡頭畫面右下）'] = await show('left_hands', 0.66, 0.62, 3200); chk('另一邊', HD.u < 0.4 && HD.v < 0.4);
  out['握拳下爪'] = await show('fist', 0.66, 0.62, 500); chk('握拳＝下爪', S.state === 'descend');
  out['下降中張開'] = await show('left_hands', 0.66, 0.62, 350);
  out['再握拳'] = { ...(await show('fist', 0.66, 0.62, 400)), second: S.second }; chk('再握拳＝二收', S.second);
  for (let i = 0; i < 200 && S.state !== 'idle'; i++) await sleep(100);
  out['結束'] = st(); chk('回到待機', S.state === 'idle' && S.money === 290);
  // 其他手勢：比讚（四指收著，算握拳）、比一和比 YA（有手指伸直，不算）；再量小一點的手（離鏡頭遠）
  cur = { name: 'left_hands', cx: 0.5, cy: 0.5, h: 300 }; await sleep(500);
  const m0 = S.money, p0 = HD.presses;
  for (const n of ['thumb_up', 'pointing_up', 'victory']) { const a = await show(n, 0.5, 0.5, 800); out['手勢 ' + n] = { ok: a.ok, fist: a.fist, curl: a.curl, presses: a.presses - p0 }; await show('left_hands', 0.5, 0.5, 500); }
  chk('比讚算握拳', out['手勢 thumb_up'].presses === 1); chk('比一、比 YA 不算', out['手勢 victory'].presses === 1 && !out['手勢 pointing_up'].fist && !out['手勢 victory'].fist);
  out['其他手勢之後'] = { state: S.state, 花掉: m0 - S.money };
  for (const h of [200, 130, 90]) { const a = await show('left_hands', 0.5, 0.5, 700, h), b = await show('fist', 0.5, 0.5, 700, h); out['手的高度 ' + h + ' 像素'] = { 張開: [a.ok, a.curl], 握拳: [b.ok, b.fist, b.curl] }; await show('left_hands', 0.5, 0.5, 400, 300); }
  g.handStop(); clearInterval(iv);
  return JSON.stringify({ bad, out }, null, 1);
})()
