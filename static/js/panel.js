(()=>{
'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const leer=k=>{try{return localStorage.getItem(k)}catch(e){return null}},guardar=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
let MENU={};try{MENU=JSON.parse(leer('bt-admin-menu')||'{}')||{}}catch(e){}
$$('.nav-g').forEach(b=>{const g=b.dataset.g,lista=b.nextElementSibling,tieneActual=!!$('[aria-current="page"]',lista);
  const abierto=tieneActual||(MENU[g]!==undefined?MENU[g]:false);b.setAttribute('aria-expanded',abierto);lista.hidden=!abierto;
  b.addEventListener('click',()=>{const a=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',a);lista.hidden=!a;MENU[g]=a;guardar('bt-admin-menu',JSON.stringify(MENU))})});
const side=$('#side'),mb=$('#menuBtn');
if(side&&mb){mb.addEventListener('click',()=>{const o=!side.classList.contains('on');side.classList.toggle('on',o);mb.setAttribute('aria-expanded',o)});
  document.addEventListener('click',e=>{if(side.classList.contains('on')&&!side.contains(e.target)&&!mb.contains(e.target)){side.classList.remove('on');mb.setAttribute('aria-expanded','false')}})}
const raiz=document.documentElement,tb=$('#themeBtn');
const pinta=()=>{if(tb)tb.querySelector('span').textContent=raiz.dataset.theme==='dark'?'Modo claro':'Modo oscuro'};
if(tb)tb.addEventListener('click',()=>{const t=raiz.dataset.theme==='dark'?'light':'dark';raiz.dataset.theme=t;guardar('biotour_tema',t);pinta()});pinta();
$$('[data-abre]').forEach(b=>b.addEventListener('click',()=>{const c=document.getElementById(b.dataset.abre);if(c){c.hidden=false;const f=$('textarea,input,select',c);if(f)f.focus()}}));
$$('[data-cierra]').forEach(b=>b.addEventListener('click',()=>{const c=document.getElementById(b.dataset.cierra);if(c)c.hidden=true}));
})();
document.querySelectorAll('.t tbody tr.row').forEach(tr=>{const a=tr.querySelector('td.go a');if(!a)return;
  tr.addEventListener('click',e=>{if(e.target.closest('a,button,input,select,label'))return;location.href=a.href})});
/* Listas largas: buscador rápido (si la página no trae filtros) y botones para bajar o subir dentro del recuadro */
document.querySelectorAll('.page .tw').forEach(tw=>{
  const filas=[...tw.querySelectorAll('tbody tr')].filter(tr=>!tr.querySelector('.empty'));
  if(filas.length<9)return;
  const ayuda=document.createElement('div');ayuda.className='lista-ayuda';
  const conFiltros=!!tw.parentElement.querySelector('.filtros,form.tools,.tools input[type=search],.search');
  ayuda.innerHTML=(conFiltros?'':'<label class="search" style="flex:1 1 300px;max-width:460px"><svg class="ico"><use href="#i-search"/></svg><span class="sr">Buscar en esta lista</span><input type="search" placeholder="Buscar en esta lista"></label>')+
    '<span class="cuenta-filas"></span><span class="bajar"><button type="button" data-ir="fin">Ir al final ↓</button><button type="button" data-ir="inicio">Volver arriba ↑</button></span>';
  tw.parentElement.insertBefore(ayuda,tw);
  const cuenta=ayuda.querySelector('.cuenta-filas');
  const pinta=n=>{cuenta.textContent=n===filas.length?`${n} filas · usa la barra de la derecha para bajar`:`${n} de ${filas.length} filas`};
  pinta(filas.length);
  const inp=ayuda.querySelector('input');
  if(inp)inp.addEventListener('input',()=>{const q=inp.value.trim().toLowerCase();let n=0;filas.forEach(tr=>{const ok=!q||tr.textContent.toLowerCase().includes(q);tr.hidden=!ok;if(ok)n++});pinta(n)});
  ayuda.querySelectorAll('[data-ir]').forEach(b=>b.addEventListener('click',()=>tw.scrollTo({top:b.dataset.ir==='fin'?tw.scrollHeight:0,behavior:'smooth'})));
});
