/* BioTour · panel de la administradora (comportamiento del prototipo panel_administradora.html):
   grupos del menú que se abren y cierran, menú en el celular y modo claro u oscuro. */
(()=>{
'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const leer=k=>{try{return localStorage.getItem(k)}catch(e){return null}},guardar=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
/* grupos del menú: se recuerda cuáles quedaron abiertos */
let MENU={};try{MENU=JSON.parse(leer('bt-admin-menu')||'{}')||{}}catch(e){}
$$('.nav-g').forEach(b=>{const g=b.dataset.g,lista=b.nextElementSibling,tieneActual=!!$('[aria-current="page"]',lista);
  const abierto=tieneActual||(MENU[g]!==undefined?MENU[g]:false);b.setAttribute('aria-expanded',abierto);lista.hidden=!abierto;
  b.addEventListener('click',()=>{const a=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',a);lista.hidden=!a;MENU[g]=a;guardar('bt-admin-menu',JSON.stringify(MENU))})});
/* menú en el celular */
const side=$('#side'),mb=$('#menuBtn');
if(side&&mb){mb.addEventListener('click',()=>{const o=!side.classList.contains('on');side.classList.toggle('on',o);mb.setAttribute('aria-expanded',o)});
  document.addEventListener('click',e=>{if(side.classList.contains('on')&&!side.contains(e.target)&&!mb.contains(e.target)){side.classList.remove('on');mb.setAttribute('aria-expanded','false')}})}
/* modo claro u oscuro (el mismo que el portal) */
const raiz=document.documentElement,tb=$('#themeBtn');
const pinta=()=>{if(tb)tb.querySelector('span').textContent=raiz.dataset.theme==='dark'?'Modo claro':'Modo oscuro'};
if(tb)tb.addEventListener('click',()=>{const t=raiz.dataset.theme==='dark'?'light':'dark';raiz.dataset.theme=t;guardar('biotour_tema',t);pinta()});pinta();
/* "Rechazar…", "Suspender…": muestran la caja de confirmación con motivo */
$$('[data-abre]').forEach(b=>b.addEventListener('click',()=>{const c=document.getElementById(b.dataset.abre);if(c){c.hidden=false;const f=$('textarea,input,select',c);if(f)f.focus()}}));
$$('[data-cierra]').forEach(b=>b.addEventListener('click',()=>{const c=document.getElementById(b.dataset.cierra);if(c)c.hidden=true}));
/* confirmación antes de acciones que no se pueden deshacer */
document.addEventListener('submit',e=>{const m=e.target.getAttribute('data-confirmar');if(m&&!window.confirm(m))e.preventDefault()});
})();
/* Filas de tabla: toda la fila lleva a su detalle (el mismo enlace del botón "Ver"). */
document.querySelectorAll('.t tbody tr.row').forEach(tr=>{const a=tr.querySelector('td.go a');if(!a)return;
  tr.addEventListener('click',e=>{if(e.target.closest('a,button,input,select,label'))return;location.href=a.href})});
