// 截圖用：停在「保夾中、沒夾到後自動免費再夾」的畫面
(async () => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true; g.DBG.paused = true; g.reset();
  S.since = 90; g.insertCoin(); g.pressGo(); let pressed = false;
  for (let n = 0; n < 240 * 40; n++) { g.tick(1 / 240); if (!pressed && S.state === 'descend' && S.t > 0.11) { g.pressGo(); pressed = true; } if (S.state === 'idle' || S.freePlays >= 1) break; }
  g.DBG.paused = false; await new Promise(r => setTimeout(r, 900));
  return JSON.stringify({ state: S.state, money: S.money, since: S.since, free: S.freePlays, toast: document.getElementById('toast').textContent, gtxt: document.getElementById('gtxt').textContent, coin: document.getElementById('coin').textContent, msg: document.getElementById('msg').textContent });
})()
