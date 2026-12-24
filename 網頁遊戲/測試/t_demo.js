// 自動演示：開得了／開不了的條件、演示不動玩家的進度、長時間自己玩不卡住、各種「換我玩」、演示中換機台、結算後看演示。
// 可加 #size=L、#min=20（快轉幾分鐘的演示，預設 20）。網址帶 ?demo=1 時只回報有沒有一開就演示。
(async () => {
  const g = window.__game, S = g.S, DM = g.DM, IN = g.IN, BD = g.BD, $ = id => document.getElementById(id);
  const hp = new URLSearchParams(location.hash.slice(1)), size = hp.get('size'), mins = +(hp.get('min') || 20);
  if (new URLSearchParams(location.search).get('demo') === '1')
    return JSON.stringify({ auto: DM.on, helpHidden: $('help').hidden, body: document.body.className, cap: $('dcap').textContent, money: S.money });
  $('help').hidden = true; g.DBG.paused = true; if (size) g.resetOn(size);
  const d = g.dims, bad = [], out = {}, chk = (n, c) => { if (!c) bad.push(n); };
  const wait = ms => new Promise(r => setTimeout(r, ms)), raf = () => new Promise(q => requestAnimationFrame(q));
  const run = (sec, stop) => { const n = Math.round(sec * 240); for (let i = 0; i < n; i++) { g.tick(1 / 240); if (stop && stop()) return true; } return false; };
  const toIdle = () => run(60, () => S.state === 'idle');
  const key = code => window.dispatchEvent(new KeyboardEvent('keydown', { code, bubbles: true })), keyUp = code => window.dispatchEvent(new KeyboardEvent('keyup', { code, bubbles: true }));
  const tap = id => { const r = $(id).getBoundingClientRect(); $(id).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, pointerId: 7, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 })); };
  const css = (id, p) => getComputedStyle($(id))[p], toastT = () => $('toast').textContent, viewOn = () => [...document.querySelectorAll('#views button')].findIndex(b => b.classList.contains('on'));
  const other = g.size === 'L' ? 'M' : 'L', home = g.size;
  const player = () => ({ money: S.money, won: S.won, since: S.since, plays: S.plays, free: S.freePlays, over: S.over, bag: $('bag').children.length, obag: $('obag').children.length });
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  // ---- A 開不了的時候 ----
  g.insertCoin(); chk('A1 移動中不能開', g.demoStart() === false && !DM.on && /夾完/.test(toastT()));
  g.aim(0, 0, 0); g.pressGo(); run(1.0); chk('A2 下爪中不能開', g.demoStart() === false && !DM.on);
  toIdle(); S.since = 100; chk('A3 保夾中不能開', g.demoStart() === false && !DM.on && /保夾/.test(toastT())); S.since = 0;

  // ---- B 開演示：玩家的進度先收起來 ----
  // 玩家：這台累計 30、另一台累計 50、零用錢 230、夾到 2 個、玩過 7 次
  g.reset(); g.setSize(other); S.since = 50; g.setSize(home); S.since = 30; S.money = 230; S.won = 2; S.plays = 7;
  for (const id of ['bag', 'obag']) for (let i = 0; i < 2; i++) { const im = document.createElement('img'); im.alt = '測試獎品' + i; $(id).appendChild(im); }
  $('gtxt').textContent = ''; const P0 = player();
  chk('B1 開演示', g.demoStart() === true && DM.on);
  out['B 演示開始'] = { ...player(), state: S.state, body: document.body.className, dbar: css('dbar', 'display'), msg: css('msg', 'display'), dmoOn: $('dmo').classList.contains('on'), cap: $('dcap').textContent, balls: g.balls.length };
  chk('B2 演示用自己的 300 元', S.money === 300 && S.won === 0 && S.since === 0 && S.plays === 0 && $('bag').children.length === 0);
  chk('B3 畫面：演示列出來、提示列收起來、演示鈕亮', document.body.classList.contains('demo') && css('dbar', 'display') === 'flex' && css('msg', 'display') === 'none' && $('dmo').classList.contains('on'));

  // ---- C 讓它自己玩 mins 分鐘（模擬時間）----
  const C = { plays: 0, wins: 0, second: 0, early: 0, timeout: 0, fence: 0, slip: 0, overShown: 0, maxState: 0, maxStateName: '', maxAim: 0, sumAim: 0, minTimer: 99, maxIN: 0, view2: 0, noTarget: 0, moneyNeg: 0, free: 0, strong: 0, caps: {} };
  let prev = S.state, tState = 0, tPlay = 0, lastToast = '', lastWon = S.won, restWaited = false, lastCap = '';
  const total = Math.round(mins * 60 * 240);
  for (let i = 0; i < total; i++) {
    g.tick(1 / 240); tState += 1 / 240;
    if (S.state === 'play') { tPlay += 1 / 240; const m = Math.max(Math.abs(IN.x), Math.abs(IN.y)); if (m > C.maxIN) C.maxIN = m; }
    if (S.state !== prev) {
      if (tState > C.maxState) { C.maxState = tState; C.maxStateName = prev; }
      if (S.state === 'play') { tPlay = 0; if (S.strong) C.strong++; }
      if (S.state === 'descend') { C.plays++; C.sumAim += tPlay; if (tPlay > C.maxAim) C.maxAim = tPlay; if (S.timer < C.minTimer) C.minTimer = S.timer; if (!DM.tgt) C.noTarget++; }
      if (prev === 'play' && DM.ph >= 3 && false) C.view2++;
      prev = S.state; tState = 0;
    } else if (tState > C.maxState) { C.maxState = tState; C.maxStateName = S.state; }
    if (DM.cap !== lastCap) { lastCap = DM.cap; C.caps[lastCap] = (C.caps[lastCap] || 0) + 1; if (/側面/.test(lastCap) && viewOn() === 2) C.view2++; }
    const t = toastT(); if (t !== lastToast) { lastToast = t; if (/時間到/.test(t)) C.timeout++; if (/收太高/.test(t)) C.early++; if (/洞口擋板/.test(t)) C.fence++; if (/滑掉/.test(t)) C.slip++; }
    if (S.won > lastWon) C.wins += S.won - lastWon; lastWon = S.won;
    if (S.money < 0) C.moneyNeg++;
    if (!$('over').hidden) C.overShown++;
    if (!DM.on) { bad.push('C 演示自己停了 i=' + i); break; }
    if (DM.ph === 9 && !restWaited) { restWaited = true; await wait(1100); chk('C 演示的錢花完不跳結算', $('over').hidden && !S.over && DM.on); }   // 等真的時間過 0.9 秒，看結算卡會不會誤跳
    if (i % 4800 === 4799) await wait(0);
  }
  C.second = DM.secN; C.rounds = DM.rounds; C.free = S.freePlays; C.maxState = +C.maxState.toFixed(1); C.maxAim = +C.maxAim.toFixed(1); C.avgAim = +(C.sumAim / Math.max(1, C.plays)).toFixed(1); delete C.sumAim; C.minTimer = +C.minTimer.toFixed(1); C.maxIN = +C.maxIN.toFixed(2);
  C.rate = +(C.wins / Math.max(1, C.plays)).toFixed(2); out['C 自己玩 ' + mins + ' 分鐘'] = C;
  chk('C1 有在玩', C.plays >= mins * 2); chk('C2 沒卡住（單一狀態不超過 31 秒）', C.maxState <= 31); chk('C3 沒有拖到時間到', C.timeout === 0 && C.minTimer > 4);
  chk('C4 結算卡沒出現過', C.overShown === 0); chk('C5 有夾到', C.wins > 0); chk('C6 有示範二收', C.second > 0); chk('C7 錢沒變負', C.moneyNeg === 0);
  chk('C8 搖桿沒超過 1', C.maxIN <= 1); chk('C9 都有目標', C.noTarget === 0); chk('C10 有切到側面', C.view2 > 0);
  if (mins >= 15) chk('C11 錢花完有從頭再來', C.rounds >= 1);

  // ---- D 下爪途中換我玩：玩家的進度原樣回來 ----
  run(60, () => S.state === 'descend' && S.t > 0.2); const midState = S.state;
  chk('D0 停在下爪途中', midState === 'descend'); chk('D1 結束', g.demoStop() === true && !DM.on);
  const P1 = player(); out['D 換我玩之後'] = { ...P1, state: S.state, credits: S.credits, d: S.d, phi: +S.phi.toFixed(2), held: !!S.held, IN: [IN.x, IN.y, IN.drop], body: document.body.className, msg: $('msg').textContent, msgShow: css('msg', 'display'), dbar: css('dbar', 'display'), toast: toastT(), balls: g.balls.length, size: g.size, view: viewOn(), knob: $('knob').style.transform };
  chk('D2 進度還原', same(P0, P1)); chk('D3 回待機、爪子回家', S.state === 'idle' && S.credits === 0 && S.d === 0 && !S.held && Math.abs(S.phi - d.OPEN) < 1e-6 && S.x === d.HMX && S.y === d.YC);
  chk('D4 搖桿放開', IN.x === 0 && IN.y === 0 && IN.drop === false && $('knob').style.transform === '');
  chk('D5 畫面回來', !document.body.classList.contains('demo') && css('dbar', 'display') === 'none' && css('msg', 'display') !== 'none' && /投 10 元/.test($('msg').textContent) && !$('dmo').classList.contains('on') && /換你玩/.test(toastT()));
  chk('D6 檯面重擺', g.balls.length === d.NBALL && g.balls.every(b => !b.gone && !b.won && !b.held)); chk('D7 鏡頭回玩家視角', viewOn() === 0);
  await wait(1200); run(2); chk('D8 結算卡沒誤跳', $('over').hidden && !S.over);
  g.insertCoin(); chk('D9 接手後可以玩', S.state === 'play' && S.money === 220 && S.since === 40); g.aim(0, 0, 0); g.pressGo(); toIdle();
  const wonNow = S.won, sinceNow = S.since, moneyNow = S.money;   // 之後的檢查都拿這個比

  // ---- E 鍵盤 ----
  key('KeyP'); keyUp('KeyP'); chk('E1 P 開演示', DM.on); run(3);
  key('Digit3'); keyUp('Digit3'); chk('E2 按 3 換視角不會結束', DM.on && DM.camU === true && viewOn() === 2); run(30); chk('E3 自己換過視角，演示就不再切鏡頭', viewOn() === 2 && DM.on);
  key('KeyM'); key('KeyM'); chk('E4 靜音鍵不會結束', DM.on);
  key('Space'); keyUp('Space'); chk('E5 空白鍵＝換我玩，而且不算下爪', !DM.on && S.state === 'idle' && /換你玩/.test(toastT()) && S.money === moneyNow && S.since === sinceNow && S.won === wonNow); chk('E6 自己換過的視角留著', viewOn() === 2);
  g.setView(0);
  for (const k of ['Escape', 'KeyC', 'ArrowLeft', 'KeyW', 'Enter', 'KeyP']) { g.demoStart(); run(2.5); key(k); const held = IN.x || IN.y; keyUp(k); chk('E7 ' + k + '＝換我玩', !DM.on && S.state === 'idle' && S.money === moneyNow && S.credits === 0 && !held); }

  // ---- F 按鈕、搖桿 ----
  $('dmo').click(); chk('F1 右上演示鈕開', DM.on); run(2.5); $('dmo').click(); chk('F2 再按一次關', !DM.on);
  $('dmo2').click(); chk('F2b 手機版的演示鈕開（兩顆一起亮）', DM.on && $('dmo2').classList.contains('on') && $('dmo').classList.contains('on')); run(2.5); $('dmo2').click(); chk('F2c 再按一次關', !DM.on && !$('dmo2').classList.contains('on') && !$('dmo').classList.contains('on'));
  g.demoStart(); run(2.5); tap('go'); chk('F3 按下爪鈕＝換我玩', !DM.on && /換你玩/.test(toastT()) && S.money === moneyNow);
  g.demoStart(); run(0.5); tap('coin'); chk('F4 按投幣鈕＝換我玩，不會真的投', !DM.on && S.money === moneyNow && S.credits === 0 && S.state === 'idle');
  g.demoStart(); run(2.5); tap('joy'); chk('F5 碰搖桿＝換我玩', !DM.on && IN.jx === 0 && IN.jy === 0); $('joy').dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 7 }));
  g.demoStart(); run(2.5); $('dstop').click(); chk('F6 演示列的「換我玩」', !DM.on);
  g.demoStart(); run(2.5); $('hlp').click(); chk('F7 開說明會先結束演示', !DM.on && !$('help').hidden);
  $('dgo').click(); chk('F8 說明卡的「先看自動演示」', DM.on && $('help').hidden); g.demoStop();
  $('help').hidden = false; key('KeyP'); keyUp('KeyP'); chk('F9 說明卡開著按 P', DM.on && $('help').hidden); g.demoStop();
  // 玩到一半從說明卡按演示：說明卡收起來、演示不開、這一次照常
  g.insertCoin(); $('help').hidden = false; $('dgo').click(); chk('F10 玩到一半按演示：不開', !DM.on && $('help').hidden && S.state === 'play' && /夾完/.test(toastT())); g.aim(0, 0, 0); g.pressGo(); toIdle();
  const m2 = S.money, s2 = S.since, w2 = S.won;
  if (s2 >= 100) { bad.push('F 測試本身：玩家進了保夾，後面的檢查不準'); }

  // ---- G 體感：演示中蹲一下＝換我玩 ----
  { const ASP = 4 / 3, SW = 0.2, TL = 0.3, SY = 0.35; let squat = 0;
    const body = () => { const hx = 0.5 * ASP, hy = SY + TL + squat * SW, p = []; for (let i = 0; i < 33; i++) p.push({ x: 0.5, y: 0.5, z: 0, visibility: 0 });
      const pt = (x, y, v) => ({ x: x / ASP, y, z: 0, visibility: v }); p[11] = pt(hx + SW / 2, hy - TL, 0.99); p[12] = pt(hx - SW / 2, hy - TL, 0.99); p[23] = pt(hx + SW * 0.3, hy, 0.95); p[24] = pt(hx - SW * 0.3, hy, 0.95); return p; };
    const feed = async ms => { const t0 = performance.now(); while (performance.now() - t0 < ms) { g.bodyFeed(body(), ASP, performance.now()); await raf(); } };
    BD.on = true; document.body.classList.add('bsense'); $('cam').hidden = false;
    await feed(1300); const cal = !!BD.cal; g.demoStart(); run(2.5); await feed(200); const lab = $('camt').textContent, pr0 = BD.presses;
    squat = 0.5; await feed(250);
    out['G 體感'] = { cal, lab, presses: BD.presses - pr0, on: DM.on, state: S.state, money: S.money };
    chk('G1 演示中體感的字', cal && /演示中/.test(lab)); chk('G2 蹲一下＝換我玩，不會投幣', !DM.on && BD.presses - pr0 === 1 && S.state === 'idle' && S.money === m2 && S.credits === 0);
    squat = 0; await feed(300); g.bodyStop(); document.body.classList.remove('bsense'); $('cam').hidden = true; }

  // ---- H 演示中換機台 ----
  g.demoStart(); run(6); const stMid = S.state;
  chk('H1 演示中可以換機台', g.setSize(other) === true && g.size === other && DM.on && S.money === 300 && S.state === 'idle' && g.balls.length === g.dims.NBALL);
  let des = 0, pv = S.state, stuck = 0, ts = 0; for (let i = 0; i < 240 * 90; i++) { g.tick(1 / 240); ts += 1 / 240; if (S.state !== pv) { if (S.state === 'descend') des++; pv = S.state; ts = 0; } if (ts > 31) stuck++; }
  chk('H2 新機台上繼續演示', des >= 3 && stuck === 0 && DM.on);
  const third = ['M', 'L', 'XL'].find(k => k !== home && k !== other);
  document.querySelector('#sizes button[data-k="' + third + '"]').click(); chk('H3 右上尺寸鈕也能換', g.size === third && DM.on && S.money === 300); run(20);
  g.setSize(other); run(8); g.demoStop();
  out['H 換機台後結束'] = { stMid, size: g.size, ...player() };
  chk('H4 停在別台：這台的保夾累計是 50', g.size === other && S.since === 50 && S.money === m2 && S.won === w2);
  g.setSize(home); chk('H5 換回原本那台：累計照舊', g.size === home && S.since === s2 && S.money === m2);

  // ---- I 結算後看演示 ----
  S.money = 10; S.since = 0; g.insertCoin(); g.aim(0, 0, 0); S.x = d.X1; S.y = d.Y1; g.pressGo(); toIdle();   // 故意瞄角落，不要夾到
  await wait(1200); const overA = { shown: !$('over').hidden, over: S.over, money: S.money, plays: $('oplays').textContent, won: $('owon').textContent };
  if (S.money === 0) {
    chk('I0 結算卡出來', overA.shown && overA.over);
    key('KeyP'); keyUp('KeyP'); chk('I1 結算後按 P 可以看演示', DM.on && $('over').hidden && !S.over && S.money === 300);
    run(40); chk('I2 演示照玩', DM.on && S.plays >= 2 && $('over').hidden);
    g.demoStop(); const overB = { shown: !$('over').hidden, over: S.over, money: S.money, plays: $('oplays').textContent, won: $('owon').textContent };
    chk('I3 結束後結算卡回來', same(overA, overB) && css('msg', 'display') === 'none'); await wait(1100); chk('I4 還是結算', !$('over').hidden && S.over);
    $('again').click(); chk('I5 再玩一次', !S.over && $('over').hidden && S.money === 300 && !DM.on);
    out['I 結算'] = { overA, overB };
  } else out['I 結算'] = '最後一次夾到了，零用錢沒歸零，這段略過';
  for (let k = 0; k < 6; k++) await raf();
  return JSON.stringify({ size: home, bad, out });
})()
