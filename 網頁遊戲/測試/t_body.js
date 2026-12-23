// 體感的操控邏輯（不開鏡頭、不載模型）：直接餵假的身體關鍵點，看蹲＝投幣／下爪／二收、身體傾斜→爪子往哪走、跟丟、防誤觸、基準會不會自己修。可加 #size=L。
(async () => {
  const g = window.__game, S = g.S, BD = g.BD, hp = new URLSearchParams(location.hash.slice(1)), size = hp.get('size');
  document.getElementById('help').hidden = true; if (size) g.resetOn(size); else g.reset();
  const raf = () => new Promise(q => requestAnimationFrame(q)), ASP = 4 / 3;
  // 假的人：屁股中點固定，上半身繞屁股往旁邊倒 lean 度（正＝往自己的左邊，也就是沒鏡射的畫面右邊）；squat＝整個人往下幾個肩寬；q＝離鏡頭近了幾倍（肩寬跟著變）
  // 長度單位是畫面高度；肩寬 0.2、上半身 0.3、肩膀在畫面 0.35 高的地方
  const P = { lean: 0, squat: 0, q: 1, hip: true, gone: false, cx: 0.5 }, SW = 0.2, TL = 0.3, SY = 0.35;
  const body = () => { if (P.gone) return null; const th = P.lean / 57.2958, dy = P.squat * SW, hx = P.cx * ASP, hy = SY + TL + dy, w = SW * P.q, T = TL;
    const mx = hx + T * Math.sin(th), my = hy - T * Math.cos(th), p = []; for (let i = 0; i < 33; i++) p.push({ x: 0.5, y: 0.5, z: 0, visibility: 0 });
    const pt = (x, y, v) => ({ x: x / ASP, y, z: 0, visibility: v });
    p[11] = pt(mx + w / 2 * Math.cos(th), my + w / 2 * Math.sin(th), 0.99); p[12] = pt(mx - w / 2 * Math.cos(th), my - w / 2 * Math.sin(th), 0.99);
    p[23] = pt(hx + w * 0.3, hy, P.hip ? 0.95 : 0.1); p[24] = pt(hx - w * 0.3, hy, P.hip ? 0.95 : 0.1); return p; };
  BD.on = true; document.body.classList.add('bsense'); document.getElementById('cam').hidden = false;
  let mnX = 1e9, mxX = -1e9, mnY = 1e9, mxY = -1e9;
  const run = async (ms, until) => { const t0 = performance.now(); while (performance.now() - t0 < ms) { g.bodyFeed(body(), ASP, performance.now()); await raf(); mnX = Math.min(mnX, S.x); mxX = Math.max(mxX, S.x); mnY = Math.min(mnY, S.y); mxY = Math.max(mxY, S.y); if (until && until()) break; } };
  const st = () => ({ state: S.state, money: S.money, presses: BD.presses, ok: BD.ok, cal: !!BD.cal, sq: BD.sq, rel: +BD.rel.toFixed(2), jx: +BD.jx.toFixed(2), jy: +BD.jy.toFixed(2), x: Math.round(S.x), y: Math.round(S.y), vx: Math.round(S.vx), vy: Math.round(S.vy), lab: document.getElementById('camt').textContent });
  const out = {}, bad = [], chk = (n, c) => { if (!c) bad.push(n); }, sp = () => Math.hypot(S.vx, S.vy);
  await run(300); out['0 剛站好'] = st(); chk('0 還在校正', BD.ok && !BD.cal && S.state === 'idle');
  await run(900); out['1 站直 1.2 秒'] = st(); chk('1 校正好', !!BD.cal && S.state === 'idle' && BD.presses === 0);
  P.squat = 0.5; await run(150); out['2 蹲'] = st(); chk('2 蹲＝投幣', S.state === 'play' && S.money === 290 && BD.presses === 1);
  await run(500); chk('2b 蹲著不會連按', BD.presses === 1 && S.state === 'play'); chk('2c 蹲著爪子不動', sp() < 1);
  P.squat = 0; await run(500); out['3 站起來'] = st(); chk('3 站著沒傾斜不動', !BD.sq && sp() < 1 && BD.jx === 0 && BD.jy === 0);
  // 往自己的右邊倒 16 度：爪子往右全速（爪子一開始在最左邊，所以先測往右）
  let x0 = S.x, y0 = S.y; P.lean = -16; await run(900); out['4 往右倒 16°'] = { ...st(), vmax: Math.round(g.dims.VMAX || 0) }; chk('4 往右全速', S.x > x0 + 80 && BD.jx > 0.99 && Math.abs(S.y - y0) < 1);
  P.lean = 0; await run(700); out['4b 回正'] = st(); chk('4b 回正就停', sp() < 1);
  // 往自己的左邊倒 10 度：爪子往左（x 變小），前後不動
  x0 = S.x; y0 = S.y; P.lean = 10; await run(700); out['5 往左倒 10°'] = st(); chk('5 往左', S.x < x0 - 20 && S.vx < -50 && Math.abs(S.y - y0) < 1);
  P.lean = 0; await run(700);
  x0 = S.x; y0 = S.y; P.q = 1.08; await run(700); out['6 往前（肩寬 +8%）'] = st(); chk('6 往裡面', S.y > y0 + 20 && S.vy > 30 && Math.abs(S.x - x0) < 1);
  P.q = 1; await run(700); chk('6b 回正就停', sp() < 1);
  x0 = S.x; y0 = S.y; P.q = 0.93; await run(700); out['7 往後（肩寬 −7%）'] = st(); chk('7 往外', S.y < y0 - 15 && S.vy < -30 && Math.abs(S.x - x0) < 1);
  P.q = 1; await run(700);
  x0 = S.x; y0 = S.y; P.lean = 10; P.q = 1.08; await run(600); out['8 左前一起'] = st(); chk('8 斜著走', S.x < x0 - 15 && S.y > y0 + 10);
  P.lean = 0; P.q = 1; await run(700);
  // 邊蹲邊往前靠（蹲的時候上半身會前傾）：0.25 秒內蹲到 0.5、肩寬 +6%。爪子不該跟著跑
  x0 = S.x; y0 = S.y; { const t0 = performance.now(); let k = 0; while (k < 1) { k = Math.min(1, (performance.now() - t0) / 250); P.squat = 0.5 * k; P.q = 1 + 0.06 * k; await run(1); } }
  await run(120); out['9 邊蹲邊前傾'] = { ...st(), 跑掉: [+(S.x - x0).toFixed(1), +(S.y - y0).toFixed(1)] }; chk('9 蹲＝下爪', S.state === 'descend' && BD.presses === 2); chk('9b 蹲的時候爪子沒跑掉', Math.abs(S.y - y0) < 3 && Math.abs(S.x - x0) < 3);
  P.squat = 0; P.q = 1; await run(250); out['10 下降中站起來'] = st(); chk('10 還在下降', S.state === 'descend' && !BD.sq);
  P.squat = 0.5; await run(150); out['11 再蹲'] = { ...st(), second: S.second, d: Math.round(S.d) }; chk('11 再蹲＝二收', S.second && (S.state === 'close' || S.state === 'lift') && BD.presses === 3);
  await run(20000, () => S.state === 'idle'); await run(400); out['12 結束'] = st(); chk('12 回到待機、蹲著不會自己投幣', S.state === 'idle' && S.money === 290 && BD.presses === 3);
  // 蹲著停超過 1.5 秒會被當成新的站直高度；站起來以後基準要很快跟上，之後蹲一下照樣算
  await run(1800); P.squat = 0; await run(1500); out['13 久蹲後站起來'] = st(); chk('13 基準跟回來', Math.abs(BD.rel) < 0.12 && !BD.sq && BD.presses === 3);
  P.squat = 0.45; await run(200); chk('13b 再蹲＝投幣', S.state === 'play' && S.money === 280 && BD.presses === 4); P.squat = 0; await run(500);
  // 人走掉：爪子停；蹲著回來不算按；只蹲一格（雜訊）不算
  P.lean = -12; await run(350); const mv = sp(); P.gone = true; await run(900); out['14 人走掉'] = { ...st(), 走掉前速度: Math.round(mv), 速度: Math.round(sp()) }; chk('14 走掉前在動', mv > 50); chk('14b 跟丟後停住', !BD.ok && sp() < 1 && S.state === 'play');
  P.gone = false; P.lean = 0; P.squat = 0.5; await run(300); out['15 蹲著回來'] = st(); chk('15 不算按', BD.presses === 4 && S.state === 'play');
  P.squat = 0; await run(500); P.squat = 0.5; g.bodyFeed(body(), ASP, performance.now()); P.squat = 0; await run(250); chk('16 只蹲一格不算', BD.presses === 4 && S.state === 'play');
  // 看不到屁股也能玩（只靠肩膀）
  P.hip = false; x0 = S.x; P.lean = 10; await run(600); out['17 看不到屁股'] = st(); chk('17 只看肩膀也會往左', BD.ok && !BD.hip && S.x < x0 - 15); P.lean = 0; P.hip = true; await run(600);
  // 站的位置慢慢變（肩寬 +2%，在不動範圍內）：基準慢慢跟，爪子不動
  const sw0 = BD.cal.sw; x0 = S.x; y0 = S.y; P.q = 1.02; await run(3000); out['18 站近一點點'] = { ...st(), 基準肩寬變化: +((BD.cal.sw / sw0 - 1) * 100).toFixed(2) + '%' }; chk('18 基準慢慢跟、爪子不動', BD.cal.sw > sw0 * 1.005 && Math.abs(S.x - x0) < 1 && Math.abs(S.y - y0) < 1); P.q = 1;
  // 離開超過 2.5 秒再回來：要重新站好
  P.gone = true; await run(2800); P.gone = false; await run(200); out['19 離開 2.8 秒回來'] = st(); chk('19 重新校正', BD.ok && !BD.cal); await run(1000); chk('19b 校正好', !!BD.cal);
  g.bodyStop(); await raf(); out['20 關掉'] = { on: BD.on, ix: BD.ix, iy: BD.iy, joy: getComputedStyle(document.getElementById('joy')).display, cam: document.getElementById('cam').hidden };
  chk('20 關掉後搖桿回來', !BD.on && getComputedStyle(document.getElementById('joy')).display !== 'none' && document.getElementById('cam').hidden);
  return JSON.stringify({ size: g.size, bad, 範圍: { x: [Math.round(mnX), Math.round(mxX)], y: [Math.round(mnY), Math.round(mxY)] }, out }, null, 1);
})()
