// 音量：量背景音樂和音效送到喇叭前的大小（無畫面 Chrome 也量得到，不用真的出聲）。
// 音樂自己一軌（BG），這裡把那一軌先調回 1 倍當「原本的音量」來比。
(async () => {
  const g = window.__game; document.getElementById('help').hidden = true; g.DBG.paused = true;
  const sleep = ms => new Promise(r => setTimeout(r, ms)), bad = [], out = {}, r4 = x => Math.round(x * 1e4) / 1e4;
  const chk = (n, ok, v) => { if (!ok) bad.push(v === undefined ? n : n + ' → ' + JSON.stringify(v)); };
  g.audioInit();
  for (let i = 0; i < 100 && g.audio.AC && g.audio.AC.state !== 'running'; i++) await sleep(50);
  const { AC, MG, BG } = g.audio;
  chk('聲音有開', AC && AC.state === 'running', AC && AC.state);
  if (!AC || AC.state !== 'running') return JSON.stringify({ bad });
  out.設定 = { 音樂軌倍率: r4(BG.gain.value), 總音量: r4(MG.gain.value), BGM_VOL: g.audio.BGM_VOL };
  chk('音樂軌預設就是 BGM_VOL', BG.gain.value === g.audio.BGM_VOL);
  const tap = n => { const a = AC.createAnalyser(); a.fftSize = 2048; n.connect(a); return a; }, aM = tap(MG), buf = new Float32Array(2048);
  // 每 15 毫秒看一次最近 43 毫秒的波形，記最大值和平均能量
  const meas = async ms => { let pk = 0, sq = 0, n = 0; const t1 = performance.now() + ms;
    while (performance.now() < t1) { aM.getFloatTimeDomainData(buf); for (let i = 0; i < buf.length; i++) { const v = Math.abs(buf[i]); if (v > pk) pk = v; sq += v * v; } n += buf.length; await sleep(15); }
    return { peak: r4(pk), rms: r4(Math.sqrt(sq / n)), dB: Math.round(200 * Math.log10(Math.sqrt(sq / n) + 1e-9)) / 10 }; };
  const LOOP = 12300;   // 音樂一輪 64 格 × 0.19 秒
  BG.gain.value = 1; await sleep(500); out.音樂_原本 = await meas(LOOP);
  BG.gain.value = g.audio.BGM_VOL; await sleep(500); out.音樂_現在 = await meas(LOOP);
  out.音樂變大幾倍 = { peak: r4(out.音樂_現在.peak / out.音樂_原本.peak), rms: r4(out.音樂_現在.rms / out.音樂_原本.rms) };
  chk('音樂有變大（平均能量約 BGM_VOL 倍）', Math.abs(out.音樂_現在.rms / out.音樂_原本.rms - g.audio.BGM_VOL) < 0.6, out.音樂變大幾倍);
  // 靜音
  g.mute(); await sleep(300); out.靜音 = await meas(1200); chk('靜音後沒聲音', out.靜音.peak < 1e-4, out.靜音);
  g.mute(); await sleep(100); chk('取消靜音後總音量回來', Math.abs(MG.gain.value - 0.6) < 1e-6 && !g.audio.muted, MG.gain.value);
  // 音效不經過音樂軌：把音樂軌關到 0，音效應該和以前一樣大
  BG.gain.value = 0; await sleep(700); out.音樂軌關掉 = await meas(600); chk('音樂軌關掉就沒有音樂', out.音樂軌關掉.peak < 1e-4, out.音樂軌關掉);
  const one = async (n, ms) => { g.sfx(n); return (await meas(ms)).peak; };
  out.音效 = { 投幣: await one('coin', 500), 夾到: await one('win', 1300), 碰撞: await one('clack', 300), 下爪: await one('drop', 700), 抓住: await one('grab', 400), 沒夾到: await one('fail', 600), 按鈕: await one('btn', 250) };
  chk('投幣音效和以前一樣（約 0.09×0.6）', Math.abs(out.音效.投幣 - 0.054) < 0.012, out.音效.投幣);
  // 全部疊在一起也不破音
  BG.gain.value = g.audio.BGM_VOL; await sleep(400);
  let worst = 0; for (let k = 0; k < 6; k++) { g.sfx('win'); g.sfx('clack'); g.sfx('coin'); g.sfx('grab'); const m = await meas(700); if (m.peak > worst) worst = m.peak; }
  out.音樂加四種音效同時響的最大值 = r4(worst); chk('全部疊在一起不破音（< 1）', worst < 0.9, worst);
  out.音樂比投幣音效 = r4(out.音樂_現在.peak / out.音效.投幣);
  return JSON.stringify({ bad, out });
})()
