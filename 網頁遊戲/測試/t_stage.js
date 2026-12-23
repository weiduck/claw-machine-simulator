// 把遊戲停在某個階段截圖。網址後面加 #stage=play|descend|close|lift|home|release|pop&view=0|1|2&size=M|L|XL
(async () => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true;
  const P = new URLSearchParams(location.hash.slice(1)), stage = P.get('stage') || 'idle', view = +(P.get('view') || 0), size = P.get('size');
  g.DBG.paused = true; if (size) g.resetOn(size); g.setView(view);
  const d = g.dims;
  const stop = { descend: () => S.state === 'descend' && S.d > 120, close: () => S.state === 'close' && S.phi < 0.15, lift: () => S.state === 'lift' && S.d < 100 && S.held,
    home: () => S.state === 'home' && S.held && S.x < d.HOLE_X + 40 * d.CS, release: () => S.state === 'release' && S.t > 0.45, pop: () => S.won > 0 && g.balls.some(b => b.gone), play: () => true }[stage];
  let tries = 0, info = null;
  if (stop) for (; tries < 12; tries++) {
    g.reset(); g.insertCoin(); S.strong = true; const live = g.balls.filter(b => !b.won && !b.gone);
    let i = live.findIndex(b => b.x > d.HOLE_X + 100 && b.x < d.X1 - 50 && b.y > d.Y0 + 40 && b.y < d.Y1 - 90); if (i < 0) i = 0;
    info = g.aim(i, 0, 0); if (stage === 'play') { g.IN.x = 0; break; } g.pressGo(); let ok = false;
    for (let n = 0; n < 240 * 20; n++) { g.tick(1 / 240); if (stop()) { ok = true; break; } if (S.state === 'idle') break; }
    if (ok) { if (stage === 'pop') for (let n = 0; n < 240 * 0.75; n++) g.tick(1 / 240); break; }
  }
  for (let k = 0; k < 60; k++) await new Promise(r => requestAnimationFrame(r));
  return JSON.stringify({ size: g.size, stage, tries, info, state: S.state, d: Math.round(S.d), held: S.held && S.held.t, won: S.won, tri: g.info() });
})()
