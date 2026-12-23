// 二收：爪子對準一顆在檯面上的獎品，下降到「比收爪後的最低點高 Δ」時再按一次，看夾不夾得到。
// 網址後面加 #size=L 或 #size=XL 換尺寸。Δ 是標準台的 mm，其他尺寸乘爪子倍率。
(() => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true; g.DBG.paused = true;
  const size = new URLSearchParams(location.hash.slice(1)).get('size');
  if (size) g.resetOn(size); else g.reset();
  const d = g.dims, CS = d.CS, N = 12, out = {}, bad = [];
  let winMs = null;
  function one(delta) {
    g.reset(); g.insertCoin(); if (S.state !== 'play') return { err: S.state };
    const live = g.balls.filter(b => !b.gone && !b.won);
    // 挑一顆爪子到得了、平放在檯面上、旁邊沒有擠著別顆的
    const ok = live.map((b, i) => [b, i]).filter(([b]) => b.x > d.X0 && b.x < d.X1 && b.y > d.Y0 && b.y < d.Y1 && Math.abs(b.z - d.ZFL - b.r) < 3
      && live.every(o => o === b || Math.hypot(o.x - b.x, o.y - b.y) > b.r + o.r + 50 * CS));
    if (!ok.length) return { skip: 1 };
    const [b, i] = ok[Math.floor(Math.random() * ok.length)]; g.aim(i, 0, 0);
    const dClosed = g.dmaxAt(0), dOpen = g.dmaxAt(d.OPEN), target = dClosed - delta * CS, w0 = S.won;
    g.pressGo(); let n = 0, pressed = false, cap = null, vmax = 0, dAt = 0;
    for (; n < 240 * 40; n++) {
      g.tick(1 / 240);
      if (!pressed && S.state === 'descend' && S.t > 0.11 && S.d >= target) { g.pressGo(); pressed = true; dAt = S.d; }
      if (S.state === 'close' || S.state === 'lift') for (const o of g.balls) if (!o.gone && !o.held && o.kc) vmax = Math.max(vmax, Math.hypot(o.vx, o.vy, o.vz));   // 被爪片碰到的球有沒有被擠飛
      if (S.state === 'lift' && cap === null) cap = S.held === b ? 'same' : S.held ? 'other' : 'none';
      if (S.state === 'idle' || (S.state === 'play' && n > 10)) break;
    }
    const left = g.balls.filter(o => !o.gone);
    const oob = left.filter(o => !isFinite(o.x) || Math.abs(o.x) > d.WX + 5 || o.y < 0 || o.y > d.WY1 + 5 || o.z < d.ZFL - 400 || o.z > d.ZFL + 800).length;
    return { cap, second: S.second, pressed, early: S.early, vmax: Math.round(vmax), won: S.won - w0, oob, stuck: n >= 240 * 40, win: [Math.round(dOpen - dClosed), Math.round(dClosed - dAt), Math.round(dOpen)] };
  }
  for (const delta of [-20, -8, 0, 8, 16, 24, 32, 40, 55, 75, 100]) {
    let c = 0, e = 0, k = 0, vm = 0, freeWin = 0, sec = 0, hs = 0;
    for (let t = 0; t < N * 3 && k < N; t++) {
      const r = one(delta); if (r.skip) continue; k++;
      if (r.err || r.stuck || r.oob) bad.push({ delta, r });
      if (r.cap === 'same') c++; if (r.early) e++; if (r.second) sec++; vm = Math.max(vm, r.vmax); if (r.won && r.cap === 'none') freeWin++;
      if (winMs === null && r.win) winMs = [r.win[0], r.win[2]]; if (r.second) hs += r.win[1];
    }
    out[delta] = '夾到 ' + c + '/' + k + '｜有二收 ' + sec + '｜實際高出 ' + (sec ? Math.round(hs / sec) : '-') + ' mm｜提示收太高 ' + e + '｜被爪片擠開的最快球速 ' + vm + '｜沒夾卻進洞 ' + freeWin;
  }
  g.reset();
  return JSON.stringify({ size: g.size, CS, '爪片開合的高度差、張開時能降多深 mm': winMs, VDOWN: d.VDOWN, out, bad }, null, 1);
})()
