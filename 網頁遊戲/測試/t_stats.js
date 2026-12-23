(() => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true;
  const rows = [];
  function runOne(off) {
    g.reset(); g.insertCoin(); if (S.state !== 'play') return { err: S.state };
    const live = g.balls.filter(b => !b.gone && !b.won), i = Math.floor(Math.random() * live.length), a = Math.random() * 6.283;
    const b = live[i]; const tgt = g.aim(i, off * Math.cos(a), off * Math.sin(a));
    const realOff = Math.hypot(S.x - b.x, S.y - b.y);
    g.pressGo(); let cap = null, n = 0, maxd = 0, q = 0, same = false, capAt = '';
    while (n < 240 * 40) {
      g.tick(1 / 240); n++; if (S.d > maxd) maxd = S.d;
      if (S.state === 'lift' && cap === null) { cap = S.held ? S.held.t : 'none'; q = S.held ? S.grabQ : 0; same = S.held === b; }
      if (S.state === 'idle' || (S.state === 'play' && n > 10)) break;
    }
    return { off, realOff: Math.round(realOff), t: tgt[0], cap, same, q: +q.toFixed(2), maxd: Math.round(maxd), won: S.won, sec: +(n / 240).toFixed(1) };
  }
  const t0 = performance.now(); const sum = {};
  for (const off of [0, 10, 20, 30, 45, 60]) {
    let c = 0, w = 0, qs = 0, N = 14, far = 0;
    for (let k = 0; k < N; k++) { const r = runOne(off); if (r.cap && r.cap !== 'none') { c++; qs += r.q; } w += r.won || 0; if (r.realOff > off + 3) far++; if (k < 2) rows.push(r); }
    sum[off] = { captured: c + '/' + N, avgQ: c ? +(qs / c).toFixed(2) : 0, won: w + '/' + N, clampedAim: far };
  }
  g.reset();
  return JSON.stringify({ ms: Math.round(performance.now() - t0), sum, rows }, null, 1);
})()
