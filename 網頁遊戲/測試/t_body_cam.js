// 體感整條路（真的載追蹤模型）：把一張人的照片畫在畫布上當鏡頭畫面，往下移＝蹲、繞屁股轉＝往旁邊倒、放大縮小＝靠近或遠離鏡頭。
// 照片要自己準備：pose/pose.jpg（MediaPipe 公開的測試圖 mediapipe-assets/pose.jpg，1000×667，上半身正面），放在和 index.html 同一層。照片是別人的圖，不進版本庫。
// #shot=1：停在往旁邊倒的畫面不收尾，給截圖用。
(async () => {
  const g = window.__game, S = g.S, BD = g.BD, shot = new URLSearchParams(location.hash.slice(1)).get('shot');
  document.getElementById('help').hidden = true; g.reset();
  const raf = () => new Promise(q => requestAnimationFrame(q));
  const img = new Image(); img.src = 'pose/pose.jpg'; await new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error('讀不到 pose/pose.jpg')); });
  const cv = document.createElement('canvas'); cv.width = 640; cv.height = 480; const c = cv.getContext('2d');
  // 照片裡：上半身中心約 (500,400)、屁股中點約在它下面 70 像素。放大 1.25 倍畫在畫布中間
  const P = { dy: 0, th: 0, q: 1, gone: false }, S0 = 1.25, HIP = 70 * S0; let fr = 0;
  const draw = () => { c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#7fb4e0'; c.fillRect(0, 0, 640, 480); fr++; c.fillStyle = fr & 1 ? '#000' : '#fff'; c.fillRect(0, 0, 2, 2);
    if (P.gone) return; c.translate(320, 250 + P.dy); c.scale(P.q, P.q); c.translate(0, HIP); c.rotate(P.th / 57.2958); c.translate(0, -HIP); c.scale(S0, S0); c.drawImage(img, -500, -400); };
  draw(); BD.test = () => cv.captureStream(30);
  let mnX = 1e9, mxX = -1e9;
  const run = async (ms, until) => { const t0 = performance.now(); while (performance.now() - t0 < ms) { draw(); await raf(); mnX = Math.min(mnX, S.x); mxX = Math.max(mxX, S.x); if (until && until()) break; } };
  const st = () => ({ state: S.state, money: S.money, presses: BD.presses, ok: BD.ok, cal: !!BD.cal, hip: BD.hip, sq: BD.sq, rel: +BD.rel.toFixed(3), a: +BD.a.toFixed(2), q: +BD.q.toFixed(3), jx: +BD.jx.toFixed(2), jy: +BD.jy.toFixed(2), x: Math.round(S.x), y: Math.round(S.y), lab: document.getElementById('camt').textContent });
  const out = {}, bad = [], chk = (n, k) => { if (!k) bad.push(n); }, sp = () => Math.hypot(S.vx, S.vy);
  const t0 = performance.now(); g.bodyStart(); await run(60000, () => BD.on); out['0 模型載入'] = { on: BD.on, 秒: +((performance.now() - t0) / 1000).toFixed(1) }; chk('0 開得起來', BD.on);
  if (!BD.on) return JSON.stringify({ bad, out, toast: document.getElementById('toast').textContent }, null, 1);
  await run(4000, () => !!BD.cal); await run(300); out['1 站好'] = { ...st(), 肩寬: BD.cal && +BD.cal.sw.toFixed(3), 基準歪: BD.cal && +BD.cal.ang.toFixed(1) }; chk('1 看到人、校正好', BD.ok && !!BD.cal && S.state === 'idle' && BD.presses === 0);
  const SWPX = (BD.cal ? BD.cal.sw : 0.2) * 480;
  // 站著不動 3 秒：量抖動，搖桿要一直是 0
  { const n0 = BD.n, tA = performance.now(); let a = [], q = [], r = [], mj = 0; const t1 = performance.now(); while (performance.now() - t1 < 3000) { draw(); await raf(); a.push(BD.a); q.push(BD.q); r.push(BD.rel); mj = Math.max(mj, Math.abs(BD.jx), Math.abs(BD.jy)); }
    const sd = v => { const m = v.reduce((x, y) => x + y, 0) / v.length; return Math.sqrt(v.reduce((x, y) => x + (y - m) * (y - m), 0) / v.length); };
    out['2 站著不動 3 秒'] = { 每秒判斷幾格: Math.round((BD.n - n0) / ((performance.now() - tA) / 1000)), 角度抖動: +sd(a).toFixed(3), 肩寬抖動: +sd(q).toFixed(4), 高度抖動: +sd(r).toFixed(4), 搖桿最大: mj, presses: BD.presses }; chk('2 不動時搖桿是 0、沒亂按', mj === 0 && BD.presses === 0); }
  P.dy = 0.5 * SWPX; await run(500); out['3 蹲（往下 0.5 個肩寬）'] = st(); chk('3 蹲＝投幣', S.state === 'play' && S.money === 290 && BD.presses === 1);
  P.dy = 0; await run(700); chk('3b 站起來不動', !BD.sq && sp() < 1);
  let x0 = S.x, y0 = S.y; P.th = -12; await run(900); out['4 畫面裡往左倒 12°（自己的右邊）'] = st(); chk('4 爪子往右', S.x > x0 + 30 && BD.jx > 0.3);
  P.th = 0; await run(800); chk('4b 回正就停', sp() < 1 && BD.jx === 0);
  x0 = S.x; P.th = 12; await run(700); out['5 畫面裡往右倒 12°（自己的左邊）'] = st(); chk('5 爪子往左', S.x < x0 - 30 && BD.jx < -0.3);
  if (shot) return JSON.stringify({ shot: true, st: st() });
  P.th = 0; await run(800);
  x0 = S.x; y0 = S.y; P.q = 1.08; await run(800); out['6 放大 8%（靠近鏡頭）'] = st(); chk('6 爪子往裡面', S.y > y0 + 20 && BD.jy > 0.3 && Math.abs(S.x - x0) < 3);
  P.q = 1; await run(800); chk('6b 回正就停', sp() < 1 && BD.jy === 0);
  y0 = S.y; P.q = 0.93; await run(800); out['7 縮小 7%（遠離鏡頭）'] = st(); chk('7 爪子往外', S.y < y0 - 15 && BD.jy < -0.3);
  P.q = 1; await run(800);
  P.dy = 0.45 * SWPX; await run(400); out['8 蹲'] = st(); chk('8 蹲＝下爪', S.state === 'descend' && BD.presses === 2);
  P.dy = 0; await run(300); chk('8b 站起來、還在下降', S.state === 'descend' && !BD.sq);
  P.dy = 0.45 * SWPX; await run(300); out['9 再蹲'] = { ...st(), second: S.second, d: Math.round(S.d) }; chk('9 再蹲＝二收', S.second && BD.presses === 3);
  P.dy = 0; await run(20000, () => S.state === 'idle'); await run(300); out['10 結束'] = st(); chk('10 回到待機', S.state === 'idle' && BD.presses === 3);
  P.gone = true; await run(900); out['11 人不見'] = st(); chk('11 沒有人就不認', !BD.ok);
  g.bodyStop(); BD.test = null; await raf();
  return JSON.stringify({ bad, out }, null, 1);
})()
