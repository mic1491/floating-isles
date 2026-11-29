// ================= story mode =================
// A skippable picture-book opening, short talks before / after each level and at the boss,
// and a finale with a choice and two endings. Pictures are in ART (see story_assets.py).
const STORY={steps:null,i:0,n:0,done:null,wait:0,sel:0,age:0,hud:false,touch:false};
const N=text=>({who:'narr',text}), B=text=>({who:'boss',text});
const H=(hoshi,luya,ahui)=>({who:'hero',text:{hoshi,luya,ahui}[G.hero]});
const pic=(img,text,o={})=>({who:'narr',img,text,auto:3.4,...o});
function introPages(){ const home={hoshi:'星屑星上，小星擦了一整晚，唯一的星星還是不亮。「那我就背著你，去把光找回來！」',
  luya:'苔光星的森林，只剩最後一棵樹還在發光。露芽摸摸樹幹：「撐住，我很快回來。」',
  ahui:'長尾星的信差阿彗，在郵袋最底下翻出一封蒙塵的信，收件人是史萊姆大王。「這封信，也該送到了。」'}[G.hero];
 return [pic('intro1','很久很久以前，星星群島的小星球，被看不見的「星根」串在一起。星光順著它流動，每顆星球都亮晶晶的。'),
  pic('intro2','直到某個晚上，史萊姆大王把星光一把一把地抓走了！'),
  pic('intro3','星根一天比一天暗。大家抬起頭，天空卻什麼也沒有。'),
  pic('home_'+G.hero,home,{fig:true,auto:4})]; }
const PRE=[
 ()=>[N('晴空草原。以前這裡的晚上，星光亮得可以看書。'), H('天上少了好多星星……跟著地上的星光走走看！','草在小聲說話：史萊姆往洞窟那邊去了。','送信要趕路！這片草原，我三分鐘跑完。')],
 ()=>[N('熔岩洞窟。星根從這裡鑽進地底，被燙得發紅。'), H('好熱！小心腳下，掉下去就糟了。','這裡沒有植物……我沒辦法回血，得小心一點。','熱氣撲臉！我煞車不靈，得提早停。')],
 ()=>[N('風車山谷。風裡帶著星光的味道，樹洞裡好像藏著秘密。'), H('風好大！抓著蒲公英應該能飛過去。','老樹說，有些樹洞通往別的地方。','順風！這種天氣最適合送信。')],
 ()=>[N('天空要塞。被偷走的星光，在塔頂堆成了一座小山。'), H('最後一關了。走吧，我的星星！','我聽見了，星根就在上面喘氣。','走了七十年的路，就剩這一段。')],
 ()=>[N('秘密星星寶庫。從前的守星人，把備用的星光藏在這裡。'), H('時間很短，能拿多少算多少！','好多星光……帶一些回去給森林。','限時取件？這個我最拿手！')]];
const POST=[
 ()=>[N('草叢裡掉著一塊星根碎片，微微亮了起來。'), H('亮了！背上的星星也暖暖的。','草在說謝謝。往前走吧，前面好熱。','碎片先收進郵袋。咦，上面有黏黏的腳印。')],
 ()=>[N('洞壁上刻著歪歪扭扭的一行字：「誰來陪我看星星」。'), H('是誰寫的呢……','石頭說，寫字的那一位哭了很久。','這個字跡，跟信封背面的好像。')],
 ()=>[N('雲層裂開，露出一座浮在空中的要塞。'), H('星光都被搬到上面去了！','森林，再等我一下。','收件地址到了。')],
 null,
 ()=>[N('寶庫的星光流回星根，天空亮起了一小塊。'), H('又多亮了幾顆！','苔光星應該看得到吧。','順路的好事，不收郵資。')]];
