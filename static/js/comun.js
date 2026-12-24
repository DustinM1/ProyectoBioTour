/* BioTour · comportamiento común del portal, del panel de la pyme y del panel de la administradora.
   1) Fechas: ningún calendario deja elegir días ni horas pasadas (data-no-pasado), salvo los que
      registran algo que ya ocurrió (data-no-futuro) o los filtros para consultar el pasado.
   2) Confirmación: antes de enviar un formulario que cambia algo, se pregunta "¿Estás seguro?". */
(()=>{
'use strict';
const $$=(s,r=document)=>[...r.querySelectorAll(s)];
const dos=n=>String(n).padStart(2,'0');
const hoyISO=(dias=0)=>{const d=new Date();d.setDate(d.getDate()+dias);return `${d.getFullYear()}-${dos(d.getMonth()+1)}-${dos(d.getDate())}`};
const ahoraISO=()=>{const d=new Date();d.setSeconds(0,0);return `${hoyISO()}T${dos(d.getHours())}:${dos(d.getMinutes())}`};
const horaAhora=()=>{const d=new Date();return `${dos(d.getHours())}:${dos(d.getMinutes())}`};

/* ---------- 1) Fechas ---------- */
const minimo=inp=>{const desde=inp.dataset.noPasado==='manana'?1:0;
  if(inp.type==='datetime-local')return desde?`${hoyISO(1)}T00:00`:ahoraISO();
  if(inp.type==='date')return hoyISO(desde);return ''};
const aviso=(inp,txt)=>{let m=inp.parentElement.querySelector('.aviso-fecha');
  if(!txt){if(m)m.remove();return}
  if(!m){m=document.createElement('span');m.className='aviso-fecha';m.setAttribute('role','alert');inp.insertAdjacentElement('afterend',m)}
  m.textContent=txt};
const revisar=inp=>{
  if(inp.dataset.noPasado!==undefined&&inp.value){const mn=inp.min||minimo(inp);
    if(inp.value<mn){inp.value='';aviso(inp,inp.type==='datetime-local'?'No se puede elegir un día u hora que ya pasó.':'No se puede elegir un día que ya pasó.');return}}
  if(inp.dataset.noFuturo!==undefined&&inp.value&&inp.max&&inp.value>inp.max){inp.value='';aviso(inp,'No se puede elegir un día que todavía no llega.');return}
  aviso(inp,'')};
const prepararFechas=(raiz=document)=>{
  $$('input[data-no-pasado]',raiz).forEach(inp=>{let mn=minimo(inp);
    /* Un valor que puso el sistema al abrir el formulario (por ejemplo "ahora") sigue siendo válido */
    if(inp.type==='datetime-local'&&inp.defaultValue&&inp.defaultValue<mn&&inp.value===inp.defaultValue&&inp.defaultValue.slice(0,10)===hoyISO())mn=inp.defaultValue;
    if(mn&&(!inp.min||inp.min<mn))inp.min=mn});
  /* Listas de horas (reservar una actividad): si el día es hoy, se desactivan las horas que ya pasaron */
  $$('select[data-hora-de]',raiz).forEach(sel=>{const f=document.getElementById(sel.dataset.horaDe);if(!f||sel.dataset.listo)return;sel.dataset.listo=1;
    const ajusta=()=>{const hoy=f.value===hoyISO(),ya=horaAhora();[...sel.options].forEach(o=>{if(!o.value)return;o.disabled=hoy&&o.value<=ya});
      if(sel.selectedOptions[0]&&sel.selectedOptions[0].disabled){const libre=[...sel.options].find(o=>o.value&&!o.disabled);sel.value=libre?libre.value:''}};
    f.addEventListener('change',ajusta);ajusta()});
  $$('input[data-no-futuro]',raiz).forEach(inp=>{inp.max=inp.type==='datetime-local'?ahoraISO():hoyISO()});
  /* "Hasta" nunca antes de "Desde" */
  $$('input[data-despues-de]',raiz).forEach(fin=>{const ini=document.getElementById(fin.dataset.despuesDe);if(!ini)return;
    const ajusta=()=>{if(ini.value&&(!fin.min||ini.value>fin.min))fin.min=ini.value;if(fin.value&&ini.value&&fin.value<ini.value)fin.value=''};
    ini.addEventListener('change',ajusta);ajusta()});
  /* Hora de un día: si el día elegido es hoy, la hora no puede ser anterior a ahora */
  $$('input[type=time][data-hora-de]',raiz).forEach(h=>{const f=document.getElementById(h.dataset.horaDe);if(!f)return;
    const ajusta=()=>{if(f.value===hoyISO()){h.min=horaAhora();if(h.value&&h.value<h.min){h.value='';aviso(h,'Esa hora de hoy ya pasó.')}}else{h.removeAttribute('min');aviso(h,'')}};
    f.addEventListener('change',ajusta);h.addEventListener('change',ajusta);ajusta()});
};
document.addEventListener('change',e=>{if(e.target.matches('input[data-no-pasado],input[data-no-futuro]'))revisar(e.target)});
prepararFechas();
/* Los minutos avanzan: se recalcula el mínimo cada minuto en las páginas que quedan abiertas */
setInterval(()=>prepararFechas(),60000);

/* ---------- 2) ¿Estás seguro? ---------- */
const SIN_CONFIRMAR=/\/(ingresar|registro|salir|olvide|contrasena|password|restablecer|favorito|aceptar-terminos)/;
let modal=null,pendiente=null;
const crearModal=()=>{modal=document.createElement('div');modal.className='confirma';modal.hidden=true;
  modal.innerHTML='<div class="confirma-caja" role="alertdialog" aria-modal="true" aria-labelledby="confT" aria-describedby="confD">'+
    '<span class="confirma-ic" aria-hidden="true">?</span><h2 id="confT">¿Estás seguro?</h2><p id="confD"></p>'+
    '<div class="confirma-bt"><button type="button" class="confirma-no">No, volver</button><button type="button" class="confirma-si">Sí, continuar</button></div></div>';
  document.body.append(modal);
  const cerrar=()=>{modal.hidden=true;document.body.classList.remove('con-confirma');if(pendiente&&pendiente.boton)pendiente.boton.focus();pendiente=null};
  modal.querySelector('.confirma-no').addEventListener('click',cerrar);
  modal.addEventListener('click',e=>{if(e.target===modal)cerrar()});
  document.addEventListener('keydown',e=>{if(!modal.hidden&&e.key==='Escape')cerrar()});
  modal.querySelector('.confirma-si').addEventListener('click',()=>{const p=pendiente;modal.hidden=true;document.body.classList.remove('con-confirma');pendiente=null;
    if(!p)return;p.form.dataset.confirmado='1';if(p.form.requestSubmit)p.form.requestSubmit(p.boton||undefined);else p.form.submit()})};
const textoDe=b=>b?(b.getAttribute('aria-label')||b.value||b.textContent||'').replace(/\s+/g,' ').trim():'';
document.addEventListener('submit',e=>{const form=e.target;
  if((form.method||'').toLowerCase()!=='post')return;
  if(form.dataset.confirmado==='1'){delete form.dataset.confirmado;return}
  const boton=e.submitter||form.querySelector('[type=submit]');
  if(form.hasAttribute('data-sin-confirmar')||(boton&&boton.hasAttribute('data-sin-confirmar')))return;
  if(SIN_CONFIRMAR.test(form.getAttribute('action')||location.pathname))return;
  if(!form.checkValidity())return;
  e.preventDefault();
  if(!modal)crearModal();
  const propio=(boton&&boton.getAttribute('data-confirmar'))||form.getAttribute('data-confirmar');
  const accion=textoDe(boton);
  modal.querySelector('#confD').textContent=propio||(accion?`Vas a: ${accion}. ¿Quieres continuar?`:'¿Quieres guardar estos cambios?');
  pendiente={form,boton};modal.hidden=false;document.body.classList.add('con-confirma');
  modal.querySelector('.confirma-si').focus();
},true);
})();
