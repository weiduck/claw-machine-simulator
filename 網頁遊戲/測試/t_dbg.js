(() => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true;
  const out = [];
  for (let trial = 0; trial < 6; trial++) {
    g.reset(); g.insertCoin();
    const live = g.balls.filter(b => !b.gone && !b.won), i = trial % live.length, a = trial * 1.1;
    const b = live[i]; g.aim(i, 10 * Math.cos(a), 10 * Math.sin(a));
    const b0 = [Math.round(b.x), Math.round(b.y), Math.round(b.z)];
    g.pressGo(); let n = 0, prev = '', log = [];
    while (n < 240 * 12) {
      g.tick(1 / 240); n++;
      if (S.state !== prev || (S.state === 'close' && n % 30 === 0)) {
        const cz = 1476 - S.d; log.push(S.state + ' d=' + S.d.toFixed(0) + ' phi=' + S.phi.toFixed(2) + ' rr=' + Math.hypot(b.x - S.x, b.y - S.y).toFixed(1) + ' hz=' + (b.z - cz).toFixed(1) + ' bz=' + b.z.toFixed(1) + ' th=' + S.thx.toFixed(3) + ',' + S.thy.toFixed(3) + (S.held ? ' HELD' : ''));
        prev = S.state;
      }
      if (S.state === 'home') break;
    }
    out.push({ t: b.t, r: b.r, b0, log });
  }
  return JSON.stringify(out, null, 1);
})()
