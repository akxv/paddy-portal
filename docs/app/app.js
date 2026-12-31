// The current choice, the map colours and the wiring between them.
import { createMap } from './map.js';
import * as V from './views.js';
import { rs, pc, mon } from './charts.js';
import { open, mean, shift, simulate, verdict } from './engine.js';

const $ = h => document.querySelector(h), get = async u => { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw Error(u + ' ' + r.status); return r.json(); };
const S = { crop: 'paddy', state: 'Maharashtra', district: 'Chandrapur', layer: 'price', year: null };
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
let core, names, map, X, playing = 0; const files = {}, now = () => new Date().getFullYear();
const file = (c, s) => files[c + s] ||= get(`data/r/${c}/${slug(s)}.json`).catch(() => { delete files[c + s]; return null; });

const mix = (a, b, t) => { const h = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16)), p = h(a), q = h(b); return '#' + p.map((v, i) => Math.round(v + (q[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
const ramp = (st, t) => { t = Math.max(0, Math.min(1, t)) * (st.length - 1); const i = Math.min(st.length - 2, Math.floor(t)); return mix(st[i], st[i + 1], t - i); };
const GOLD = ['#5C5136', '#A07F35', '#E3AE4A', '#FFE9B8'], DIV = ['#D5583F', '#8494AB', '#3FA878'], BLUE = ['#C98A4B', '#8A97AB', '#4F97DC'], ACT = { store: '#3FA878', split: '#E3AE4A', sell: '#D5583F', none: '#4A6080' };

async function load(c, s, d) {
  if (!s) return open(core.crops[c]?.india.s); const f = await file(c, s); if (!f) return null; const o = d ? f.d[d] : f.state; return o?.s ? open(o.s) : null;
}
async function context() {
  const f = S.state ? await file(S.crop, S.state) : null; if (S.state && !f) { S.state = S.district = null; return context(); }
  if (S.district && !f.d[S.district]) S.district = null;
  const r = S.district ? f.d[S.district] : S.state ? f.state : core.crops[S.crop].india, s = open(r.s), at = Object.keys(s).sort().pop();
  const x = { core, crop: S.crop, state: S.state, district: S.district, place: S.district || S.state || 'All India', mixed: !!f?.mixed, trust: core.trust?.[S.crop], old: at < shift(core.month, -3), r, s, at, file: f, load, go: pick };
  x.vars = S.district && Object.keys(r.var || {}).length > 1 ? r.var : S.state ? f.var || {} : {};
  if (S.crop === 'rice') { const p = await load('paddy', S.state, S.district) || await load('paddy', S.state, null); x.ratio = p && s[at] && p[at] ? s[at] / p[at] : null; }
  const M = core.annual.monsoon, dry = [81, 87, 77, 86, 94, 87], all = Object.entries(M), wet = all.filter(([y]) => !['2002', '2004', '2009', '2015', '2023', '2026'].includes(y)).map(e => e[1]), every = all.map(e => e[1]);
  const P = core.enso?.prob || [], jj = P.find(p => p[0] === 'JAS') || P.find(p => p[0] === 'JJA'), pe = jj ? jj[3] / 100 : .3;
  x.sim = (m, g = .03, c = 0) => r.factor ? simulate(r.factor, core.croprain, (rnd, i) => i ? every[Math.floor(rnd() * every.length)] : m ?? (rnd() < pe ? dry[Math.floor(rnd() * 6)] : wet[Math.floor(rnd() * wet.length)]), M[r.factor.y0] ?? 99, g, c, m == null ? 4000 : 3000) : null;
  return x;
}

function paint() {
  const C = core.crops[S.crop], y = S.year, cur = !y || y > core.y1, pts = {}, dp = {}, D = names[S.state] || {};
  const top = S.crop === 'paddy' ? 4200 : 7000, base = S.crop === 'paddy' ? 400 : 900, hgt = p => .06 + .78 * Math.max(0, p - base) / (top - base);
  const col = (p, yo, ms, sm, st) => S.layer === 'price' ? ramp(GOLD, (p - lo) / (hi - lo || 1)) : S.layer === 'yoy' ? yo == null ? '#4A6080' : ramp(DIV, .5 + yo / 60) : S.layer === 'msp' ? ms == null ? '#4A6080' : ramp(DIV, .5 + ms / 70) : S.layer === 'act' ? ACT[sm?.v || 'none'] : ramp(BLUE, (rainOf(st) - 70) / 60);
  const rainOf = s => core.rain[s]?.years?.[cur ? core.y1 : y] ?? 100, mspY = core.annual.msp[cur ? Math.max(...Object.keys(core.annual.msp)) : y];
  const val = (s, sm) => { const p = cur ? sm.p : sm.ann?.[y]; if (!p) return null; const q = cur ? null : sm.ann?.[y - 1]; return { p, yo: cur ? sm.yoy : q ? 100 * (p / q - 1) : null, ms: S.crop === 'paddy' && mspY ? 100 * (p / mspY - 1) : null }; };
  const fresh = shift(core.month, -2), inS = [], I = core.index[S.crop]?.[S.state] || {}, F = X?.file;
  for (const [n, sm] of Object.entries(C.states)) if (!cur || sm.at >= fresh) { const v = val(n, sm); if (v) pts[n] = { ...v, sm, st: n }; }
  if (S.state) for (const [d, a] of Object.entries(I)) if (a && D[d]) { let v; if (cur) { if (a[5] < fresh) continue; v = { p: a[0], yo: a[1], ms: a[2] }; } else { const g = annOf(F, d); if (!g[y]) continue; v = { p: g[y], yo: g[y - 1] ? 100 * (g[y] / g[y - 1] - 1) : null, ms: mspY ? 100 * (g[y] / mspY - 1) : null }; } dp[D[d]] = { ...v, sm: { v: a[3], net: a[4], win: a[6], to: a[7] }, st: S.state, name: d }; }
  const use = Object.values(S.state && Object.keys(dp).length > 2 ? dp : pts).map(v => v.p).sort((a, b) => a - b); let lo = use[Math.floor(use.length * .06)] ?? 0, hi = use[Math.ceil(use.length * .94) - 1] ?? 1;
  const fill = o => Object.fromEntries(Object.entries(o).map(([n, v]) => [n, { h: hgt(v.p), c: col(v.p, v.yo, v.ms, v.sm, v.st) }]));
  map.paint({ states: fill(pts), districts: fill(dp), sel: { state: S.state, district: D[S.district] } }); map.data = { pts, dp };
  const txt = v => S.layer === 'yoy' ? (v.yo == null ? '' : pc(v.yo, 0)) : S.layer === 'msp' ? (v.ms == null ? '' : pc(v.ms, 0)) : S.layer === 'act' ? V.WORD[v.sm?.v || 'none'] : S.layer === 'rain' ? rainOf(v.st) + '%' : rs(v.p);
  map.setLabels(S.state ? map.names.districts(S.state).map(d => ({ key: d, d: 1, name: dp[d]?.name || d, text: dp[d] ? S.layer === 'rain' ? rs(dp[d].p) : txt(dp[d]) : '', on: D[S.district] === d })).filter(l => l.text || l.on).sort((a, b) => b.on - a.on) : Object.entries(pts).sort((a, b) => map.size(b[0]) - map.size(a[0])).map(([n, v]) => ({ key: n, name: n, text: txt(v) })));
  map.setRain(S.layer === 'rain' ? Object.fromEntries(Object.keys(core.rain).map(s => [s, rainOf(s)])) : null);
  const k = $('#key'), bar = (r, a, b, t) => `<span>${t}</span><span>${a}</span><span class="ramp" style="background:linear-gradient(90deg,${r.join()})"></span><span>${b}</span>`;
  k.innerHTML = S.layer === 'price' ? bar(GOLD, rs(lo), rs(hi), 'Height and colour: price') : S.layer === 'yoy' ? bar(DIV, '−30%', '+30%', 'Height: price. Colour: 1-year change') : S.layer === 'msp' ? bar(DIV, '−35%', '+35%', S.crop === 'paddy' ? 'Height: price. Colour: against support price' : 'Support price is for paddy only') : S.layer === 'rain' ? bar(BLUE, '70%', '130%', `Monsoon ${cur ? core.y1 : y} against normal`) : ['store', 'split', 'sell', 'none'].map(a => `<span><i style="background:${ACT[a]}"></i>${V.WORD[a]}</span>`).join('');
  $('#yout').textContent = cur ? 'Now' : y; $('#year').value = cur ? core.y1 + 1 : y; $('#year').setAttribute('aria-valuetext', cur ? 'Now' : y);
}
const annOf = (F, d) => { const o = F?.d[d]; if (!o?.s) return {}; if (o._a) return o._a; const g = {}; for (const [k, v] of Object.entries(open(o.s))) (g[k.slice(0, 4)] ||= []).push(v); return o._a = Object.fromEntries(Object.entries(g).map(([k, v]) => [k, Math.round(mean(v))])); };

function head() {
  const { v } = V.decide(X), P = X.s[X.at]; $('#where').textContent = X.place;
  $('#line').textContent = `${S.crop === 'paddy' ? 'Paddy' : 'Rice'} averages ${rs(P)} a quintal in ${mon(X.at)}` + (S.crop === 'paddy' ? `, ${Math.abs(Math.round(100 * (P / core.msp - 1)))}% ${P >= core.msp ? 'above' : 'below'} the support price.` : '.') + (v.v === 'none' ? '' : ` Judgment: ${V.WORD[v.v].toLowerCase()}.`);
  $('#back').hidden = !S.state;
}
function options() {
  const st = Object.keys(core.crops[S.crop].states).sort(); $('#state').innerHTML = '<option value="">All India</option>' + st.map(s => `<option ${s === S.state ? 'selected' : ''}>${s}</option>`).join('');
  const f = X.file; $('#district').innerHTML = `<option value="">${S.state ? 'Whole state' : 'Choose a state first'}</option>` + (f ? Object.keys(f.d).sort().map(d => `<option ${d === S.district ? 'selected' : ''}>${V.esc(d)}</option>`).join('') : ''); $('#district').disabled = !S.state;
  document.querySelectorAll('[data-crop]').forEach(b => b.setAttribute('aria-pressed', b.dataset.crop === S.crop)); document.querySelectorAll('[data-layer]').forEach(b => b.setAttribute('aria-pressed', b.dataset.layer === S.layer));
}
const drawn = new Set(); let io;
function draw(id) { const el = document.getElementById(id); drawn.add(id); el.oninput = el.onclick = el.onpointermove = el.onpointerleave = null; try { V[id](el, X, () => { V.judge(document.getElementById('judge'), X); head(); }); } catch (e) { console.error(id, e); el.innerHTML = `<h2>${V.SECTIONS.find(s => s[0] === id)[1]}</h2><p>This part could not be drawn. Reload the page, or choose another place.</p>`; } }
function sections() { drawn.clear(); io?.disconnect(); io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting && !drawn.has(e.target.id)) draw(e.target.id); }), { rootMargin: '700px' }); V.SECTIONS.forEach(([id]) => io.observe(document.getElementById(id))); draw('judge'); }

