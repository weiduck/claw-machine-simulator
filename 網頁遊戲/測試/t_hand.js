// 體感的操控邏輯（不開鏡頭、不載模型）：直接餵假的手部關鍵點，看手的位置→爪子、握拳→投幣／下爪／二收、跟丟、防誤觸。可加 #size=L。
(async () => {
  const g = window.__game, S = g.S, HD = g.HD, hp = new URLSearchParams(location.hash.slice(1)), size = hp.get('size');
  document.getElementById('help').hidden = true; if (size) g.resetOn(size); else g.reset();
  const raf = () => new Promise(q => requestAnimationFrame(q));
  // 假的手：手腕在下、四根手指根部在上；張開時指尖伸出去，握拳時指尖縮回手心。x、y 是鏡頭畫面比例（沒鏡射）
  const hand = (cx, cy, fist) => { const p = []; for (let i = 0; i < 21; i++) p.push({ x: cx, y: cy, z: 0 });
    p[0] = { x: cx, y: cy + 0.08, z: 0 };
    for (let f = 0; f < 4; f++) { const fx = cx + (f - 1.5) * 0.025, my = cy - 0.02; p[5 + 4 * f] = { x: fx, y: my, z: 0 };
      for (let j = 1; j <= 3; j++) p[5 + 4 * f + j] = { x: fx, y: fist ? my + 0.015 * j : my - 0.035 * j, z: 0 }; }
    for (let j = 1; j <= 4; j++) p[j] = { x: cx + 0.02 + 0.012 * j, y: cy + 0.06 - 0.015 * j, z: 0 };
    return p; };
  let cur = null, maxX = -1e9, maxY = -1e9;   // cur：現在鏡頭前的手（null＝沒有手）
  HD.on = true; document.body.classList.add('hand'); document.getElementById('cam').hidden = false;
  const run = async (ms, until) => { const t0 = performance.now(); while (performance.now() - t0 < ms) { g.handFeed(cur, null, 4 / 3, performance.now()); await raf(); maxX = Math.max(maxX, S.x); maxY = Math.max(maxY, S.y); if (until && until()) break; } };
  const st = () => ({ state: S.state, money: S.money, presses: HD.presses, ok: HD.ok, fist: HD.fist, armed: HD.armed, curl: +HD.curl.toFixed(2), u: +HD.u.toFixed(2), v: +HD.v.toFixed(2), x: Math.round(S.x), y: Math.round(S.y), lab: document.getElementById('camt').textContent });
  const d = g.dims, out = {}, bad = [], chk = (n, c) => { if (!c) bad.push(n); };
  cur = hand(0.5, 0.5, false); await run(300); out['1 張開在中間'] = st(); chk('1 看到手、可以握', HD.ok && HD.armed && !HD.fist && S.state === 'idle');
  cur = hand(0.5, 0.5, true); await run(120); out['2 握拳'] = st(); chk('2 握拳＝投幣', S.state === 'play' && S.money === 290 && HD.presses === 1);
  await run(400); chk('2b 握著不會連按', HD.presses === 1 && S.state === 'play');
  // 手移到畫面左上（鏡射後是右上）：爪子應該到行程的 90%、90%
  cur = hand(0.3, 0.3, false); maxX = maxY = -1e9; await run(6000, () => Math.hypot(S.vx, S.vy) < 0.5 && Math.abs(HD.u - 0.9) < 0.005 && S.t > 1.5);
  const tx = d.X0 + 0.9 * (d.X1 - d.X0), ty = d.Y0 + 0.9 * (d.Y1 - d.Y0);
  out['3 手到右上'] = { ...st(), 目標: [Math.round(tx), Math.round(ty)], 最遠: [Math.round(maxX), Math.round(maxY)], 用時: +S.t.toFixed(2) };
  chk('3 爪子跟到手的位置', Math.abs(S.x - tx) < 6.5 && Math.abs(S.y - ty) < 6.5); chk('3b 沒有衝過頭', maxX < tx + 6.5 && maxY < ty + 6.5);
  // 手移到另一邊，中途把手拿開：爪子要停
  cur = hand(0.7, 0.7, false); await run(350); const mv = Math.hypot(S.vx, S.vy); cur = null; await run(900); out['4 手拿開'] = { ...st(), 拿開前速度: Math.round(mv), 速度: Math.round(Math.hypot(S.vx, S.vy)) };
  chk('4 拿開前在動', mv > 50); chk('4b 跟丟後停住', !HD.ok && Math.hypot(S.vx, S.vy) < 1 && S.state === 'play');
  // 手一出現就是握拳：不算按
  cur = hand(0.5, 0.5, true); await run(300); out['5 一出現就握拳'] = st(); chk('5 不算按', HD.presses === 1 && S.state === 'play');
  // 張開只有一格的握拳（雜訊）：不算
  cur = hand(0.5, 0.5, false); await run(250); cur = hand(0.5, 0.5, true); g.handFeed(cur, null, 4 / 3, performance.now()); cur = hand(0.5, 0.5, false); await run(200); chk('6 只握一格不算', HD.presses === 1 && S.state === 'play');
  await run(2500, () => Math.hypot(S.vx, S.vy) < 0.5 && S.t > 0.5);
  cur = hand(0.5, 0.5, true); await run(150); out['7 握拳下爪'] = st(); chk('7 握拳＝下爪', S.state === 'descend' && HD.presses === 2);
  cur = hand(0.5, 0.5, false); await run(250); out['8 下降中張開'] = st(); chk('8 還在下降', S.state === 'descend' && HD.armed);
  cur = hand(0.5, 0.5, true); await run(150); out['9 再握拳'] = { ...st(), second: S.second, d: Math.round(S.d) }; chk('9 再握拳＝二收', S.second && (S.state === 'close' || S.state === 'lift') && HD.presses === 3);
  await run(20000, () => S.state === 'idle'); out['10 結束'] = st(); chk('10 回到待機、握著不會自己投幣', S.state === 'idle' && S.money === 290 && HD.presses === 3);
  // 搖桿輸入歸零、關掉體感
  g.handStop(); await raf(); out['11 關掉'] = { on: HD.on, ix: HD.ix, iy: HD.iy, joy: getComputedStyle(document.getElementById('joy')).display, cam: document.getElementById('cam').hidden };
  chk('11 關掉後搖桿回來', !HD.on && getComputedStyle(document.getElementById('joy')).display !== 'none' && document.getElementById('cam').hidden);
  return JSON.stringify({ size: g.size, bad, out }, null, 1);
})()
