/* Motor de las propuestas en video.
   Cada cambio de la escena es una animación (Web Animations) con su retraso, así grabar.py puede ir a
   cualquier instante con ir(t) y sacar el cuadro exacto. Abierto en un navegador, se reproduce en bucle. */
'use strict';
const $ = (s, r = document) => (typeof s === 'string' ? r.querySelector(s) : s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const CURVA = 'cubic-bezier(.22,1,.36,1)';
const cuadros = [];          // funciones que se llaman en cada cuadro (textos que cambian, números que suben)

const ICONOS = {
  check: '<path d="M20 6 9 17l-5-5"/>',
  campana: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  alerta: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  dinero: '<circle cx="12" cy="12" r="10"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 18V6"/>',
  buscar: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  usuario: '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
  usuarios: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  correo: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
  equipo: '<path d="M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.28 2.55a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45L4 16"/>',
  cupon: '<path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M13 5v2"/><path d="M13 17v2"/><path d="M13 11v2"/>',
  flecha: '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
  reloj: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  actualizar: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  cerrar: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  deshacer: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  enviar: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  copiar: '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  mas: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  lista: '<path d="M8 6h13"/><path d="M8 12h13"/><path d="M8 18h13"/><path d="M3 6h.01"/><path d="M3 12h.01"/><path d="M3 18h.01"/>',
};
const ic = (nombre, clase = '') => `<svg class="i ${clase}" viewBox="0 0 24 24" aria-hidden="true">${ICONOS[nombre]}</svg>`;
function iconos(raiz = document) {
  $$('i[data-i]', raiz).forEach(i => { i.outerHTML = ic(i.dataset.i, i.className); });
}

/* Ir a un instante (en segundos): todas las animaciones quietas en ese punto, y los textos al día. */
function ir(t) {
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = t * 1000; });
  cuadros.forEach(f => f(t));
}

/* Una animación que empieza en t y dura dur. La primera de cada propiedad de un elemento rellena hacia atrás
   (así algo que «entra» está oculto desde el principio); las siguientes, solo hacia adelante. */
function A(el, t, dur, frames, op = {}) {
  el = $(el);
  if (!el) throw new Error('No encontré el elemento de la animación en ' + t + ' s');
  const claves = Array.isArray(frames) ? Object.keys(frames[0]) : Object.keys(frames);
  const props = claves.filter(k => !['offset', 'easing', 'composite'].includes(k));
  el._props = el._props || new Set();
  const repetida = props.some(p => el._props.has(p));
  props.forEach(p => el._props.add(p));
  return el.animate(frames, {
    delay: t * 1000, duration: Math.max(dur, 0.001) * 1000,
    fill: op.fill || (repetida ? 'forwards' : 'both'), easing: op.easing || CURVA,
  });
}
const entra = (el, t, o = {}) => A(el, t, o.dur ?? 0.55, { opacity: [0, 1], translate: [`${o.dx ?? 0}px ${o.dy ?? 18}px`, '0 0'] });
const sale = (el, t, o = {}) => A(el, t, o.dur ?? 0.35, { opacity: [1, 0], translate: ['0 0', `${o.dx ?? 0}px ${o.dy ?? 0}px`] }, { easing: 'ease-in' });
const funde = (el, t, a, b, dur = 0.35) => A(el, t, dur, { opacity: [a, b] }, { easing: 'ease-out' });
const pulsa = (el, t) => A(el, t, 0.3, { scale: [1, 0.95, 1] }, { easing: 'ease-out' });

/* Se cierra (o se abre) a lo alto: lo de abajo sube (o baja) solo. El elemento debe tener overflow: hidden. */
function colapsa(el, t, dur = 0.5) {
  el = $(el); ir(t);
  const h = el.offsetHeight;
  A(el, t, dur, { height: [h + 'px', '0px'], opacity: [1, 0] });
}
function expande(el, t, dur = 0.55) {
  el = $(el); ir(t);
  const h = el.scrollHeight;
  A(el, t, dur, { height: ['0px', h + 'px'], opacity: [0, 1] });
}

/* Textos por tramos: [[t, html], ...] */
function texto(el, cambios) {
  el = $(el);
  cuadros.push(t => {
    let v = cambios[0][1];
    for (const [tt, s] of cambios) if (t >= tt) v = s;
    if (el.innerHTML !== v) el.innerHTML = v;
  });
}
/* Escribir letra por letra: [[t, texto, letrasPorSegundo], ...] (un texto vacío borra) */
function escribe(el, tramos) {
  el = $(el);
  cuadros.push(t => {
    let v = '';
    for (const [t0, s, cps = 14] of tramos) if (t >= t0) v = s.slice(0, Math.floor((t - t0) * cps));
    if (el.textContent !== v) el.textContent = v;
  });
}
/* Un número que cambia: [[t, duración, desde, hasta], ...] */
function numero(el, tramos, formato = n => String(n)) {
  el = $(el);
  cuadros.push(t => {
    let v = tramos[0][2];
    for (const [t0, d, a, b] of tramos) {
      if (t < t0) break;
      const p = Math.min(1, (t - t0) / d);
      v = Math.round(a + (b - a) * (1 - Math.pow(1 - p, 3)));
    }
    const s = formato(v);
    if (el.textContent !== s) el.textContent = s;
  });
}
const dolares = n => '$' + n.toLocaleString('en-US');

