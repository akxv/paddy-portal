// Small SVG charts: lines with ranges, bars, heat table. One axis each, hover on every mark, no library.
const NS = 'http://www.w3.org/2000/svg';
export const INK = '#0E2240', SOFT = '#5C6F8A', GRID = '#E3E9F1', C = ['#1F5FA8', '#C4841A', '#7A5BC0', '#1E8E6A', '#D0533C'], UP = '#14805A', DOWN = '#C2402B';
const MO = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
export const mon = k => MO[+k.slice(5, 7) - 1] + ' ' + k.slice(0, 4);
export const months = MO;
export const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
export const pc = (v, d = 1) => { const t = Math.abs(v).toFixed(d).replace(/\.0$/, ''); return (t === '0' ? '' : v > 0 ? '+' : '−') + t + '%'; };
const idx = k => +k.slice(0, 4) * 12 + +k.slice(5, 7) - 1;
const key = i => String(Math.floor(i / 12)) + '-' + String(i % 12 + 1).padStart(2, '0');
const S = (t, a = {}, x) => { const e = document.createElementNS(NS, t); for (const k in a) if (a[k] != null) e.setAttribute(k, a[k]); if (x != null) e.textContent = x; return e; };
let tip;
function tooltip(html, x, y) {
  if (!tip) { tip = document.createElement('div'); tip.className = 'tip'; document.body.append(tip); }
  if (!html) { tip.style.opacity = 0; return; }
  tip.innerHTML = html; tip.style.opacity = 1;
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.transform = `translate(${Math.round(Math.max(8, Math.min(innerWidth - w - 8, x + 14)))}px,${Math.round(y + h + 24 > innerHeight ? y - h - 14 : y + 14)}px)`;
}
export const showTip = tooltip;
addEventListener('scroll', () => tooltip(), { passive: true, capture: true });
const nice = (lo, hi, n = 5) => { const r = (hi - lo) / n || 1, p = 10 ** Math.floor(Math.log10(r)), m = r / p, s = (m < 1.5 ? 1 : m < 3 ? 2 : m < 7 ? 5 : 10) * p, t = []; for (let v = Math.ceil(lo / s - 1e-9) * s; v <= hi + 1e-9; v += s) t.push(+v.toFixed(6)); return t; };
const live = new Map();
const ro = new ResizeObserver(es => es.forEach(e => { const o = live.get(e.target); if (o && Math.abs(o.w - e.contentRect.width) > 2) { o.w = e.contentRect.width; o.draw(); } }));
function mount(el, draw) { if (!live.has(el)) ro.observe(el); live.set(el, { w: el.clientWidth, draw }); draw(); }
const seen = new WeakSet();
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

