// 保夾：累計投到 100 元還沒夾到 → 之後每次夾力全開、不再扣錢，沒夾到自動再來一次，夾到為止。網址後面加 #size=L 或 #size=XL 換尺寸。
// 故意夾不到的做法：下爪後馬上二收（爪子還在很高的地方就收爪）。
(async () => {
  const g = window.__game, S = g.S, $ = id => document.getElementById(id); $('help').hidden = true; g.DBG.paused = true;
  const size = new URLSearchParams(location.hash.slice(1)).get('size'); if (size) g.resetOn(size); else g.reset();
  const d = g.dims, bad = [], out = {}, wait = ms => new Promise(r => setTimeout(r, ms));
  const ui = () => ({ state: S.state, money: S.money, since: S.since, credits: S.credits, strong: S.strong, free: S.freePlays, won: S.won, gtxt: $('gtxt').textContent, coin: $('coin').textContent, toast: $('toast').textContent, msg: $('msg').textContent, over: !$('over').hidden });
  const chk = (name, ok, extra) => { out[name] = Object.assign(ui(), extra || {}); if (!ok) bad.push(name); };
  const run = hit => {   // 跑完這一次（hit＝對準一顆可及的獎品；否則一下降就二收，一定夾不到）
    if (hit) { const live = g.balls.filter(b => !b.gone && !b.won), reach = live.map((b, i) => [b, i]).filter(([b]) => b.x > d.X0 - 11 && b.x < d.X1 + 11 && b.y > d.Y0 - 7 && b.y < d.Y1 + 10);
      const far = b => Math.max(b.x - d.HOLE_X, b.y - d.HOLE_Y);   // 離洞口擋板越遠越好：貼著擋板的獎品，爪片會先碰到擋板降不到底
      reach.sort((a, b) => far(b[0]) - far(a[0])); g.aim(reach.length ? reach[0][1] : 0, 0, 0); }
    g.pressGo(); let pressed = false, n = 0;
    for (; n < 240 * 40; n++) { g.tick(1 / 240);
      if (!hit && !pressed && S.state === 'descend' && S.t > 0.11) { g.pressGo(); pressed = true; }
      if (S.state === 'idle' || (S.state === 'play' && n > 10)) break; }
    return n < 240 * 40;
  };
  const untilWin = name => { let tries = 0, m0 = S.money, charged = false; const w0 = S.won;
    while (S.won === w0 && tries < 15) { if (S.state === 'idle') g.insertCoin(); if (S.state !== 'play' || !S.strong) break; tries++; run(true); if (S.money !== m0) charged = true; }
    return { tries, charged, got: S.won > w0 }; };

  // A 第 10 次投幣（累計 90 → 100）：這一次就夾力全開
  S.since = 90; g.insertCoin();
  chk('A1 投到 100 元', S.state === 'play' && S.money === 290 && S.since === 100 && S.strong && /免費/.test($('gtxt').textContent) && /保夾中/.test($('coin').textContent));
  g.insertCoin(); chk('A2 保夾中再按投幣不扣錢', S.money === 290 && S.credits === 0);
  run(false);
  chk('A3 沒夾到：不用按，自動免費再來一次', S.state === 'play' && S.strong && S.freePlays === 1 && S.money === 290 && S.since === 100 && /保夾中/.test($('toast').textContent) && $('over').hidden);
  // B 保夾中不能換機台
  const sw = g.setSize(g.size === 'L' ? 'M' : 'L'); chk('B 保夾中不能換機台', sw === false, { sw, size: g.size });
  // C 再沒夾到：一樣自動接著夾，不扣錢
  g.insertCoin(); chk('C1 這時按投幣也不扣錢', S.state === 'play' && S.money === 290 && S.credits === 0 && S.freePlays === 1);
  run(false); chk('C2 又沒夾到：再自動來一次，還是不扣錢', S.state === 'play' && S.strong && S.freePlays === 2 && S.money === 290 && S.since === 100);
  // C3 沒有人操作：30 秒到自動下爪，沒夾到再自動開始，不會卡住也不扣錢
  { const f0 = S.freePlays; let n = 0; for (; n < 240 * 100 && S.freePlays < f0 + 2; n++) g.tick(1 / 240);
    chk('C3 沒人操作也會一直自動夾', S.freePlays === f0 + 2 && S.state === 'play' && S.money === 290 && S.since === 100, { sec: Math.round(n / 240) }); }
  // D 夾到為止
  const D = untilWin(); chk('D 免費夾到夾到', D.got && !D.charged && S.since === 0 && S.money === 290 && !S.strong && /投幣/.test($('coin').textContent) && /^0／/.test($('gtxt').textContent), D);
  // E 零用錢剛好花完時進保夾：不會結算，夾到才結算
  g.reset(); S.money = 10; S.since = 90; g.insertCoin(); run(false); await wait(1300);
  chk('E1 錢花完但保夾中：不結算，自動接著夾', S.money === 0 && S.state === 'play' && S.strong && !S.over && $('over').hidden && S.since === 100);
  const E = untilWin(); await wait(1300);
  chk('E2 夾到之後才結算', E.got && !E.charged && S.money === 0 && S.over && !$('over').hidden, E);
  // F 先投進去還沒用的錢，保夾中不會被用掉，夾到以後才用
  g.reset(); S.since = 80; g.insertCoin(); g.insertCoin(); g.insertCoin();
  chk('F1 先多投兩次', S.money === 270 && S.credits === 2 && S.since === 90 && !S.strong);
  run(false); chk('F2 下一次自動開始、累計到 100', S.state === 'play' && S.credits === 1 && S.since === 100 && S.strong && S.money === 270);
  run(false); chk('F3 沒夾到：自動免費再夾，多投的那次還留著', S.state === 'play' && S.strong && S.freePlays === 1 && S.credits === 1 && S.money === 270);
  let w0 = S.won, tries = 0;
  while (S.won === w0 && tries < 15) { if (S.state === 'idle') g.insertCoin(); tries++; if (S.credits !== 1 || S.money !== 270) { bad.push('F4 保夾中用掉了先投的錢'); break; } run(true); }
  chk('F5 夾到以後才用那一次', S.won > w0 && S.state === 'play' && S.credits === 0 && S.since === 10 && S.money === 270 && !S.strong, { tries });
  // G 爪片碰到洞口擋板降不到底：要講清楚原因
  const drop = (x, y) => { if (S.state === 'idle') g.insertCoin(); S.x = Math.min(d.X1, Math.max(d.X0, x)); S.y = Math.min(d.Y1, Math.max(d.Y0, y)); S.vx = S.vy = 0; const w = S.won;
    g.pressGo(); for (let n = 0; n < 240 * 40; n++) { g.tick(1 / 240); if (S.state === 'idle' || (S.state === 'play' && n > 10)) break; }
    return { fence: S.fence, toast: $('toast').textContent, won: S.won > w, x: Math.round(S.x), y: Math.round(S.y) }; };
  g.reset(); let bx = d.HOLE_X + 100 * d.CS, lo = 1e9;   // 找一個張開的爪片會壓到擋板的位置
  for (let x = d.HOLE_X + 60 * d.CS; x <= d.HOLE_X + 140 * d.CS; x += 5 * d.CS) { S.x = x; S.y = d.Y0; const v = g.dmaxAt(d.OPEN); if (v < lo) { lo = v; bx = x; } }
  const G1 = drop(bx, d.Y0); chk('G1 張開時壓到擋板：有提示', G1.fence === true && (G1.won || /擋板/.test(G1.toast)), G1);
  S.x = (d.X0 + d.X1) / 2 + 120 * d.CS; S.y = d.Y1; const fullO = g.dmaxAt(d.OPEN), fullC = g.dmaxAt(0); let cx = null, cl = fullC - 20 * d.CS;   // 找一個張開時降得到底、收起來卻卡在擋板上的位置（不一定每台都有）
  for (let x = d.HOLE_X; x <= d.HOLE_X + 150 * d.CS; x += 5 * d.CS) for (const y of [d.Y0, d.HOLE_Y - 60 * d.CS, d.HOLE_Y]) { S.x = Math.max(d.X0, x); S.y = Math.max(d.Y0, y); if (g.dmaxAt(d.OPEN) > fullO - 2 && g.dmaxAt(0) < cl) { cl = g.dmaxAt(0); cx = [S.x, S.y]; } }
  if (cx) { const G2 = drop(cx[0], cx[1]); chk('G2 收爪時卡在擋板：有提示', G2.fence === true && (G2.won || /擋板/.test(G2.toast)), Object.assign(G2, { at: cx.map(Math.round) })); } else out['G2 收爪時卡在擋板：有提示'] = { skipped: '這台找不到這種位置' };
  const G3 = drop((d.X0 + d.X1) / 2 + 120 * d.CS, d.Y1); chk('G3 離擋板遠：沒有這個提示', G3.fence === false && !/擋板/.test(G3.toast), G3);
  g.reset(); S.since = 90; const G4 = drop(bx, d.Y0);   // 保夾中碰到擋板：提示還在，而且自動接著夾
  chk('G4 保夾中碰到擋板：有提示也自動再夾', G4.fence === true && (G4.won || (/擋板/.test(G4.toast) && /保夾中/.test(G4.toast) && S.state === 'play' && S.money === 290)), G4);
  return JSON.stringify({ size: g.size, bad, out }, null, 1);
})()
