(async()=>{for(let k=0;k<40;k++)await new Promise(r=>requestAnimationFrame(r));return 'help shown='+!document.getElementById('help').hidden;})()