const POST_SECRET=()=>[N('樹洞深處，通往一座漂浮的寶庫！'), H('秘密通道！進去看看。','老樹沒騙我。','這條捷徑，地圖上可沒寫。')];
const bossTalk=()=>[B('誰准你們上來的！這些星星是我的！全部都是我的！'), H('星星是大家抬起頭一起看的！','你抓得越緊，它們就越暗啊。','有你的信！……好吧，先讓你冷靜一下。')];
function finale(){ const name=HERO().name;
 const deliver=G.hero==='ahui'?[H('','','大王，有你的信。寄件人寫著：「你的老朋友」。')]
  :[N('一道彗尾劃過天空。信差阿彗趕到，把一封蒙塵的信交到'+name+'手上：「幫我唸給大王聽。」')];
 return [N('史萊姆大王縮成小小一團，皇冠滾到了一邊。'), B('……反正，本來就沒有人要陪我看星星。'), ...deliver,
  {who:'narr',img:'letter',text:'「那年約好要一起看星星，我卻在半路迷了路。我還在找你。——你的老朋友」'},
  {who:'narr',img:'letter',text:name+'要怎麼做？',choice:[
   {t:'⭐ 帶著星光回家',go:()=>playStory(endHome(),()=>winGame('home'))},
   {t:'💌 邀大王一起看星星',go:()=>playStory(endTogether(),()=>winGame('together'))}]}]; }
const endHome=()=>[{...H('星光，我帶回去囉。','星光要回家了，森林也是。','信送到了。星光，順路帶走。'),img:'end_a'},
 pic('end_a','星根重新亮了起來。只是在遠遠的要塞上，還有一個小小的身影，一個人抬頭看著天空。',{auto:0})];
const endTogether=()=>[{...B('……那傢伙，還在找我？'),img:'end_b'},
 {...H('走吧，一起把星星掛回去。掛亮一點，對方才找得到你。','星根接起來了，你們的約定也接得起來。','回信我免費幫你送。先把星星掛亮一點！'),img:'end_b'},
 pic('end_b','那天晚上，整片星星群島亮得像白天。遠遠地，有一顆小星球對著大王眨了眨眼睛。',{auto:0})];

let BOSS_FACE=null; // a picture of the in-game boss, taken once for the dialogue box
function bossFace(){ if(BOSS_FACE) return BOSS_FACE; const sc=new THREE.Scene(); sc.background=new THREE.Color(0x5a2450);
 sc.add(new THREE.HemisphereLight(0xffffff,0x806080,.85)); const dl=new THREE.DirectionalLight(0xfff0e0,.6); dl.position.set(-2,3,4); sc.add(dl);
 const m=makeSlime(true); sc.add(m.g); const cam=new THREE.PerspectiveCamera(30,1,.1,20); cam.position.set(0,.75,2.5); cam.lookAt(0,.42,0);
 const S=Math.min(256,innerWidth,innerHeight), pr=renderer.getPixelRatio(); renderer.setViewport(0,0,S,S); renderer.setScissor(0,0,S,S); renderer.setScissorTest(true); renderer.render(sc,cam);
 const c=document.createElement('canvas'); c.width=c.height=192; c.getContext('2d').drawImage(renderer.domElement,0,renderer.domElement.height-S*pr,S*pr,S*pr,0,0,192,192);
 renderer.setScissorTest(false); renderer.setViewport(0,0,innerWidth,innerHeight); return BOSS_FACE=c.toDataURL(); }

function playStory(steps,done){ if(G.state!=='story'){ STORY.tune=Music.on?Music.id:null; STORY.hud=!$('#hud').classList.contains('hidden'); STORY.touch=!$('#touch').classList.contains('hidden'); }
 for(const id of ['#hud','#touch','#map','#card','#msg']) $(id).classList.add('hidden');
 Music.start('dream'); G.state='story'; STORY.steps=steps; STORY.done=done; $('#story').classList.remove('hidden'); I.hit={}; for(const k in I.down) I.down[k]=false; showStep(0); }
