(async()=>{const g=window.__game,S=g.S;document.getElementById('help').hidden=true;g.DBG.paused=true;g.reset();g.insertCoin();
const live=g.balls.filter(b=>!b.gone);let best=null,bd=-1;for(let x=-60;x<=250;x+=20)for(let y=170;y<=500;y+=20){let m=1e9;for(const b of live)m=Math.min(m,Math.hypot(b.x-x,b.y-y));if(m>bd){bd=m;best=[x,y];}}
S.x=best[0];S.y=best[1];for(let k=0;k<40;k++)await new Promise(r=>requestAnimationFrame(r));return JSON.stringify({best,bd:Math.round(bd)});})()