// series: [{name, color, s:{month:value}, band:{month:[lo,hi]}, dash, width}]
export function line(el, o) {
  mount(el, () => {
    const W = el.clientWidth || 600, HH = o.height || 260, L = 52, R = o.right ?? 14, T = 12, B = 26, f = o.fmt || rs;
    const S1 = o.series.filter(s => Object.keys(s.s).length);
    el.replaceChildren(); if (!S1.length) { el.innerHTML = `<p class="none">${o.none || 'No prices for this choice.'}</p>`; return; }
    let ks = S1.flatMap(s => [...Object.keys(s.s), ...Object.keys(s.band || {})]).map(idx), x0 = o.from ? idx(o.from) : Math.min(...ks), x1 = Math.max(...ks);
    const inR = k => idx(k) >= x0 && idx(k) <= x1;
    const vs = S1.flatMap(s => [...Object.entries(s.s).filter(([k]) => inR(k)).map(e => e[1]), ...Object.entries(s.band || {}).filter(([k]) => inR(k)).flatMap(e => e[1])]).concat((o.refs || []).map(r => r.v));
    let lo = Math.min(...vs), hi = Math.max(...vs); const pad = (hi - lo) * .08 || 1; lo -= pad; hi += pad; if (o.zero) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    if (x1 === x0) x1++;
    const X = i => L + (i - x0) / (x1 - x0) * (W - L - R), Y = v => T + (hi - v) / (hi - lo) * (HH - T - B);
    const g = S('svg', { viewBox: `0 0 ${W} ${HH}`, width: W, height: HH, role: 'img', 'aria-label': o.label || S1.map(s => s.name).join(', ') });
    for (const [a, b, n] of o.shade || []) { const i = Math.max(x0, idx(a)), j = Math.min(x1, idx(b)); if (j > i) { g.append(S('rect', { x: X(i), y: T, width: X(j) - X(i), height: HH - T - B, fill: '#F3E3C4', opacity: .6 })); if (X(j) - X(i) > 60) g.append(S('text', { x: X(i) + 5, y: T + 13, class: 'ax' }, n)); } }
    for (const v of nice(lo, hi)) { g.append(S('line', { x1: L, x2: W - R, y1: Y(v), y2: Y(v), stroke: v === 0 ? '#9DB0C8' : GRID })); g.append(S('text', { x: L - 8, y: Y(v) + 4, 'text-anchor': 'end', class: 'ax' }, f(v))); }
    const yrs = (x1 - x0) / 12, st = yrs > 18 ? 48 : yrs > 9 ? 24 : yrs > 3 ? 12 : yrs > 1.4 ? 6 : W < 480 ? 3 : 2;
    for (let i = Math.ceil(x0 / st) * st; i <= x1; i += st) g.append(S('text', { x: X(i), y: HH - 7, 'text-anchor': X(i) > W - 40 ? 'end' : X(i) < L + 10 ? 'start' : 'middle', class: 'ax' }, st >= 12 ? key(i).slice(0, 4) : mon(key(i)).replace(' 20', ' ’')));
    for (const r of o.refs || []) { g.append(S('line', { x1: L, x2: W - R, y1: Y(r.v), y2: Y(r.v), stroke: SOFT, 'stroke-dasharray': '3 4' })); g.append(S('text', { x: W - R, y: Y(r.v) - 5, 'text-anchor': 'end', class: 'ax' }, r.name)); }
    for (const s of S1) {
      const e = Object.entries(s.band || {}).filter(([k]) => inR(k)).sort();
      if (e.length > 1) g.append(S('path', { d: 'M' + e.map(([k, b]) => X(idx(k)) + ',' + Y(b[1])).join('L') + 'L' + e.reverse().map(([k, b]) => X(idx(k)) + ',' + Y(b[0])).join('L') + 'Z', fill: s.color, opacity: .16 }));
      let d = '', p = null; const pts = Object.keys(s.s).filter(inR).sort();
      for (const k of pts) { const i = idx(k); d += (p != null && i - p <= (o.gap || 3) ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(s.s[k]).toFixed(1); p = i; }
      const path = S('path', { d, fill: 'none', stroke: s.color, 'stroke-width': s.width || 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round', 'stroke-dasharray': s.dash || null });
      g.append(path);
      if (pts.length === 1) g.append(S('circle', { cx: X(idx(pts[0])), cy: Y(s.s[pts[0]]), r: 4, fill: s.color }));
      if (!s.dash && !still && !seen.has(el)) requestAnimationFrame(() => { const n = path.getTotalLength(); path.animate([{ strokeDasharray: n, strokeDashoffset: n }, { strokeDasharray: n, strokeDashoffset: 0 }], { duration: 900, easing: 'cubic-bezier(.2,.7,.2,1)' }); });
    }
    seen.add(el);
    const cr = S('line', { y1: T, y2: HH - B, stroke: SOFT, opacity: 0 }), dots = S1.map(s => S('circle', { r: 4, fill: s.color, stroke: '#fff', 'stroke-width': 2, opacity: 0 }));
    g.append(cr, ...dots); el.append(g);
    const move = ev => {
      const b = g.getBoundingClientRect(), i = Math.max(x0, Math.min(x1, Math.round(x0 + (ev.clientX - b.left - L) / (W - L - R) * (x1 - x0)))), k = key(i); let h = `<b>${mon(k)}</b>`, any = 0;
      cr.setAttribute('x1', X(i)); cr.setAttribute('x2', X(i)); cr.setAttribute('opacity', .5);
      S1.forEach((s, n) => { const v = s.s[k], c = dots[n]; c.setAttribute('opacity', v == null ? 0 : 1); if (v == null) return; any = 1; c.setAttribute('cx', X(i)); c.setAttribute('cy', Y(v)); h += `<span><i style="background:${s.color}"></i>${s.name}<em>${f(v)}${s.band?.[k] ? ` (${f(s.band[k][0])} to ${f(s.band[k][1])})` : ''}</em></span>`; });
      tooltip(any ? h : '', ev.clientX, ev.clientY); o.onHover?.(k);
    };
    g.addEventListener('pointermove', move); g.addEventListener('pointerdown', move);
    g.addEventListener('pointerleave', () => { tooltip(); cr.setAttribute('opacity', 0); dots.forEach(d => d.setAttribute('opacity', 0)); });
  });
}

// bars: [{k, v, color, tip, lab}]
export function bars(el, o) {
  mount(el, () => {
    const W = el.clientWidth || 600, HH = o.height || 200, L = o.left ?? 46, R = 6, T = 20, B = 26, f = o.fmt || (v => pc(v)), n = o.bars.length; el.replaceChildren(); if (!n) { el.innerHTML = `<p class="none">${o.none || 'Not enough data.'}</p>`; return; }
    const vs = o.bars.map(b => b.v ?? 0).concat(0, (o.refs || []).map(r => r.v)); let lo = Math.min(...vs), hi = Math.max(...vs); const pad = (hi - lo) * .1 || 1; if (lo < 0) lo -= pad; hi += pad * (hi > 0);
    const Y = v => T + (hi - v) / (hi - lo || 1) * (HH - T - B), bw = (W - L - R) / n, w = Math.min(38, bw - 3), g = S('svg', { viewBox: `0 0 ${W} ${HH}`, width: W, height: HH, role: 'img', 'aria-label': o.label || '' });
    for (const v of nice(lo, hi, 4)) { g.append(S('line', { x1: L, x2: W - R, y1: Y(v), y2: Y(v), stroke: v === 0 ? '#9DB0C8' : GRID })); g.append(S('text', { x: L - 7, y: Y(v) + 4, 'text-anchor': 'end', class: 'ax' }, f(v))); }
    for (const r of o.refs || []) { g.append(S('line', { x1: L, x2: W - R, y1: Y(r.v), y2: Y(r.v), stroke: SOFT, 'stroke-dasharray': '3 4' })); if (r.name) g.append(S('text', { x: W - R, y: 11, 'text-anchor': 'end', class: 'ax' }, r.name + ': dashed line')); }
    const every = Math.max(1, Math.ceil((Math.max(...o.bars.map(b => String(b.k).length)) * 6.7 + 8) / bw));
    o.bars.forEach((b, i) => {
      const x = L + bw * i + (bw - w) / 2, y0 = Y(0), y = Y(b.v ?? 0), h = Math.max(1, Math.abs(y - y0)), r = Math.min(4, w / 2, h), up = (b.v ?? 0) >= 0;
      const d = up ? `M${x},${y0}V${y + r}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}V${y0}Z` : `M${x},${y0}V${y - r}q0,${r} ${r},${r}h${w - 2 * r}q${r},0 ${r},${-r}V${y0}Z`;
      if (b.v != null) g.append(S('path', { d, fill: b.color || C[0], opacity: b.dim ? .45 : 1 }));
      if (b.top && bw > b.top.length * 6.8) g.append(S('text', { x: x + w / 2, y: up ? y - 5 : y + 13, 'text-anchor': 'middle', class: 'ax val' }, b.top));
      if (i % every === 0) g.append(S('text', { x: x + w / 2, y: HH - 7, 'text-anchor': 'middle', class: 'ax' }, b.k));
      const hit = S('rect', { x: L + bw * i, y: T, width: bw, height: HH - T - B, fill: 'transparent' }); hit.addEventListener('pointermove', e => tooltip(b.tip || `<b>${b.k}</b><span>${f(b.v)}</span>`, e.clientX, e.clientY)); hit.addEventListener('pointerleave', () => tooltip()); if (b.go) { hit.style.cursor = 'pointer'; hit.addEventListener('click', b.go); } g.append(hit);
    });
    el.append(g);
  });
}

// rows of cells, coloured by value from red through grey to green
export const heat = (v, m) => { const t = Math.max(-1, Math.min(1, v / m)), mix = (a, b, k) => a.map((x, i) => Math.round(x + (b[i] - x) * k)); return `rgb(${mix([236, 240, 245], t > 0 ? [70, 160, 118] : [219, 110, 88], Math.abs(t) ** .8)})`; };
export const legend = s => '<div class="lg">' + s.map(x => `<span><i style="background:${x.color}${x.dash ? ';height:2px;opacity:.7' : ''}"></i>${x.name}</span>`).join('') + '</div>';

// stacked parts above and below zero. rows: [{k, parts:[v...], total, tip}]
export function stack(el, o) {
  mount(el, () => {
    const W = el.clientWidth || 600, HH = o.height || 260, L = 46, R = 6, T = 12, B = 26, n = o.rows.length; el.replaceChildren();
    const up = r => r.parts.reduce((a, v) => a + Math.max(0, v), 0), dn = r => r.parts.reduce((a, v) => a + Math.min(0, v), 0), hi = Math.max(...o.rows.map(up)) * 1.05, lo = Math.min(...o.rows.map(dn)) * 1.05;
    const Y = v => T + (hi - v) / (hi - lo) * (HH - T - B), bw = (W - L - R) / n, w = Math.min(30, bw - 4), g = S('svg', { viewBox: `0 0 ${W} ${HH}`, width: W, height: HH, role: 'img', 'aria-label': o.label || '' });
    for (const v of nice(lo, hi)) { g.append(S('line', { x1: L, x2: W - R, y1: Y(v), y2: Y(v), stroke: v === 0 ? '#9DB0C8' : GRID })); g.append(S('text', { x: L - 7, y: Y(v) + 4, 'text-anchor': 'end', class: 'ax' }, pc(v))); }
    o.rows.forEach((r, i) => {
      const x = L + bw * i + (bw - w) / 2; let a = 0, b = 0;
      r.parts.forEach((v, j) => { if (Math.abs(v) < .05) return; const f = v > 0 ? a : b, t = f + v; v > 0 ? a = t : b = t; g.append(S('rect', { x, width: w, y: Math.min(Y(f), Y(t)) + 1, height: Math.max(1, Math.abs(Y(f) - Y(t)) - 2), rx: 2, fill: o.colors[j] })); });
      g.append(S('path', { d: `M${x - 3},${Y(r.total)}h${w + 6}`, stroke: INK, 'stroke-width': 3, 'stroke-linecap': 'round' }));
      if ((n - 1 - i) % Math.ceil(38 / bw) === 0) g.append(S('text', { x: x + w / 2, y: HH - 7, 'text-anchor': 'middle', class: 'ax' }, r.k));
      const h = S('rect', { x: L + bw * i, y: T, width: bw, height: HH - T - B, fill: 'transparent' }); h.addEventListener('pointermove', e => tooltip(r.tip, e.clientX, e.clientY)); h.addEventListener('pointerleave', () => tooltip()); g.append(h);
    });
    el.append(g);
  });
}

// named bars, one a row: [{k, v, note}]
export const rows = (a, f = rs) => { const m = Math.max(...a.map(x => x.v)); return `<div class="hb">${a.map(x => `<span>${x.k}</span><i style="width:${(100 * x.v / m).toFixed(1)}%"></i><b>${f(x.v)}</b><em>${x.note || ''}</em>`).join('')}</div>`; };

// named bars left and right of zero: [{k, v}]
export const swing = a => { const m = Math.max(...a.map(x => Math.abs(x.v))); return `<div class="sw">${a.map(x => `<span>${x.k}</span><u><i style="${x.v > 0 ? 'left:50%' : `right:50%`};width:${(50 * Math.abs(x.v) / m).toFixed(1)}%;background:${x.v > 0 ? UP : DOWN}"></i></u><b>${x.v > 0 ? '+' : '−'}${Math.abs(x.v).toFixed(1)}</b>`).join('')}</div>`; };