function showStep(i){ const s=STORY.steps[i]; STORY.i=i; STORY.n=0; STORY.wait=0; STORY.age=0; STORY.sel=0;
 const box=$('#story'), img=$('#stImg'), fig=$('#stFig'), face=$('#stFace');
 box.classList.toggle('pic',!!s.img);
 if(s.img){ if(img.dataset.k!==s.img){ img.dataset.k=s.img; img.src=ART[s.img]; img.style.setProperty('--px',(i%2?'2%':'-2%')); img.style.animation='none'; void img.offsetWidth; img.style.animation=''; } }
 else img.dataset.k='';
 fig.classList.toggle('hidden',!s.fig); if(s.fig) fig.src=ART['fig_'+G.hero];
 const speaker=s.who==='hero'?{name:HERO().name,color:HERO().color,face:ART['face_'+G.hero]}:s.who==='boss'?{name:'史萊姆大王',color:'#ff6a7a',face:bossFace()}:null;
 face.classList.toggle('hidden',!speaker); if(speaker) face.src=speaker.face;
 $('#stName').textContent=speaker?speaker.name:''; $('.stBox').style.setProperty('--c',speaker?speaker.color:'#8f86e8'); box.classList.toggle('narr',!speaker);
 $('#stText').textContent=''; $('#stChoice').innerHTML=''; $('#stNext').style.visibility='hidden'; }
function stepFull(){ const s=STORY.steps[STORY.i]; return STORY.n>=s.text.length; }
function revealed(){ const s=STORY.steps[STORY.i]; $('#stNext').style.visibility=s.choice?'hidden':'visible';
 if(s.choice&&!$('#stChoice').children.length) s.choice.forEach((c,k)=>{ const b=document.createElement('button'); b.className='btn'+(k?'':' sel'); b.textContent=c.t;
   b.onclick=e=>{ e.stopPropagation(); pickChoice(k); }; b.onpointerenter=()=>markChoice(k); $('#stChoice').appendChild(b); }); }
function markChoice(k){ STORY.sel=k; [...$('#stChoice').children].forEach((b,n)=>b.classList.toggle('sel',n===k)); }
function pickChoice(k){ const s=STORY.steps[STORY.i]; if(!s.choice||STORY.wait<.4) return; SFX.play('oneup'); s.choice[k].go(); }
function advanceStory(){ if(G.state!=='story'||STORY.age<.2) return; const s=STORY.steps[STORY.i];
 if(!stepFull()){ STORY.n=s.text.length; $('#stText').textContent=s.text; revealed(); return; }
 if(s.choice) return; SFX.play('select');
 if(STORY.i+1<STORY.steps.length) showStep(STORY.i+1); else endStory(); }
function skipStory(){ if(G.state!=='story') return; const c=STORY.steps.findIndex((s,k)=>s.choice&&k>=STORY.i); // never skips past a choice
 if(c>=0){ if(c!==STORY.i) showStep(c); STORY.n=STORY.steps[c].text.length; $('#stText').textContent=STORY.steps[c].text; revealed(); return; }
 endStory(); }
function endStory(){ STORY.key=null; $('#story').classList.add('hidden'); if(STORY.hud) $('#hud').classList.remove('hidden'); if(STORY.touch) $('#touch').classList.remove('hidden');
 G.state='storyEnd'; I.hit={}; if(STORY.tune) Music.start(STORY.tune); else Music.stop(); const f=STORY.done; STORY.done=null; f&&f(); }
function updStory(dt){ if(G.state!=='story') return; const s=STORY.steps[STORY.i]; STORY.age+=dt;
 if(!stepFull()){ STORY.n+=dt*28; $('#stText').textContent=s.text.slice(0,Math.floor(STORY.n)); if(stepFull()) revealed(); }
 else { STORY.wait+=dt; if(s.auto&&STORY.wait>s.auto){ if(STORY.i+1<STORY.steps.length) showStep(STORY.i+1); else endStory(); return; } }
 if(s.choice&&stepFull()){ if(I.hit.left||I.hit.right){ markChoice(1-STORY.sel); SFX.play('select'); } else if(I.hit.jump||I.hit.enter) pickChoice(STORY.sel); }
 else if(I.hit.jump||I.hit.enter) advanceStory();
 I.hit={}; }
$('#story').addEventListener('click',()=>{ SFX.init(); advanceStory(); });
$('#stHome').onclick=e=>{ e.stopPropagation(); e.currentTarget.blur(); goHome(); };
$('#stSkip').onclick=e=>{ e.stopPropagation(); e.currentTarget.blur(); skipStory(); };
