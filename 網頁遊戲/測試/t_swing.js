// 甩爪＋二收：獎品放在爪子平常到不了的右牆邊。爪子全速撞到右邊行程底（開始晃）→ 等一下 → 下爪 → 降到快到底時二收。
// 比較「有二收」和「不二收」各種等待時間下夾不夾得到。網址後面加 #size=L 或 #size=XL 換尺寸。
(() => {
  const g = window.__game, S = g.S, IN = g.IN; document.getElementById('help').hidden = true; g.DBG.paused = true;
  const size = new URLSearchParams(location.hash.slice(1)).get('size');
  if (size) g.resetOn(size); else g.reset();
  const d = g.dims, CS = d.CS, H = 1 / 240;
  function one(wait, second, off) {
    g.reset(); g.insertCoin(); if (S.state !== 'play') return null;
    const live = g.balls.filter(b => !b.gone && !b.won), b = live[0], ym = (d.Y0 + d.Y1) / 2;
    // 其他球全部搬到後面排好，目標球放右牆邊
    live.slice(1).forEach((o, i) => { o.x = d.X0 + 20 + (i % 4) * 2.2 * o.r; o.y = d.WY1 - o.r - 2 - Math.floor(i / 4) * 2.2 * o.r; o.z = d.ZFL + o.r; o.vx = o.vy = o.vz = 0; });
    b.x = Math.min(d.X1 + off * CS, d.WX - b.r - 1); b.y = ym; b.z = d.ZFL + b.r; b.vx = b.vy = b.vz = 0;
    const miss = b.x - d.X1;
    S.x = d.X1 - 260; S.y = ym; S.vx = S.vy = 0; S.thx = S.thy = S.wx = S.wy = 0;
    IN.x = 1; let n = 0; while (S.x < d.X1 - 0.01 && n++ < 2400) g.tick(H);
    for (let i = 0; i < Math.round(wait * 240); i++) g.tick(H);   // 繼續頂著右邊
    IN.x = 0; S.strong = false;
    const dClosed = g.dmaxAt(0); g.pressGo();
    const dOpen = g.dmaxAt(d.OPEN); let cap = null, pressed = false, tip = 0, maxTip = 0, prev = -1e9, off0 = null; n = 0;
    for (; n < 240 * 40; n++) {
      g.tick(H);
      if (S.state === 'descend') maxTip = Math.max(maxTip, g.tipX()[0] - S.x);
      const tx = g.tipX()[0] - S.x;
      if (second && !pressed && S.state === 'descend' && S.t > 0.11 && S.d >= dClosed - 20 * CS && (tx < prev || S.d >= dOpen - 3)) { g.pressGo(); pressed = true; tip = tx; }
      prev = tx;
      if (!second && S.state === 'close' && !pressed) { pressed = true; tip = g.tipX()[0] - S.x; }
      if (S.state === 'close' && off0 === null) off0 = b.off0;
      if (S.state === 'lift' && cap === null) cap = S.held === b;
      if (S.state === 'idle' || (S.state === 'play' && n > 10)) break;
    }
    return { cap, tip: Math.round(tip), maxTip: Math.round(maxTip), miss: Math.round(miss), q: cap ? S.grabQ : 0, off0: Math.round(off0) };
  }
  const out = {};
  for (const off of [40, 55]) for (const second of [true, false]) {
    let c = 0, k = 0, tips = [], qs = [], mx = 0, miss = 0;
    for (let w = 0; w <= 1.6; w += 0.08) { const r = one(w, second, off); if (!r) continue; k++; tips.push(r.tip); mx = Math.max(mx, r.maxTip); miss = r.miss; qs.push(r.q); if (r.cap) c++; }
    out['牆邊偏 ' + off + '×倍率｜' + (second ? '有二收' : '不二收')] = '夾到 ' + c + '/' + k + '｜球心超出行程 ' + miss + ' mm｜收爪瞬間爪心偏移 ' + Math.min(...tips) + '～' + Math.max(...tips) + ' mm｜下降中最大偏移 ' + mx + '｜夾力（0～1，越準越高）平均 ' + (qs.reduce((a, b) => a + b, 0) / k).toFixed(2) + '、最高 ' + Math.max(...qs).toFixed(2) + '、達 0.5 以上 ' + qs.filter(q => q >= 0.5).length + '/' + k;
  }
  IN.x = 0; g.reset();
  return JSON.stringify({ size: g.size, CS, out }, null, 1);
})()
