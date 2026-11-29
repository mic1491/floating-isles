// ================= music =================
// Three tunes written for the game (source: music/music.js, auditioned in music/audition.html):
// bright = title, map and sunny levels; dream = story, caves and clouds; hero = the boss.
const TUNES=(()=>{
const hz=m=>440*Math.pow(2,(m-69)/12);
// chords as MIDI notes around the middle of the keyboard
const C={C:[60,64,67],G:[55,59,62],Am:[57,60,64],F:[53,57,60],Em:[52,55,59],Bb:[58,62,65],Dm:[62,65,69],Gm:[55,58,62],A:[57,61,64]};
// each bar is a list of [note, length in eighths]; 0 is a rest. Bars 1-8 are the verse, 9-16 the chorus.
const SONGS=[
{id:'bright',name:'1　輕快版',color:'#ffd23f',tempo:128,swing:.09,
 text:'像出門冒險的早晨：木琴和音樂盒、彈跳的低音、拍手節奏。最容易跟著哼。',
 chords:'C G Am F C G F C F G Em Am F G C G',
 mel:[[[79,1],[76,1],[79,1],[84,2],[83,1],[79,2]],[[81,1],[79,1],[74,2],[79,2],[0,2]],[[76,1],[81,1],[84,1],[84,2],[83,1],[81,2]],[[79,1],[81,1],[77,2],[72,2],[0,2]],
  [[79,1],[76,1],[79,1],[84,2],[83,1],[79,2]],[[81,1],[83,1],[86,2],[83,2],[79,2]],[[81,1],[84,1],[81,1],[77,2],[79,1],[81,2]],[[84,4],[79,2],[0,2]],
  [[81,2],[81,1],[84,1],[86,2],[84,2]],[[83,2],[83,1],[86,1],[88,2],[86,2]],[[88,1],[86,1],[83,2],[79,2],[83,2]],[[84,3],[81,1],[76,4]],
  [[77,1],[81,1],[84,1],[81,1],[86,2],[84,2]],[[79,1],[83,1],[86,1],[83,1],[88,2],[86,2]],[[84,2],[88,1],[86,1],[84,2],[79,2]],[[83,2],[81,1],[79,1],[74,2],[0,2]]]},
{id:'dream',name:'2　夢幻版',color:'#8fd8ff',tempo:86,swing:0,
 text:'像坐在小星球上看星空：音樂盒主旋律、豎琴分解和弦、柔和的鋪底和回音。溫柔、有故事感。',
 chords:'F Am Bb C Dm Am Bb C Bb C Am Dm Gm C F C',
 mel:[[[81,2],[84,2],[89,3],[88,1]],[[88,2],[84,2],[81,4]],[[82,2],[86,2],[89,3],[86,1]],[[84,4],[79,2],[0,2]],
  [[81,2],[86,2],[89,3],[91,1]],[[88,3],[84,1],[88,4]],[[86,2],[82,2],[77,2],[82,2]],[[84,6],[0,2]],
  [[89,3],[86,1],[82,2],[86,2]],[[88,3],[84,1],[79,2],[84,2]],[[84,2],[88,2],[93,3],[88,1]],[[89,4],[86,4]],
  [[82,2],[86,2],[91,2],[89,2]],[[88,2],[84,2],[79,2],[88,2]],[[89,4],[84,4]],[[79,2],[84,2],[76,2],[0,2]]]},
{id:'hero',name:'3　熱血版',color:'#ff8a4c',tempo:150,swing:0,
 text:'像要去挑戰大王：響亮的號角主旋律、有力的鼓和奔跑的低音。最刺激。',
 chords:'Dm Bb C Dm Dm Bb C A F C Dm Bb F C Bb A',
 mel:[[[74,1],[74,1],[81,2],[77,1],[81,1],[86,2]],[[82,2],[77,1],[82,1],[86,2],[82,2]],[[84,2],[79,1],[84,1],[88,2],[84,2]],[[86,4],[81,2],[0,2]],
  [[74,1],[74,1],[81,2],[77,1],[81,1],[86,2]],[[82,2],[77,1],[82,1],[86,2],[82,2]],[[84,1],[86,1],[88,2],[86,1],[84,1],[79,2]],[[81,2],[85,2],[88,3],[0,1]],
  [[89,2],[89,1],[88,1],[86,2],[84,2]],[[88,2],[88,1],[86,1],[84,2],[79,2]],[[86,2],[86,1],[84,1],[81,2],[77,2]],[[82,3],[84,1],[86,4]],
  [[84,1],[86,1],[89,2],[86,1],[84,1],[81,2]],[[79,1],[81,1],[84,2],[88,2],[91,2]],[[89,2],[86,2],[82,2],[86,2]],[[85,2],[88,2],[81,2],[0,2]]]}
];

// ---- instruments ----
function makeBand(ctx,out){
 const master=ctx.createGain(); const comp=ctx.createDynamicsCompressor(); comp.threshold.value=-16; comp.ratio.value=4; comp.attack.value=.004; comp.release.value=.2;
 const trim=ctx.createGain(); trim.gain.value=.8; master.connect(comp); comp.connect(trim); trim.connect(out);
 // a small hall made from decaying noise
 const len=Math.floor(ctx.sampleRate*1.8), ir=ctx.createBuffer(2,len,ctx.sampleRate); let seed=7; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
 for(let c=0;c<2;c++){ const d=ir.getChannelData(c); for(let i=0;i<len;i++) d[i]=(rnd()*2-1)*Math.pow(1-i/len,2.6); }
 const verb=ctx.createConvolver(); verb.buffer=ir; const wet=ctx.createGain(); wet.gain.value=.22; verb.connect(wet); wet.connect(master);
 const noise=ctx.createBuffer(1,ctx.sampleRate,ctx.sampleRate); { const d=noise.getChannelData(0); for(let i=0;i<d.length;i++) d[i]=rnd()*2-1; }
 function env(t,peak,attack,decay,send=0){ const g=ctx.createGain(); g.gain.setValueAtTime(.0001,t); g.gain.linearRampToValueAtTime(peak,t+attack); g.gain.exponentialRampToValueAtTime(.0001,t+attack+decay); g.connect(master); if(send){ const s=ctx.createGain(); s.gain.value=send; g.connect(s); s.connect(verb); } return g; }
 function osc(type,f,t,end,to,detune=0){ const o=ctx.createOscillator(); o.type=type; o.frequency.setValueAtTime(f,t); o.detune.value=detune; o.connect(to); o.start(t); o.stop(end+.05); return o; }
 function hiss(t,dur,peak,type,freq,send=0){ const s=ctx.createBufferSource(); s.buffer=noise; const f=ctx.createBiquadFilter(); f.type=type; f.frequency.value=freq; const g=env(t,peak,.002,dur,send); s.connect(f); f.connect(g); s.start(t,rnd()*.5); s.stop(t+dur+.05); }
 return {
  box(m,t,v){ const f=hz(m); osc('sine',f,t,t+1.4,env(t,v,.003,1.3,.7)); osc('sine',f*3.01,t,t+.5,env(t,v*.22,.002,.4,.5)); osc('triangle',f*2,t,t+.7,env(t,v*.18,.002,.6,.4)); },
  marimba(m,t,v){ const f=hz(m); osc('sine',f,t,t+.5,env(t,v,.004,.42,.3)); osc('sine',f*3.9,t,t+.12,env(t,v*.3,.002,.08,.1)); osc('triangle',f,t,t+.25,env(t,v*.35,.004,.2)); },
  horn(m,t,v,dur){ const f=hz(m), lp=ctx.createBiquadFilter(); lp.type='lowpass'; lp.frequency.setValueAtTime(f*1.6,t); lp.frequency.linearRampToValueAtTime(f*4.2,t+.07); lp.frequency.linearRampToValueAtTime(f*2.4,t+dur);
   const g=ctx.createGain(); g.gain.setValueAtTime(.0001,t); g.gain.linearRampToValueAtTime(v,t+.025); g.gain.setValueAtTime(v*.8,t+Math.max(.03,dur-.05)); g.gain.exponentialRampToValueAtTime(.0001,t+dur+.08); lp.connect(g); g.connect(master); const s=ctx.createGain(); s.gain.value=.35; g.connect(s); s.connect(verb);
   const lfo=ctx.createOscillator(), depth=ctx.createGain(); lfo.frequency.value=5.6; depth.gain.setValueAtTime(0,t); depth.gain.linearRampToValueAtTime(9,t+Math.min(.4,dur)); lfo.connect(depth); lfo.start(t); lfo.stop(t+dur+.15);
   for(const d of [-7,7]){ const o=osc('sawtooth',f,t,t+dur+.1,lp,undefined,d); depth.connect(o.detune); } },
  pad(notes,t,dur,v){ for(const m of notes) for(const d of [-8,8]){ const g=ctx.createGain(); g.gain.setValueAtTime(.0001,t); g.gain.linearRampToValueAtTime(v,t+dur*.35); g.gain.linearRampToValueAtTime(.0001,t+dur*1.1); g.connect(master); const s=ctx.createGain(); s.gain.value=.5; g.connect(s); s.connect(verb); osc('triangle',hz(m),t,t+dur*1.1,g,undefined,d); } },
  bass(m,t,dur,v){ const f=hz(m); osc('triangle',f,t,t+dur,env(t,v,.008,dur)); osc('sine',f/2,t,t+dur,env(t,v*.55,.008,dur*.9)); },
  kick(t,v){ const g=env(t,v,.002,.17); const o=osc('sine',150,t,t+.2,g); o.frequency.exponentialRampToValueAtTime(45,t+.14); },
  snare(t,v){ hiss(t,.13,v,'bandpass',1900,.25); osc('triangle',190,t,t+.09,env(t,v*.5,.002,.07)); },
  clap(t,v){ for(const d of [0,.012,.024]) hiss(t+d,.07,v*.7,'bandpass',1300,.3); },
  hat(t,v){ hiss(t,.035,v,'highpass',7500); },
  cymbal(t,v){ hiss(t,.9,v,'highpass',5200,.4); }
 };
}

// ---- arrangements: everything one eighth-note step plays ----
function playStep(band,S,step,t,e){ const bar=Math.floor(step/8)%16, i=step%8, ch=C[S.chords.split(' ')[bar]], root=ch[0], chorus=bar>=8;
 // melody
 let at=0; for(const [m,len] of S.mel[bar]){ if(at===i&&m){ if(S.id==='bright'){ band.marimba(m,t,.3); if(chorus) band.box(m+12,t,.07); }
    else if(S.id==='dream'){ band.box(m,t,.24); if(chorus) band.box(m-12,t+.012,.09); } else { band.horn(m,t,.085,len*e*.92); if(chorus) band.horn(m-12,t,.05,len*e*.9); } } at+=len; }
 if(S.id==='bright'){
  if(i%2===0) band.bass(root-24+(i===2||i===6?7:0),t,e*1.2,.3);
  if(i%2===1) for(const m of ch) band.marimba(m+12,t,.045);
  if(i===0||i===4) band.kick(t,.45); if(i===2||i===6) (chorus?band.clap:band.snare)(t,.2); band.hat(t,i%2?.05:.025);
  if(chorus) band.box([0,1,2,1,2,1,2,1].map(k=>ch[k])[i]+24,t,.035);
  if(i===0&&(bar===0||bar===8)) band.cymbal(t,.07);
 } else if(S.id==='dream'){
  if(i===0){ band.pad(ch.map(m=>m),t,e*8,.028); band.bass(root-12,t,e*5,.16); } if(i===5) band.bass(root-5,t,e*2.5,.09);
  const harp=[ch[0],ch[1],ch[2],ch[0]+12,ch[1]+12,ch[0]+12,ch[2],ch[1]]; band.box(harp[i]+12,t,chorus?.06:.045);
  if(chorus){ if(i===0) band.kick(t,.18); if(i===4) hat2(band,t); if(i%2===1) band.hat(t,.016); }
 } else {
  band.bass(root-24+(i%2?12:0),t,e*.85,.26);
  if(i===0||i===3||i===4) band.kick(t,.55); if(i===2||i===6) band.snare(t,.34); band.hat(t,i%2?.07:.045);
  if(i===0) band.pad(ch,t,e*8,.022);
  if(chorus&&(i===0||i===3||i===6)) for(const m of ch) band.horn(m,t,.022,e*1.4);
  if(i===0&&bar%4===0) band.cymbal(t,.11);
  if((bar===7||bar===15)&&i>=4){ band.snare(t,.12+i*.03); band.snare(t+e/2,.1+i*.02); }
 }
}
function hat2(band,t){ band.snare(t,.05); }

return {SONGS,makeBand,playStep}; })();
const Music={id:null,song:null,step:0,next:0,on:false,timer:null,speed:1,band:null,
 // level themes and old names map onto the three tunes; asking for the tune already chosen carries on where it was
 NAMES:{grass:'bright',cave:'dream',sky:'bright',boss:'hero',bright:'bright',dream:'dream',hero:'hero'},
 start(name){ const id=this.NAMES[name]||'bright'; this.speed=1; if(id!==this.id){ this.id=id; this.song=TUNES.SONGS.find(s=>s.id===id); this.step=0; }
  if(!SFX.ctx||this.on) return; this.band=this.band||TUNES.makeBand(SFX.ctx,SFX.music); this.next=SFX.ctx.currentTime+0.08; this.on=true; if(!this.timer) this.timer=setInterval(()=>this.tick(),30); },
 stop(){ this.on=false; },
 tick(){ if(!this.on||!SFX.ctx||!this.song) return; const e=60/(this.song.tempo*this.speed)/2, now=SFX.ctx.currentTime;
  if(this.next<now-.3) this.next=now+.05; // after the page was asleep, carry on from now instead of catching up
  while(this.next<now+0.2){ TUNES.playStep(this.band,this.song,this.step%128,this.next+(this.step%2?this.song.swing*e:0),e); this.next+=e; this.step++; } }
};
// which tune fits the place the player is standing in
const levelMusic=()=>G.bossOn&&G.boss&&!G.boss.dead?'boss':G.area&&(G.area[2]==='cloud'||G.area[2]==='crystal')?'dream':G.theme.music;
addEventListener('pointerdown',()=>{ SFX.init(); if(G.state==='title') Music.start('bright'); });

