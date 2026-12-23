// 換尺寸的檢查：三台輪流換、不能換的時機、零用錢和戰利品有沒有留著、保夾各台分開記。
(async () => {
  const g = window.__game, S = g.S, out = {}; document.getElementById('help').hidden = true; g.DBG.paused = true; g.reset();
  const raf = n => new Promise(async r => { for (let i = 0; i < n; i++) await new Promise(q => requestAnimationFrame(q)); r(); });
  out.ui = { top: [...document.querySelectorAll('#sizes button')].map(b => b.textContent + (b.classList.contains('on') ? '*' : '')), pick: [...document.querySelectorAll('#pick button')].map(b => b.innerText.replace(/\n/g, '|') + (b.classList.contains('on') ? '*' : '')), title: document.title };
  out.dims = {};
  for (const k of ['L', 'XL', 'M', 'XL', 'L', 'M']) {
    const ok = g.setSize(k); await raf(3);
    const d = g.dims, live = g.balls.filter(b => !b.gone && !b.won);
    out.dims[k] = { ok, size: g.size, n: live.length, r: [...new Set(live.map(b => Math.round(b.r)))].sort((a, b) => a - b).join(','), home: [Math.round(S.x), Math.round(S.y)], X: [Math.round(d.X0), Math.round(d.X1)], Y: [Math.round(d.Y0), Math.round(d.Y1)], won: S.won, money: S.money, tri: g.info().tri, calls: g.info().calls,
      inHole: live.filter(b => b.x < d.HOLE_X && b.y < d.HOLE_Y).length, maxTop: Math.round(Math.max(...live.map(b => b.z + b.r)) - d.ZFL) };
  }
  // 投了幣、正在玩的時候不能換
  g.insertCoin(); const during = g.setSize('L'), sizeDuring = g.size;
  g.aim(0, 0, 0); g.pressGo(); for (let n = 0; n < 240 * 40; n++) { g.tick(1 / 240); if (S.state === 'idle') break; }
  const money1 = S.money, since1 = S.since, won1 = S.won;
  // 夾完可以換；錢和夾到的留著；保夾累計各台分開
  const after = g.setSize('L'), sinceL = S.since; g.insertCoin(); for (let n = 0; n < 240 * 45; n++) { g.tick(1 / 240); if (S.state === 'idle') break; }
  const sinceL2 = S.since; g.setSize('M'); const sinceM2 = S.since; g.setSize('L'); const sinceL3 = S.since;
  out.rules = { during, sizeDuring, after, sizeAfter: g.size, money1, moneyNow: S.money, won1, wonNow: S.won, sinceM: since1, sinceL_first: sinceL, sinceL_afterPlay: sinceL2, sinceM_back: sinceM2, sinceL_back: sinceL3, bag: document.getElementById('bag').children.length };
  await raf(5);
  return JSON.stringify(out, null, 1);
})()
