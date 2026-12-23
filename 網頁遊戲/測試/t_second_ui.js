// 二收的畫面和真的按鍵：網址 #shot=down（下降中）、high（收太高）、ok（二收夾到）、key（用真的空白鍵和按鈕各按兩下）。可加 size=L。
(async () => {
  const g = window.__game, S = g.S, hp = new URLSearchParams(location.hash.slice(1)), shot = hp.get('shot') || 'down', size = hp.get('size');
  document.getElementById('help').hidden = true;
  const raf = async n => { for (let i = 0; i < n; i++) await new Promise(q => requestAnimationFrame(q)); };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const txt = () => ({ state: S.state, second: S.second, early: S.early, btn: document.getElementById('go').textContent, rdy: document.getElementById('go').classList.contains('rdy'), msg: document.getElementById('msg').textContent, toast: document.getElementById('toast').classList.contains('on') ? document.getElementById('toast').textContent : '', held: !!S.held, d: Math.round(S.d) });
  if (shot === 'key') {   // 不暫停，照真實時間跑
    if (size) g.resetOn(size); else g.reset();
    const key = () => dispatchEvent(new KeyboardEvent('keydown', { code: 'Space', bubbles: true }));
    const tap = () => document.getElementById('go').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true }));
    const out = {};
    for (const [name, press] of [['空白鍵', key], ['綠色按鈕', tap]]) {
      g.insertCoin(); g.aim(0, 0, 0); await raf(2); press(); await sleep(60); const a = txt();
      press();   // 馬上連按：0.1 秒內的第二下不算（防誤觸）
      await sleep(30); const b0 = txt();
      await sleep(600); const b = txt(); press(); await raf(2); const c = txt();
      dispatchEvent(new KeyboardEvent('keydown', { code: 'Space', bubbles: true, repeat: true }));
      for (let i = 0; i < 200 && S.state !== 'idle'; i++) await sleep(100);
      out[name] = { 第一下後: a, 連按後: b0.state + '/' + b0.second, 下降中: b, 第二下後: c, 結束: txt() };
    }
    return JSON.stringify(out, null, 1);
  }
  g.DBG.paused = true; if (size) g.resetOn(size); else g.reset();
  const d = g.dims, CS = d.CS; g.setView(hp.get('view') ? +hp.get('view') : 2);
  g.insertCoin(); const live = g.balls.filter(b => !b.gone && !b.won);
  const ok = live.map((b, i) => [b, i]).filter(([b]) => b.x > d.X0 && b.x < d.X1 && b.y > d.Y0 && b.y < d.Y1 && Math.abs(b.z - d.ZFL - b.r) < 3 && live.every(o => o === b || Math.hypot(o.x - b.x, o.y - b.y) > b.r + o.r + 30 * CS));
  g.aim(ok.length ? ok[0][1] : 0, 0, 0); S.strong = false;
  const dC = g.dmaxAt(0), up = shot === 'high' ? 70 : shot === 'ok' ? 14 : 150; g.pressGo();
  const run = until => { for (let n = 0; n < 240 * 40 && !until(); n++) g.tick(1 / 240); };
  run(() => S.state === 'descend' && S.t > 0.11 && S.d >= dC - up * CS); await raf(4); const a = txt();
  if (shot === 'down') return JSON.stringify(a);
  g.pressGo(); await raf(3); const b = txt();
  if (shot === 'ok') { run(() => S.state === 'lift' && S.t > 0.5); await raf(4); return JSON.stringify({ a, b, c: txt() }); }
  run(() => S.state === 'idle' || S.state === 'play'); await raf(4);
  return JSON.stringify({ a, b, c: txt() });
})()