let opened;
async function refresh() {
  X = await context(); options(); if (opened !== S.state) { opened = S.state; map.openDistricts(S.state); } paint(); head(); sections();
  const h = '#' + [S.crop, S.state && slug(S.state), S.district && slug(S.district)].filter(Boolean).join('/'); if (location.hash !== h) history.replaceState(null, '', h);
  document.title = `${X.place} ${S.crop} price: Paddy Portal`;
}
function pick(o) { if ('state' in o) { S.state = o.state && core.crops[S.crop].states[o.state] ? o.state : o.state ? S.state : null; } S.district = o.district ? (Object.entries(names[S.state] || {}).find(([a, g]) => (g === o.district || a === o.district) && core.index[S.crop]?.[S.state]?.[a]) || [null])[0] : null; stop(); return refresh(); }
function fromHash() { const [c, s, d] = location.hash.slice(1).split('/'); if (c !== 'paddy' && c !== 'rice') return false; S.crop = c; S.state = Object.keys(core.crops[c].states).find(x => slug(x) === s) || null; S.district = d && S.state ? Object.keys(core.index[c][S.state] || {}).find(x => slug(x) === d) || null : null; return true; }

const stop = () => { clearInterval(playing); playing = 0; $('#play').innerHTML = '<svg viewBox="0 0 20 20"><path d="M6 4l10 6-10 6z"/></svg>'; $('#play').setAttribute('aria-label', 'Play the years'); };
function play() { if (playing) return stop(); if (S.layer === 'act') { S.layer = 'price'; options(); } let y = S.year && S.year < core.y1 ? S.year : core.y0 - 1; const step = () => { y++; S.year = y > core.y1 ? null : y; paint(); if (!S.year) stop(); }; $('#play').innerHTML = '<svg viewBox="0 0 20 20"><path d="M5 4h4v12H5zM11 4h4v12h-4z"/></svg>'; $('#play').setAttribute('aria-label', 'Pause'); playing = setInterval(step, 850); step(); }

