// 整場自動玩到零用錢花完（保夾中的免費次數也會玩完）。網址後面加 #size=L 或 #size=XL 換尺寸（不加就是標準台）。
(async () => {
  const g = window.__game, S = g.S; document.getElementById('help').hidden = true; g.DBG.paused = true;
  const hp = new URLSearchParams(location.hash.slice(1)), size = hp.get('size'), pSecond = +(hp.get('second') || 0), pBad = +(hp.get('bad') || 0);   // #second=0.5：每次有 50% 機率在下降途中隨機高度二收；#bad=0.9：每次有 90% 機率故意瞄歪（用來逼出保夾）
  if (size) g.resetOn(size); else g.reset();
  const d = g.dims, won0 = S.won, n0all = g.balls.length;
  let plays = 0, restock = 0, stuck = 0, strongUsed = 0, wonSeq = '', maxSec = 0, slips = 0, minClear = 1e9, held = 0, sec = 0, secHeld = 0, secWon = 0, early = 0, free = 0, freeCharged = 0, freeMax = 0, freeRun = 0, fpPrev = S.freePlays;
  const alive = () => g.balls.filter(b => !b.gone && !b.won);
  while (S.money >= 10 || S.credits > 0 || S.state !== 'idle' || S.since >= 100) {
    if (S.state === 'idle') g.insertCoin();
    const wasFree = S.freePlays > fpPrev; fpPrev = S.freePlays;   // 保夾中自動接著夾的那幾次（遊戲自己記的免費次數）
    if (wasFree) { free++; freeRun++; freeMax = Math.max(freeMax, freeRun); } else freeRun = 0;
    if (S.state !== 'play') { stuck++; break; }
    const live = alive(), reach = live.map((b, i) => [b, i]).filter(([b]) => b.x > d.X0 - 11 && b.x < d.X1 + 11 && b.y > d.Y0 - 7 && b.y < d.Y1 + 10);
    const pick = reach.length ? reach[Math.floor(Math.random() * reach.length)][1] : 0, a = Math.random() * 6.283, off = Math.random() < pBad ? 150 * d.CS : Math.random() * 24 * d.CS;
    g.aim(pick, off * Math.cos(a), off * Math.sin(a)); if (S.strong) strongUsed++; const w0 = S.won, n0 = live.length;
    const dC = g.dmaxAt(0), dO = g.dmaxAt(d.OPEN), tgt = Math.random() < pSecond ? dC - 70 * d.CS + Math.random() * (dO - dC + 70 * d.CS) : 1e9;
    g.pressGo(); let n = 0, wasHeld = false, pressed = false;
    for (; n < 240 * 40; n++) {
      g.tick(1 / 240);
      if (!pressed && S.state === 'descend' && S.t > 0.11 && S.d >= tgt) { g.pressGo(); pressed = true; }
      const b = S.held;
      if (b) { wasHeld = true;   // 夾著的獎品經過洞口擋板時，底部離擋板頂多高
        if (b.x - b.r < d.HOLE_X && b.x + b.r > d.HOLE_X - 4 && b.y - b.r < d.HOLE_Y + 4) minClear = Math.min(minClear, b.z - b.r - d.FTOP); }
      if (S.state === 'idle' || (S.state === 'play' && n > 10)) break;
    }
    if (n >= 240 * 40) { stuck++; break; }
    if (wasHeld) held++;
    if (S.second) { sec++; if (wasHeld) secHeld++; if (S.won > w0) secWon++; if (S.early) early++; }
    maxSec = Math.max(maxSec, n / 240); plays++; wonSeq += S.won > w0 ? 'O' : (S.slipped ? 's' : '.'); if (S.slipped) slips++;
    if (alive().length > n0) restock++;
    if (plays > 300) break;
  }
  freeCharged = (300 - S.money) / 10 - (plays - free);   // 花掉的錢應該剛好等於「不是免費的次數 × 10 元」
  await new Promise(r => setTimeout(r, 1400));
  const left = g.balls.filter(b => !b.gone);
  const oob = left.filter(b => !isFinite(b.x) || Math.abs(b.x) > d.WX + 5 || b.y < 0 || b.y > d.WY1 + 5 || b.z < d.ZFL - 400 || b.z > d.ZFL + 800).length;
  const unreach = left.filter(b => b.x < d.X0 - 15 || b.x > d.X1 + 15 || b.y < d.Y0 - 15 || b.y > d.Y1 + 15).length;
  return JSON.stringify({ size: g.size, start: n0all, earlyWon: won0, plays, won: S.won, money: S.money, wonSeq, held, slips, 二收: pSecond ? { 次數: sec, 夾起: secHeld, 出貨: secWon, 提示收太高: early } : undefined, strongUsed, 保夾免費次數: free, 免費卻扣錢: freeCharged, 最多連續免費: freeMax, restock, stuck, maxSec: +maxSec.toFixed(1), minClear: minClear > 1e8 ? null : Math.round(minClear), left: left.length, unreach, oob, over: S.over, overShown: !document.getElementById('over').hidden, bagIcons: document.getElementById('bag').children.length, oplays: document.getElementById('oplays').textContent });
})()