/* Subtítulo que explica el momento */
function sub(t0, t1, html) {
  const d = document.createElement('div');
  d.className = 'sub'; d.innerHTML = html;
  $('#subs').append(d);
  entra(d, t0, { dy: 12, dur: 0.45 });
  sale(d, t1, { dur: 0.3 });
}

/* Portada (0 a 2.9 s) y cierre */
function portada(n, titulo, frase) {
  const p = document.createElement('div');
  p.id = 'portada';
  p.innerHTML = `<div class="p-num">${n}</div><h1>${titulo}</h1><p>${frase}</p><div class="p-de">Propuesta ${n} de 5 · CineCaptions Ventas</div>`;
  document.body.append(p);
  [...p.children].forEach((h, i) => entra(h, 0.15 + i * 0.18, { dy: 22, dur: 0.7 }));
  A(p, 2.5, 0.5, { opacity: [1, 0] }, { easing: 'ease-in' });
}
function cierre(t, n, titulo, puntos) {
  const c = document.createElement('div');
  c.id = 'cierre';
  c.innerHTML = `<h2>${titulo}</h2><ul>${puntos.map(p => `<li><span class="marca">${ic('check')}</span>${p}</li>`).join('')}</ul><div class="p-de">Propuesta ${n} de 5 · CineCaptions Ventas</div>`;
  document.body.append(c);
  A(c, t, 0.5, { opacity: [0, 1] }, { easing: 'ease-out' });
  entra(c.querySelector('h2'), t + 0.2, { dy: 20, dur: 0.6 });
  $$('li', c).forEach((li, i) => entra(li, t + 0.45 + i * 0.22, { dy: 0, dx: -20, dur: 0.55 }));
  entra(c.querySelector('.p-de'), t + 1.2, { dy: 8 });
}

/* El puntero: [{t, el | x,y, clic, mov}] — llega a cada punto en t. Va al final, cuando la escena ya está armada
   (así mide dónde queda cada botón en ese instante). */
function cursor(puntos, { desde = 2.9, hasta = 99, inicio = { x: 1380, y: 820 } } = {}) {
  const c = document.createElement('div');
  c.id = 'cursor';
  c.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4.5 2.8v17.4l4.7-4.5 3 6.8 3-1.35-3-6.7 6.5-.35z"/></svg>';
  $('#capa').append(c);
  const D = DURACION;
  const fr = [{ offset: 0, transform: `translate(${inicio.x}px,${inicio.y}px)` }];
  let x = inicio.x, y = inicio.y, antes = 0;
  const clics = [];
  for (const p of puntos) {
    let px = p.x, py = p.y;
    if (p.el) {
      ir(p.t);
      const r = $(p.el).getBoundingClientRect();
      px = r.left + r.width * (p.fx ?? 0.5); py = r.top + r.height * (p.fy ?? 0.55);
    }
    const arranca = Math.max(antes, p.t - (p.mov ?? 0.8));
    fr.push({ offset: arranca / D, transform: `translate(${x}px,${y}px)`, easing: 'cubic-bezier(.5,0,.2,1)' });
    fr.push({ offset: p.t / D, transform: `translate(${px}px,${py}px)` });
    x = px; y = py; antes = p.t;
    if (p.clic) clics.push({ t: p.t + 0.06, x, y, el: p.el });
  }
  fr.push({ offset: 1, transform: `translate(${x}px,${y}px)` });
  c.animate(fr, { duration: D * 1000, fill: 'both' });
  A(c, desde, 0.3, { opacity: [0, 1] }, { easing: 'ease-out' });
  A(c, hasta, 0.3, { opacity: [1, 0] }, { easing: 'ease-in' });
  const flecha = c.querySelector('svg');
  for (const k of clics) {
    const o = document.createElement('div');
    o.className = 'onda'; o.style.left = k.x + 'px'; o.style.top = k.y + 'px';
    $('#capa').append(o);
    A(o, k.t, 0.6, [{ opacity: 0.9, scale: 0.25 }, { opacity: 0, scale: 1.7 }], { fill: 'forwards', easing: 'ease-out' });
    A(flecha, k.t - 0.04, 0.26, { scale: [1, 0.8, 1] }, { easing: 'ease-out' });
    if (k.el) pulsa(k.el, k.t - 0.02);
  }
  ir(0);
}

window.addEventListener('load', async () => {
  await document.fonts.ready;
  iconos();
  escena();
  ir(0);
  window.listo = true;
  if (!location.search.includes('grabar')) {
    const t0 = performance.now();
    const bucle = () => { ir(((performance.now() - t0) / 1000) % DURACION); requestAnimationFrame(bucle); };
    requestAnimationFrame(bucle);
  }
});
