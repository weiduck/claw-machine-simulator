// 結算卡：把零用錢設成 10 元玩最後一次，等結算卡跳出來；可再用結算卡上的按鈕換一台重玩（#then=XL）
(async () => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true; g.DBG.paused = true;
  const P = new URLSearchParams(location.hash.slice(1)), size = P.get('size'), then = P.get('then');
  if (size) g.resetOn(size);
  S.money = 10; g.insertCoin(); g.aim(0, 0, 0); g.pressGo();
  for (let n = 0; n < 240 * 40; n++) { g.tick(1 / 240); if (S.state === 'idle') break; }
  await new Promise(r => setTimeout(r, 1300));
  const shown = !document.getElementById('over').hidden, blocked = g.setSize(size === 'L' ? 'M' : 'L');
  let after = null;
  if (then) { [...document.querySelectorAll('#opick button')].find(b => b.dataset.k === then).click(); after = { size: g.size, money: S.money, won: S.won, over: S.over, hidden: document.getElementById('over').hidden, n: g.balls.length }; }
  for (let k = 0; k < 40; k++) await new Promise(r => requestAnimationFrame(r));
  return JSON.stringify({ shown, switchWhileOver: blocked, opick: [...document.querySelectorAll('#opick button')].map(b => b.dataset.k + (b.classList.contains('on') ? '*' : '')), after });
})()
