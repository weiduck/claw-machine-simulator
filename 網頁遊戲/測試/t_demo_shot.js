// 自動演示的截圖：開演示，快轉到指定的地方停住（#at=2 左右對準、3 側面前後對準、4 等不晃、sec 二收那一下、help 說明卡）。可加 #size=L。
(async () => {
  const g = window.__game, S = g.S, DM = g.DM, hp = new URLSearchParams(location.hash.slice(1)), at = hp.get('at') || '2', size = hp.get('size');
  const raf = () => new Promise(q => requestAnimationFrame(q));
  if (size) g.resetOn(size);
  if (at === 'help') { for (let k = 0; k < 10; k++) await raf(); return 'help'; }
  document.getElementById('help').hidden = true; g.DBG.paused = true; g.demoStart();
  const hit = () => at === 'sec' ? S.second && S.state === 'close' && S.t > 0.25 : at === '4' ? DM.ph === 4 && DM.t > 0.3 : DM.ph === +at && DM.t > 1.0 && (Math.abs(g.IN.x) > 0.5 || Math.abs(g.IN.y) > 0.5);
  let n = 0; for (; n < 240 * 400 && !hit(); n++) g.tick(1 / 240);
  for (let k = 0; k < 70; k++) await raf();
  return JSON.stringify({ at, n, state: S.state, ph: DM.ph, cap: DM.cap, IN: [+g.IN.x.toFixed(2), +g.IN.y.toFixed(2)], toast: document.getElementById('toast').textContent, w: innerWidth, h: innerHeight });
})()
