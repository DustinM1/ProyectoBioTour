/* =====================================================================
   BioTour · comportamiento del diseño del equipo.
   Las piezas marcadas "del prototipo" están copiadas de biotour_claro.html (4 dic).
   Lo demás es lo mínimo para que funcione con Django (rutas reales en vez de #ficha, etc.).
   ===================================================================== */
(()=>{
'use strict';
/* ---- del prototipo: utilidades, íconos y avisos ---- */
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const P={search:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',heart:'<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',user:'<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',menu:'<path d="M4 7h16M4 12h16M4 17h16"/>',mount:'<path d="m3 19 6-10 4 6 2-3 6 7z"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',home:'<path d="m4 11 8-7 8 7v9h-5v-6H9v6H4z"/>',cal:'<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',bed:'<path d="M3 18V8M3 14h18v4M21 14v-3a3 3 0 0 0-3-3h-7v6"/><circle cx="7" cy="11" r="2"/>',hike:'<circle cx="13" cy="4.5" r="1.8"/><path d="m10 21 2-6 3 3v3M9 12l2-4 4 2 2 3M8 9l-2 6"/>',tag:'<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.3"/>',arrow:'<path d="M5 12h14m-5-5 5 5-5 5"/>',share:'<circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="m8.2 10.8 7.6-3.6M8.2 13.2l7.6 3.6"/>',wave:'<path d="M3 9c3-2 6 2 9 0s6-2 9 0M3 15c3-2 6 2 9 0s6-2 9 0"/>',snow:'<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9"/>',hot:'<path d="M8 4c-2 3 2 4 0 7M12 4c-2 3 2 4 0 7M16 4c-2 3 2 4 0 7M4 16c3 0 3 3 8 3s5-3 8-3"/>',leaf:'<path d="M5 19c0-9 6-14 15-14 0 9-5 15-14 15zM5 19l8-8"/>',tent:'<path d="m3 20 9-15 9 15zM12 5v15M9 20l3-5 3 5"/>',users:'<circle cx="9" cy="8" r="3.2"/><path d="M3 20c1-3.5 3.3-5 6-5s5 1.5 6 5"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.5c2.5 0 4.2 1.4 5 4"/>',left:'<path d="m15 5-7 7 7 7"/>',right:'<path d="m9 5 7 7-7 7"/>',check:'<path d="m5 12 4.5 4.5L19 7"/>',pin:'<path d="M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z"/><circle cx="12" cy="10" r="2.2"/>',upload:'<path d="M12 16V4m-5 5 5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',inbox:'<path d="M3 13h5l1.5 3h5L16 13h5M5 5h14l2 8v6H3v-6z"/>',edit:'<path d="M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4"/>',grid:'<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',alert:'<path d="M12 4 2.5 20h19z"/><path d="M12 10v4M12 17h.01"/>',x:'<path d="M6 6l12 12M18 6 6 18"/>',ig:'<rect x="4" y="4" width="16" height="16" rx="4.5"/><circle cx="12" cy="12" r="3.6"/><circle cx="17" cy="7" r=".6"/>',tt:'<path d="M14 4v10.5a3.5 3.5 0 1 1-3.5-3.5"/><path d="M14 4c.5 2.6 2.3 4 5 4.2"/>',plus:'<path d="M12 5v14M5 12h14"/>',sliders:'<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',copy:'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',reset:'<path d="M4 12a8 8 0 1 0 2.4-5.7M4 4v4h4"/>',eye:'<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',down:'<path d="m6 9 6 6 6-6"/>'};
Object.assign(P,{car:'<path d="M4 13l2-5h12l2 5v4H4z"/><path d="M6 17v2M18 17v2M4 13h16"/><circle cx="8" cy="15" r=".6"/><circle cx="16" cy="15" r=".6"/>',wifi:'<path d="M2 9a15 15 0 0 1 20 0M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0"/><circle cx="12" cy="19.5" r=".8"/>',drop:'<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>',sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'});

const svg=n=>`<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n]||''}</svg>`;
const paint=(root=document)=>$$('[data-i]',root).forEach(el=>{if(!el.dataset.done){el.insertAdjacentHTML('afterbegin',svg(el.dataset.i));el.dataset.done=1}});
const toast=t=>{let box=$('#toasts');if(!box){box=document.createElement('div');box.className='toasts';box.id='toasts';box.setAttribute('aria-live','polite');document.body.append(box)}const d=document.createElement('div');d.className='toast';d.innerHTML=svg('check')+'<span></span>';d.lastChild.textContent=t;box.append(d);setTimeout(()=>{d.style.transition='opacity .3s';d.style.opacity=0;setTimeout(()=>d.remove(),320)},2600)};
document.addEventListener('click',e=>{const b=e.target.closest('[data-toast]');if(b)toast(b.dataset.toast)});
const RMQ=matchMedia('(prefers-reduced-motion: reduce)').matches;let reduce=false;
reduce=RMQ;
paint();

/* ---- del prototipo: ilustraciones de relleno cuando un espacio no tiene foto real ---- */
const PALS={
 bosque:{sky:['#cfe0d3','#eef1e6'],sun:'#fff6d8',r:['#a8c2b0','#77997f','#456b55','#1f3d2f'],t:'#132a1f'},
 amanecer:{sky:['#f0a865','#f9e0b6'],sun:'#fff2d2',r:['#c99b7e','#8d7262','#504b3e','#23291f'],t:'#141912'},
 nieve:{sky:['#9fbcd1','#e9f0f4'],sun:'#ffffff',r:['#cfdbe4','#97adbc','#5e7787','#2b3d46'],t:'#1c2a2f',snow:1},
 rio:{sky:['#b6d3cf','#eef2e8'],sun:'#fffbe8',r:['#9cbcb1','#629080','#386351','#193628'],t:'#0f231a',water:'#4f8790'},
 atardecer:{sky:['#5f466a','#ee935c'],sun:'#ffd59e',r:['#7d5d6c','#523f51','#2f2834','#18151b'],t:'#0e0c11'},
 noche:{sky:['#0d1b22','#2f5052'],sun:'#e9efe0',r:['#2c4447','#1f3437','#142427','#0a1416'],t:'#050b0c'}
};
let scnN=0;
const pickPal=el=>{if(el.dataset.pal)return el.dataset.pal;const c=el.closest('[data-open],.slide,.fs,.t,.c-o,.hz-s,.cph,.pc,.rc,.pcard,.cc')||el;const t=(el.textContent+' '+c.textContent).toLowerCase();
 if(/nieve|invierno/.test(t))return'nieve';if(/río|rio |kayak|lago|paseo/.test(t))return'rio';if(/camping/.test(t))return'atardecer';if(/refugio/.test(t))return'noche';if(/trekking|actividad|aventura|panorama/.test(t))return'amanecer';if(/cabaña|alojamiento|portada|lugar/.test(t))return'bosque';return['bosque','rio','amanecer','nieve','atardecer'][scnN%5]};
function scene(pal,seed){const P2=PALS[pal]||PALS.bosque;let s=seed*9301+49297;const R=()=>(s=(s*16807)%2147483647)/2147483647;R();R();
 const W=400,H=260,id='s'+seed+Math.floor(R()*1e6);let g=`<defs><linearGradient id="${id}k" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${P2.sky[0]}"/><stop offset="1" stop-color="${P2.sky[1]}"/></linearGradient><radialGradient id="${id}u"><stop offset="0" stop-color="${P2.sun}" stop-opacity=".95"/><stop offset=".25" stop-color="${P2.sun}" stop-opacity=".55"/><stop offset="1" stop-color="${P2.sun}" stop-opacity="0"/></radialGradient><linearGradient id="${id}m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>`;
 g+=`<rect width="${W}" height="${H}" fill="url(#${id}k)"/>`;const sx=60+R()*280,sy=50+R()*50;g+=`<circle cx="${sx}" cy="${sy}" r="70" fill="url(#${id}u)"/><circle cx="${sx}" cy="${sy}" r="${9+R()*6}" fill="${P2.sun}"/>`;
 const lay=[[95,70,7,1],[135,55,9,1],[170,45,12,0],[205,30,14,0]];let near=null;
 lay.forEach(([y,a,n,jag],k)=>{const pts=[];for(let i=0;i<=n;i++)pts.push([i*W/n+(i&&i<n?(R()-.5)*W/n*.5:0),y-R()*a]);let d=`M0 ${H}L0 ${pts[0][1]}`;
  for(let i=1;i<pts.length;i++){const[x0,y0]=pts[i-1],[x1,y1]=pts[i];if(jag)d+=`L${x1} ${y1}`;else d+=`Q${(x0+x1)/2} ${Math.min(y0,y1)-a*.25} ${x1} ${y1}`}
  d+=`L${W} ${H}Z`;g+=`<path d="${d}" fill="${P2.r[k]}"/>`;
  if(k===0&&P2.snow){g+=`<clipPath id="${id}c"><path d="${d}"/></clipPath><rect clip-path="url(#${id}c)" width="${W}" height="${y-a*.45}" fill="#fff" opacity=".9"/>`}
  if(k===1)g+=`<rect y="${y-30}" width="${W}" height="70" fill="url(#${id}m)"/>`;if(k===3)near=pts});
 if(P2.water){g+=`<rect y="${H*.8}" width="${W}" height="${H*.2}" fill="${P2.water}"/>`;for(let i=0;i<7;i++){const y=H*.82+R()*H*.16,x=R()*W;g+=`<rect x="${x}" y="${y}" width="${20+R()*60}" height="1.4" fill="#fff" opacity=".35"/>`}}
 const yAt=x=>{for(let i=1;i<near.length;i++)if(x<=near[i][0]){const[a,b]=[near[i-1],near[i]];return a[1]+(b[1]-a[1])*(x-a[0])/((b[0]-a[0])||1)}return near[near.length-1][1]};
 for(let x=-5;x<W+5;x+=6+R()*16){if(R()<.35)continue;const y=yAt(Math.max(0,Math.min(W,x)))+6+R()*6,h=18+R()*30,w=h*.32;g+=`<path d="M${x} ${y-h}L${x-w} ${y}L${x+w} ${y}Z M${x} ${y-h*.7}L${x-w*1.2} ${y-h*.15}L${x+w*1.2} ${y-h*.15}Z" fill="${P2.t}"/>`}
 return `<svg class="scn" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${g}</svg>`}
const SCN_SEL='.ph,.mos .img,.fade .img,.c-o .img,.hero .bgp,.hz .img,.cimg,.arch,.hc-bg,.nj-bg';
function scenify(root=document){$$(SCN_SEL,root).forEach(el=>{if(el.dataset.sc||el.hasAttribute('data-noscene'))return;el.dataset.sc=1;scnN++;el.insertAdjacentHTML('afterbegin',scene(pickPal(el),scnN*7+(el.textContent.length||3)))})}

scenify();

/* ---- tema claro u oscuro y letra más grande (se recuerdan en este navegador) ---- */
const raiz=document.documentElement;
const leer=k=>{try{return localStorage.getItem(k)}catch(e){return null}};
const guardar=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
const pintarBotones=()=>{const osc=raiz.dataset.theme==='dark',gr=raiz.classList.contains('letra-grande');
  $$('[data-tema-btn]').forEach(b=>{b.setAttribute('aria-pressed',osc);const t=b.querySelector('.t');if(t)t.textContent=osc?'Modo claro':'Modo oscuro'});
  $$('[data-letra-btn]').forEach(b=>{b.setAttribute('aria-pressed',gr);const t=b.querySelector('.t');if(t)t.textContent=gr?'Letra normal':'Letra más grande'})};
document.addEventListener('click',e=>{
  if(e.target.closest('[data-tema-btn]')){const t=raiz.dataset.theme==='dark'?'light':'dark';raiz.dataset.theme=t;raiz.dataset.tema=t;raiz.dataset.combo=t==='dark'?'oscuro':'claro';guardar('biotour_tema',t);pintarBotones()}
  if(e.target.closest('[data-letra-btn]')){const g=!raiz.classList.contains('letra-grande');raiz.classList.toggle('letra-grande',g);guardar('biotour_letra_grande',g?'si':'no');pintarBotones()}
});
pintarBotones();

/* ---- del prototipo: cabecera sobre la portada, barra que sigue al enlace, menú del celular ---- */
const hdr=$('#hdr');
if(hdr){
  const home=()=>raiz.dataset.rcur==='home';
  const hdrState=()=>{const wide=innerWidth>860;hdr.classList.toggle('scrolled',scrollY>40);hdr.classList.toggle('over',home()&&wide);hdr.classList.toggle('solid',scrollY>40||!home())};
  addEventListener('scroll',hdrState,{passive:true});addEventListener('resize',hdrState);hdrState();
  const niL=$('#niLinks');
  if(niL){const niB=$('.ni-bar',niL);const niPlace=a=>{if(!a||!a.offsetWidth)return;niB.style.left=a.offsetLeft+'px';niB.style.width=a.offsetWidth+'px'};
    $$('a',niL).forEach(a=>a.addEventListener('mouseenter',()=>niPlace(a)));niL.addEventListener('mouseleave',()=>niPlace($('a.cur',niL)));
    requestAnimationFrame(()=>niPlace($('a.cur',niL)));addEventListener('load',()=>niPlace($('a.cur',niL)))}
  /* la barra se desvanece al pasar el buscador de la portada y vuelve al subir */
  const navFade=()=>{const sb=document.getElementById('s-search');
    if(!home()||!sb||!sb.offsetParent){hdr.style.opacity='';hdr.style.transform='';hdr.style.pointerEvents='';return}
    const r=sb.getBoundingClientRect(),hh=hdr.getBoundingClientRect().height||70;let t=(hh-r.bottom)/Math.max(r.height,90);t=Math.min(1,Math.max(0,t));
    hdr.style.opacity=String(1-t);hdr.style.transform=t?`translateY(${-t*40}%)`:'';hdr.style.pointerEvents=t>.85?'none':''};
  addEventListener('scroll',navFade,{passive:true});navFade();
}
const dr=$('#drawer'),od=$('#openDrawer');
if(dr&&od){od.addEventListener('click',()=>dr.classList.add('open'));dr.addEventListener('click',e=>{if(e.target===dr||e.target.closest('a'))dr.classList.remove('open')})}
$$('#tabbar [data-href]').forEach(b=>b.addEventListener('click',()=>{location.href=b.dataset.href}));

/* ---- del prototipo: buscador, cuántas personas ---- */
$$('.guests').forEach(gs=>{const g={a:+(gs.dataset.a||2),n:+(gs.dataset.n||0)},gp=$('.pop',gs);
  const txt=()=>{$('.ga',gs).textContent=g.a;$('.gn',gs).textContent=g.n;$('.gtxt',gs).textContent=`${g.a} adulto${g.a>1?'s':''}${g.n?`, ${g.n} niño${g.n>1?'s':''}`:''}`;
    const ia=$('input[name=adultos]',gs),inn=$('input[name=ninos]',gs);if(ia)ia.value=g.a;if(inn)inn.value=g.n};
  gs.addEventListener('click',e=>{const b=e.target.closest('[data-g]');if(b){const k=b.dataset.g;g[k]=Math.max(k==='a'?1:0,Math.min(12,g[k]+ +b.dataset.d));txt();return}if(!e.target.closest('.pop')){gp.hidden=!gp.hidden;gs.setAttribute('aria-expanded',!gp.hidden)}});
  gs.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&e.target===gs){e.preventDefault();gp.hidden=!gp.hidden}});
  document.addEventListener('click',e=>{if(!gs.contains(e.target))gp.hidden=true});txt()});
/* fechas: desde hoy en adelante; la salida nunca antes de la llegada */
const isoHoy=(d=>new Date(d.getTime()-d.getTimezoneOffset()*6e4).toISOString().slice(0,10))(new Date());
$$('[data-llegada]').forEach(a=>{const b=document.getElementById(a.dataset.llegada);if(!b)return;a.min=isoHoy;b.min=a.value>isoHoy?a.value:isoHoy;
  a.addEventListener('change',()=>{if(a.value&&a.value<isoHoy)a.value=isoHoy;b.min=a.value||isoHoy;if(b.value&&b.value<=a.value){const d=new Date(a.value+'T12:00');d.setDate(d.getDate()+1);b.value=d.toISOString().slice(0,10)}});
  b.addEventListener('change',()=>{if(b.value&&b.value<b.min)b.value=b.min})});

/* ---- del prototipo: carrusel de portada y de ofertas ---- */
const mkHz=root=>{const sl=$$('.hz-s',root),n=sl.length,bar=$('.hz-line i',root),num=$('.hz-n b',root),ms=+root.dataset.ms||6000;let i=0,t=null,paused=false,on=false;
  const go=k=>{i=(k+n)%n;sl.forEach((s,j)=>s.classList.toggle('on',j===i));num.textContent=i+1;run()};
  const run=()=>{clearTimeout(t);bar.getAnimations().forEach(a=>a.cancel());if(!on||paused||reduce)return;bar.animate([{width:'0%'},{width:'100%'}],{duration:ms,fill:'forwards'});t=setTimeout(()=>go(i+1),ms)};
  $('.hp',root).addEventListener('click',()=>go(i-1));$('.hn',root).addEventListener('click',()=>go(i+1));
  root.addEventListener('mouseenter',()=>{paused=true;run()});root.addEventListener('mouseleave',()=>{paused=false;run()});
  let sx=null;root.addEventListener('pointerdown',e=>{sx=e.clientX});root.addEventListener('pointerup',e=>{if(sx!==null&&Math.abs(e.clientX-sx)>40)go(i+(e.clientX<sx?1:-1));sx=null});
  return{start(){on=true;go(i)},stop(){on=false;run()}}};
$$('.hz').forEach(r=>{if($$('.hz-s',r).length)mkHz(r).start()});

/* ---- del prototipo: destacados por tipo (pestañas con la barra que se desliza) ---- */
const dtb=$('.dtabs');
if(dtb){const dbar=$('.dt-bar',dtb),dest=$('#dest');
  const dPlace=()=>{const b=$('button[aria-selected="true"]',dtb);if(b&&b.offsetWidth){dbar.style.left=b.offsetLeft+'px';dbar.style.width=b.offsetWidth+'px'}};
  const mostrar=ty=>{let n=0;$$('#dest>[data-ty]').forEach(c=>{const ok=(ty==='all'||c.dataset.ty===ty)&&n<4;c.hidden=!ok;if(ok)n++});
    const v=$('#destVacio');if(v)v.hidden=n>0};
  $$('button',dtb).forEach(b=>b.addEventListener('click',()=>{$$('button',dtb).forEach(x=>x.setAttribute('aria-selected',x===b));dPlace();mostrar(b.dataset.ty);
    if(!reduce)dest.animate([{opacity:0,transform:'translateY(10px)'},{opacity:1,transform:'none'}],{duration:400,easing:'ease-out'})}));
  mostrar('all');requestAnimationFrame(dPlace);addEventListener('load',dPlace);addEventListener('resize',dPlace)}
$$('.cardsg,.cats-ph,.comunas').forEach(g=>[...g.children].forEach((c,i)=>c.style.setProperty('--i',i)));

/* ---- del prototipo: las secciones aparecen suavemente al bajar ---- */
const io=('IntersectionObserver' in window)&&!reduce?new IntersectionObserver(es=>es.forEach(en=>{if(en.isIntersecting){en.target.classList.add('in');io.unobserve(en.target)}}),{threshold:.12}):null;
$$('.rv').forEach(x=>{if(io)io.observe(x);else x.classList.add('in')});

/* ---- del prototipo: botón "Volver arriba" con anillo de avance ---- */
(()=>{const b=$('#subirB');if(!b)return;paint(b);const pg=$('.pg',b),L=2*Math.PI*22;pg.style.strokeDasharray=L;
  const upd=()=>{const max=document.documentElement.scrollHeight-innerHeight,y=scrollY;b.classList.toggle('on',y>520);pg.style.strokeDashoffset=L*(1-(max>0?Math.min(1,y/max):0))};
  addEventListener('scroll',upd,{passive:true});addEventListener('resize',upd);upd();
  b.addEventListener('click',()=>{b.classList.remove('go');void b.offsetWidth;b.classList.add('go');scrollTo({top:0,behavior:reduce?'auto':'smooth'});setTimeout(()=>{b.classList.remove('go');const t=document.querySelector('.hdr a,.hdr button');if(t)t.focus({preventScroll:true})},700)})})();

/* ---- del prototipo: términos, pestañas viajeros / prestadores ---- */
$$('[data-tt]').forEach(b=>b.addEventListener('click',()=>{$$('[data-tt]').forEach(x=>x.setAttribute('aria-pressed',x===b));$$('[data-tp]').forEach(p=>p.hidden=p.dataset.tp!==b.dataset.tt)}));

/* ---- formularios: mostrar u ocultar partes según una casilla (postulación) ---- */
const condicionales=()=>$$('[data-mostrar-si],[data-mostrar-si-no]').forEach(bl=>{const c=document.getElementById(bl.dataset.mostrarSi||bl.dataset.mostrarSiNo);if(!c)return;
  let ver=bl.hasAttribute('data-mostrar-si')?c.checked:!c.checked;if(bl.querySelector('.err'))ver=true;bl.hidden=!ver});
document.addEventListener('change',condicionales);condicionales();
/* confirmación antes de acciones que no se pueden deshacer (equipo B) */
document.addEventListener('submit',e=>{const m=(e.submitter&&e.submitter.getAttribute('data-confirmar'))||e.target.getAttribute('data-confirmar');if(m&&!window.confirm(m))e.preventDefault()});/* equipo B: también un botón puede pedir confirmar */
/* ficha: la modalidad elegida cambia el precio y el botón Reservar */
const mods=$('#modL');
if(mods){const upd=()=>{const r=$('input[name=mod]:checked',mods);if(!r)return;$('#fPrice').textContent=r.dataset.precio;$('#fUnidad').textContent=r.dataset.unidad;$('#fMod').textContent=r.dataset.nombre;const go=$('#toStep2');if(go&&r.dataset.url)go.href=r.dataset.url};
  mods.addEventListener('change',upd);upd()}

/* botones que abren un formulario escondido (ej.: "Cancelar esta reserva" de la pyme) */
$$('[data-abrir]').forEach(b=>b.addEventListener('click',()=>{const f=document.getElementById(b.dataset.abrir);if(!f)return;f.hidden=!f.hidden;if(!f.hidden){const c=$('textarea,input:not([type=hidden]),select',f);if(c)c.focus();f.scrollIntoView({behavior:'smooth',block:'center'})}}));

/* grupos que se abren (tipos de servicio): cuentan las casillas marcadas y quedan abiertos si tienen alguna */
$$('[data-grupo]').forEach(g=>{const c=$('.tg-c',g);const pinta=()=>{const n=$$('input:checked',g).length;c.textContent=n?(n===1?'1 marcada':n+' marcadas'):'';if(n)g.open=true};g.addEventListener('change',pinta);pinta()});
})();