async function start() {
  [core, names] = await Promise.all([get('data/core.json'), get('lib/names.json')]);
  core.month = core.crops.paddy.india.s[0] && Object.keys(open(core.crops.paddy.india.s)).sort().pop(); core.y1 = +core.month.slice(0, 4); core.y0 = 2005;
  if (!core.crops.rice) document.querySelector('[data-crop=rice]').disabled = true;
  $('#nav').innerHTML = V.SECTIONS.map(([id, t]) => `<a href="#${id}" data-to="${id}">${t}</a>`).join(''); $('#sections').innerHTML = V.SECTIONS.map(([id, t]) => `<section id="${id}" aria-label="${t}" style="min-height:420px"></section>`).join('');
  $('#nav').onclick = e => { const a = e.target.closest('a'); if (!a) return; e.preventDefault(); document.getElementById(a.dataset.to).scrollIntoView(); };
  const spy = () => { let on = 'judge'; for (const [id] of V.SECTIONS) if (document.getElementById(id).getBoundingClientRect().top < 160) on = id; document.querySelectorAll('#nav a').forEach(a => { const y = a.dataset.to === on; if (y && !a.classList.contains('on')) { const n = $('#nav'); n.scrollTo({ left: a.offsetLeft - n.clientWidth / 2 + a.offsetWidth / 2, behavior: 'smooth' }); } a.classList.toggle('on', y); a.toggleAttribute('aria-current', y); }); }; addEventListener('scroll', spy, { passive: true });
  const age = (Date.now() - new Date(core.at)) / 36e5, bad = Object.values(core.sources).filter(s => !s.ok).length; $('#fresh span').textContent = `Updated ${age < 1 ? 'just now' : age < 24 ? Math.round(age) + ' h ago' : Math.round(age / 24) + ' d ago'}`; $('#fresh').classList.toggle('warn', age > 40 || bad > 4); $('#fresh').onclick = () => document.getElementById('proof').scrollIntoView();
  if (['localhost', '127.0.0.1'].includes(location.hostname)) fetch('status').then(r => r.ok ? r.json() : 0).then(j => { if (!j?.local) return; const b = $('#fresh'); b.title = 'Fetch new data now'; b.onclick = async () => { const was = core.at; $('#fresh span').textContent = 'Updating, about 10 minutes'; await fetch('update', { method: 'POST' }); const t = setInterval(async () => { const c = await get('data/core.json').catch(() => null); if (c && c.at !== was) { clearInterval(t); location.reload(); } }, 8000); }; $('#fresh span').textContent += '. Update now'; }).catch(() => {});
  fromHash(); addEventListener('hashchange', () => { if (fromHash()) refresh(); });
  const tip = $('#maptip');
  const hover = (h, e) => { if (!h) { tip.hidden = true; return; } const v = h.district ? map.data?.dp[h.district] : map.data?.pts[h.state], n = v?.name || h.district || h.state; tip.hidden = false; tip.innerHTML = `<b>${V.esc(n)}</b>` + (v ? `<p>${rs(v.p)} a quintal${S.year ? ' in ' + S.year : ''}</p>${v.yo != null ? `<p>${pc(v.yo)} in a year</p>` : ''}${!S.year && v.sm?.v && v.sm.v !== 'none' ? `<p>${V.WORD[v.sm.v]}</p>` : ''}` : `<p>No recent ${S.crop} prices</p>`); const w = tip.offsetWidth; tip.style.transform = `translate(${Math.min(innerWidth - w - 10, e.clientX + 16)}px,${Math.max(8, e.clientY - 30)}px)`; };
  try { map = await createMap($('#map'), { onPick: pick, onHover: hover }); } catch (e) { console.error(e); map = { paint() {}, openDistricts() {}, setLabels() {}, setRain() {}, names: { districts: () => [] }, size: () => 0 }; $('#map').innerHTML = '<p style="padding:180px 24px">This browser cannot show the 3D map. Use the State and District lists above; everything else works.</p>'; }
  $('#year').min = core.y0; $('#year').max = core.y1 + 1; $('#year').oninput = e => { stop(); S.year = +e.target.value > core.y1 ? null : +e.target.value; paint(); }; $('#play').onclick = play;
  $('#state').onchange = e => pick({ state: e.target.value || null, district: null }); $('#district').onchange = e => pick({ district: e.target.value || null }); $('#back').onclick = () => pick({ state: null, district: null });
  document.querySelectorAll('[data-crop]').forEach(b => b.onclick = async () => { S.crop = b.dataset.crop; if (S.state && !core.crops[S.crop].states[S.state]) S.state = S.district = null; if (S.district && !core.index[S.crop][S.state]?.[S.district]) S.district = null; opened = undefined; await refresh(); });
  document.querySelectorAll('[data-layer]').forEach(b => b.onclick = () => { S.layer = b.dataset.layer; options(); paint(); });
  await refresh(); spy(); window.portal = { S, core, map, refresh };
}
start().catch(e => { console.error(e); $('#where').textContent = 'The data could not be loaded'; $('#line').textContent = location.protocol === 'file:' ? 'Open the portal with run.py, not by double-clicking this file.' : 'Check your connection and reload the page.'; });
