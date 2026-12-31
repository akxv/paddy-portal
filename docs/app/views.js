// Every section of the portal. Each function gets the current choice (X) and fills one <section>.
import { line, bars, stack, rows, swing, heat, legend, C, UP, DOWN, SOFT, INK, rs, pc, mon, months, showTip } from './charts.js';
import { hold, verdict, allow, changes, simulate, shift, mean, median, open, COST, net } from './engine.js';

const $ = (h, el = document) => el.querySelector(h);
export const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const cls = v => v > 0 ? 'up' : v < 0 ? 'dn' : '';
const ic = d => ({ up: '<svg viewBox="0 0 20 20" fill="none" stroke="#14805A" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-label="points up"><path d="M4 13l5-6 3 3 4-6M12 4h4v4"/></svg>', down: '<svg viewBox="0 0 20 20" fill="none" stroke="#B93A25" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-label="points down"><path d="M4 7l5 6 3-3 4 6M12 16h4v-4"/></svg>', flat: '<svg viewBox="0 0 20 20" fill="none" stroke="#51647F" stroke-width="2.4" stroke-linecap="round" aria-label="no clear direction"><path d="M4 10h12"/></svg>' }[d]);
export const WORD = { store: 'Store', split: 'Sell part', sell: 'Sell now', none: 'Not enough data' };
const num = s => String(Math.abs(s.now) >= 20 ? Math.round(s.now) : +s.now.toFixed(1)).replace('-', '−') + (s.unit === '%' ? '%' : s.unit === 'C' ? '°C' : s.unit ? '% of normal' : '');
const dir = v => v > 0 ? 'up' : v < 0 ? 'down' : 'flat';
const day = d => { const t = new Date(d); return t.getDate() + ' ' + months[t.getMonth()]; };
const SEAS = { DJF: 'Dec to Feb', JFM: 'Jan to Mar', FMA: 'Feb to Apr', MAM: 'Mar to May', AMJ: 'Apr to Jun', MJJ: 'May to Jul', JJA: 'Jun to Aug', JAS: 'Jul to Sep', ASO: 'Aug to Oct', SON: 'Sep to Nov', OND: 'Oct to Dec', NDJ: 'Nov to Jan' };
const cost = { ...COST }; let qty = 100;
try { Object.assign(cost, JSON.parse(localStorage.cost || '{}')); } catch { /* private window */ }
const lastOf = s => Object.keys(s).sort().pop();

export const SECTIONS = [
  ['judge', 'Judgment'], ['prices', 'Prices'], ['store', 'Sell or store'], ['trade', 'Buy and trade'], ['mandi', 'Mandis and varieties'], ['drivers', 'What moves it'],
  ['future', 'Next 3 years'], ['rain', 'Rain and El Niño'], ['news', 'News desk'], ['world', 'World and policy'], ['proof', 'Track record'],
];

export function decide(X) {
  const t = Math.max(-3, Math.min(3, X.core.tilt + (X.r.tilt_sig || 0))), held = hold(X.s, cost), v = X.old ? { v: 'none' } : allow(verdict(held, t, X.mixed), X.trust);
  return { t, held, v };
}

export function judge(el, X) {
  const { held, v } = decide(X), P = X.s[X.at], crop = X.crop, best = v.h && held.find(r => r.h === v.h), rep = X.r.replay || {}, N = X.core.news, sig = X.r.signals || [];
  const lead = { store: () => `Holding to ${mon(v.to)} has paid after rent and interest in ${v.win} of 100 past seasons here, with a middle gain of ${v.net}%.`,
    split: () => `Storing looks only slightly better than selling. To ${mon(v.to)} the middle result is ${pc(v.net)} after costs, and it paid in ${v.win} of 100 past seasons.`,
    sell: () => v.cut ? `The season here points to a gain of about ${v.net}% by ${mon(v.to)}, but the same advice for ${crop} lost money when replayed across the country, so the portal does not give it.` : v.net > 0 ? `Even the best holding period, to ${mon(v.to)}, gives about ${v.net}% after costs and paid in ${v.win < 50 ? 'only ' : ''}${v.win} of 100 past seasons.` : `After rent, interest and weight loss, no holding period has a gain worth the risk. The best one, to ${mon(v.to)}, gives ${pc(v.net)}.`,
    none: () => X.old ? `The newest price here is from ${mon(X.at)}, which is too old to judge. Choose a nearby district or the state.` : 'This place has fewer than five past years of prices for this month. Use the state figure instead.' }[v.v]();
  const Y = X.s[shift(X.at, -12)], msp = X.core.msp, w = [];
  if (best) w.push([dir(best.mid / P - 1 > .02 ? 1 : best.mid / P - 1 < -.02 ? -1 : 0), 'Season', `From ${mon(X.at).split(' ')[0]}, prices here have usually moved ${pc(100 * (best.mid / P - 1))} by ${mon(best.to)}. Typical range ${rs(best.lo)} to ${rs(best.hi)}.`]);
  const F = X.r.factor;
  if (F && crop === 'paddy') { const m = X.sim(); if (m) w.push([dir(m[0].h2[1] / F.h2 - 1), 'Next harvest', `July to December ${F.y0 + 1} is centred on ${rs(m[0].h2[1])}, against ${rs(F.h2)} in the same months of ${F.y0}. A price ${F.h2 / F.msp0 > 1.15 ? 'this far above' : 'near'} the support price tends to ${F.b[3] < 0 && F.h2 / F.msp0 > 1.15 ? 'fall back' : 'hold'} once the next crop is normal.`]); }
  for (const s of sig.filter(s => s.vote).slice(0, 3)) w.push([dir(s.vote), s.name, `Now ${s.band} (${num(s)}). After similar readings, prices beat the usual season ${s.up} times in 100 over six months (${s.years} different years).`]);
  w.push([dir(Math.abs(N.index) < 12 ? 0 : N.index), 'News', `The news index is ${N.index > 0 ? '+' : ''}${N.index} on a scale from −100 to +100. Today that moves the expected gain by ${pc(X.core.tilt)}.${N.stories[0] ? ` Biggest story: “${N.stories[0].t}” (${N.stories[0].src}, ${day(N.stories[0].d)}).` : ''}`]);
  const T = X.r.test?.['6'], conf = !T ? 'Low' : T.years >= 12 && T.season < T.same ? 'Medium' : 'Low';
  el.innerHTML = `<h2>${{ store: `Holding ${crop} here has paid from this month`, split: `Holding ${crop} here pays only a little more`, sell: `Holding ${crop} here is unlikely to pay`, none: X.old ? 'No recent prices here' : 'Too few years of prices here' }[v.v]}</h2>
   <div class="act"><div class="w">${WORD[v.v]}</div><p>${lead}</p>${v.v === 'none' ? '' : `<small>Assumes ${rs(cost.store)} rent a quintal each month, ${cost.interest}% yearly interest and ${cost.loss}% weight loss a month. Change these in Sell or store. Confidence: ${conf.toLowerCase()}.</small>`}</div>
   <dl class="facts"><div><dt>${crop === 'paddy' ? 'Paddy' : 'Rice'}, ${mon(X.at)}</dt><dd>${rs(P)}<small>a quintal, month average</small></dd></div>
   <div><dt>One year ago</dt><dd class="${Y ? cls(P - Y) : ''}">${Y ? pc(100 * (P / Y - 1), 0) : 'n/a'}<small>${Y ? 'from ' + rs(Y) : 'no price then'}</small></dd></div>
   <div><dt>${crop === 'paddy' ? 'Against support price' : 'Rice against paddy'}</dt><dd>${crop === 'paddy' ? pc(100 * (P / msp - 1), 0) : X.ratio ? X.ratio.toFixed(2) + ' times' : 'n/a'}<small>${crop === 'paddy' ? 'support price ' + rs(msp) : 'price of rice over paddy'}</small></dd></div>
   <div><dt>In 6 months</dt><dd>${X.r.path?.[5] ? rs(X.r.path[5][1]) : 'n/a'}<small>${X.r.path?.[5] ? rs(X.r.path[5][2]) + ' to ' + rs(X.r.path[5][3]) : 'needs 5 years'}</small></dd></div></dl>
   ${X.mixed ? '<p class="note"><b>Basmati and common paddy share one average here.</b> The average rises when common paddy stops arriving, so part of any later “gain” is only a change in what is sold. This place is never given a Store judgment; check the price of your own variety.</p>' : ''}<h3>Why</h3><ul class="why">${w.map(([d, b, x]) => `<li>${ic(d)}<div><b>${esc(b)}.</b> ${esc(x)}</div></li>`).join('')}</ul>
   ${rep.sell || rep.split || rep.store ? `<h3>Has this rule worked here?</h3><p>${['store', 'split', 'sell'].filter(k => rep[k]).map(k => k === 'sell' ? `When it said sell (${rep[k].n} harvest months in ${rep[k].years} years), selling was right ${rep[k].right}% of the time; holding instead would have returned ${pc(rep[k].avg)}.` : `When it said ${WORD[k].toLowerCase()} (${rep[k].n} harvest months in ${rep[k].years} years), holding paid ${rep[k].right}% of the time and returned ${pc(rep[k].avg)} on average.`).join(' ')}</p><p class="note">Each past month was judged with only the prices known then.</p>` : ''}
   <h3>The next 12 months</h3>${legend([{ name: 'Actual', color: C[0] }, { name: 'Expected', color: C[1] }, { name: 'Range that held 8 times in 10 in tests', color: '#F0DDBB' }])}<div class="ch"></div>`;
  const path = X.r.path || [], a = { [X.at]: P }, b = { [X.at]: [P, P] }; path.forEach(p => { a[p[0]] = p[1]; b[p[0]] = [p[2], p[3]]; });
  line($('.ch', el), { from: shift(X.at, -36), height: 270, series: [{ name: 'Actual', color: C[0], s: X.s }, ...(path.length ? [{ name: 'Expected', color: C[1], s: a, band: b, dash: '6 5' }] : [])], refs: crop === 'paddy' ? [{ v: msp, name: 'Support price' }] : [] });
}

let cmp = [], view = 'rs', span = 60;
export function prices(el, X) {
  el.innerHTML = `<h2>Compare prices</h2><p>Add any state, district or variety, or put rice beside paddy. Up to five lines.</p>
   <div class="ctl"><div class="seg" role="group" aria-label="Period">${[[12, '1 year'], [36, '3 years'], [60, '5 years'], [120, '10 years'], [0, 'All']].map(([n, t]) => `<button data-span="${n}" aria-pressed="${span === n}">${t}</button>`).join('')}</div>
   <div class="seg" role="group" aria-label="Scale"><button data-view="rs" aria-pressed="${view === 'rs'}">Rupees</button><button data-view="ix" aria-pressed="${view === 'ix'}">Start = 100</button><button data-view="yy" aria-pressed="${view === 'yy'}">1-year change</button></div></div>
   <div class="ctl"><select id="add" aria-label="Add a line"><option value="">Add a line</option></select><div class="chips"></div></div><div class="ch"></div>
   <h3>Usual season</h3><p>How far each month sits above or below its own year, in the middle of the last 12 years.</p><div class="ch se"></div>
   <p><button class="btn" id="csv">Download these prices (CSV)</button></p>`;
  const sel = $('#add', el), other = X.crop === 'paddy' ? 'rice' : 'paddy', og = (n, a) => a.length ? `<optgroup label="${n}">${a.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join('')}</optgroup>` : '';
  sel.innerHTML += og('Same place', [[`${other}|${X.state || ''}|${X.district || ''}`, `${other === 'rice' ? 'Rice' : 'Paddy'} in ${X.district || X.state || 'India'}`]]) + og('Varieties here', Object.keys(X.vars).sort().map(v => [`v|${v}`, v]))
    + og('States', [[`${X.crop}||`, 'All India'], ...Object.keys(X.core.crops[X.crop].states).map(s => [`${X.crop}|${s}|`, s])]) + (X.state ? og(`Districts of ${X.state}`, Object.keys(X.file.d).map(d => [`${X.crop}|${X.state}|${d}`, d])) : '');
  const draw = () => {
    const all = [{ name: X.place + (X.crop === 'rice' ? ' rice' : ''), s: X.s, fix: 1 }, ...cmp].slice(0, 5).map((l, i) => ({ ...l, color: C[i] })), end = all.map(l => lastOf(l.s)).sort().pop(), from = span ? shift(end, -span) : null;
    const tr = l => { if (view === 'rs') return l.s; const o = {}; if (view === 'yy') { for (const k in l.s) { const p = l.s[shift(k, -12)]; if (p) o[k] = 100 * (l.s[k] / p - 1); } return o; } const st = all.map(z => Object.keys(z.s).filter(k => !from || k >= from).sort()[0]).sort().pop(), k0 = Object.keys(l.s).filter(k => k >= st).sort()[0]; for (const k in l.s) if (k >= k0) o[k] = 100 * l.s[k] / l.s[k0]; return o; };
    $('.chips', el).innerHTML = all.map((l, i) => `<span class="chip"><i style="background:${l.color}"></i>${esc(l.name)}${l.fix ? '&nbsp;' : `<button data-rm="${i - 1}" aria-label="Remove ${esc(l.name)}">×</button>`}</span>`).join('');
    const st = all.map(z => Object.keys(z.s).sort()[0]).sort().pop();
    line($('.ch', el), { from: view === 'ix' && (!from || st > from) ? st : from, height: 320, series: all.map(l => ({ name: l.name, color: l.color, s: tr(l) })), fmt: view === 'rs' ? rs : view === 'yy' ? v => pc(v, 0) : v => Math.round(v), zero: view === 'yy', refs: view === 'rs' && X.crop === 'paddy' && all.length < 3 ? [{ v: X.core.msp, name: 'Support price now' }] : [], shade: X.core.annual.curbs });
  };
  sel.onchange = async () => { const v = sel.value; sel.value = ''; if (!v || cmp.length > 3) return; if (v.startsWith('v|')) { const n = v.slice(2); cmp.push({ name: `${n} (${X.place})`, s: open(X.vars[n]) }); } else { const [c, s, d] = v.split('|'), o = await X.load(c, s, d); if (!o) { showTip(); return; } cmp.push({ name: (d || s || 'All India') + (c === 'rice' ? ' rice' : ''), s: o }); } draw(); };
  el.onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.span) span = +b.dataset.span; else if (b.dataset.view) view = b.dataset.view; else if (b.dataset.rm) cmp.splice(+b.dataset.rm, 1); else if (b.id === 'csv') return csv(X); else return; el.querySelectorAll('[data-span]').forEach(x => x.setAttribute('aria-pressed', +x.dataset.span === span)); el.querySelectorAll('[data-view]').forEach(x => x.setAttribute('aria-pressed', x.dataset.view === view)); draw(); };
  draw();
  const se = X.r.season || []; bars($('.se', el), { height: 190, bars: se.some(Boolean) ? se.map((v, i) => ({ k: months[i], v: v?.[0] ?? null, color: v?.[0] >= 0 ? UP : DOWN, top: v ? pc(v[0], 0) : '', dim: i + 1 !== +X.at.slice(5, 7), tip: v && `<b>${months[i]}</b><span>${pc(v[0])} against its year<em>${v[1]} years</em></span>` })) : [], none: 'Needs at least three full years.' });
}
function csv(X) {
  const all = [{ name: X.place, s: X.s }, ...cmp], ks = [...new Set(all.flatMap(l => Object.keys(l.s)))].sort(), t = ['month,' + all.map(l => `"${l.name.replace(/"/g, '')}"`).join(','), ...ks.map(k => k + ',' + all.map(l => l.s[k] ?? '').join(','))].join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([t], { type: 'text/csv' })); a.download = `${X.crop}-${X.place}.csv`.toLowerCase().replace(/[^a-z0-9.]+/g, '-'); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

export function store(el, X, again) {
  const F = [['qty', 'Quantity, quintals', qty, 1], ['price', 'Price today, ₹ a quintal', X.s[X.at], 10], ['store', 'Rent, ₹ a quintal a month', cost.store, 1], ['interest', 'Interest, % a year', cost.interest, .5], ['loss', 'Weight loss, % a month', cost.loss, .1]];
  el.innerHTML = `<h2>Sell now, or store?</h2><p>Enter your own costs. The bars show what is left after rent, interest and weight loss, compared with selling today.</p><div class="in">${F.map(([k, t, v, s]) => `<label>${t}<input type="number" inputmode="decimal" min="0" step="${s}" data-k="${k}" value="${v}"></label>`).join('')}</div><div class="act"></div><div class="ch"></div><div class="tw"></div><p class="note">The chance is the share of past years in which holding to that month paid, at these costs. The middle price is pulled toward today when there are few years.</p>`;
  let price = X.s[X.at];
  const draw = () => {
    const r = hold(X.s, cost, price), t = Math.max(-3, Math.min(3, X.core.tilt + (X.r.tilt_sig || 0))), v = X.old ? { v: 'none' } : allow(verdict(r, t, X.mixed), X.trust), b = r.find(x => x.h === v.h);
    $('.act', el).innerHTML = v.v === 'none' ? `<div class="w">Not enough data</div><p>${X.old ? `The newest price is from ${mon(X.at)}. ` : ''}Choose a nearby district or the state instead.</p>` : `<div class="w">${WORD[v.v]}</div><p>${v.v === 'sell' ? `The best holding period is to ${mon(v.to)}, and it is expected to ${v.net < 0 ? 'lose' : 'add only'} about ${rs(Math.abs(v.net) / 100 * price * qty)} on ${qty} quintals.` : `${v.v === 'split' ? 'Sell about half now and hold the rest' : 'Hold'} to ${mon(v.to)}. Expected gain on ${v.v === 'split' ? qty / 2 : qty} quintals: about ${rs(v.net / 100 * price * qty * (v.v === 'split' ? .5 : 1))} after costs.`} It paid in ${b.win} of 100 past years.${Math.abs(t) >= .1 ? ` This includes ${pc(t)} for today’s signals and news, which the bars below leave out.` : ''}</p>`;
    bars($('.ch', el), { height: 210, bars: r.map(x => ({ k: mon(x.to).replace(' 20', ' ’'), v: x.net, top: pc(x.net), color: x.net >= 0 ? UP : DOWN, tip: `<b>Hold to ${mon(x.to)}</b><span>Expected price<em>${rs(x.mid)}</em></span><span>After costs<em>${pc(x.net)}</em></span><span>Chance it pays<em>${x.win}%</em></span>` })) });
    $('.tw', el).innerHTML = `<table><tr><th>Hold to</th><th>Expected price</th><th>Usual range</th><th>Result a quintal</th><th>Chance it pays</th><th>Best and worst year</th></tr>${r.map(x => { const p = [...x.past].sort((a, b) => a[1] - b[1]), lo = p[0], hi = p[p.length - 1]; return `<tr><td>${mon(x.to)}</td><td>${rs(x.mid)}</td><td>${rs(x.lo)} to ${rs(x.hi)}</td><td class="${cls(x.net)}">${x.net < 0 ? '−' : '+'}${rs(Math.abs(x.net / 100 * price))}</td><td>${x.win}% of ${x.n}</td><td>${hi[0]} ${pc(hi[1], 0)}, ${lo[0]} ${pc(lo[1], 0)}</td></tr>`; }).join('')}</table>`;
  };
  el.oninput = e => { const k = e.target.dataset.k, v = parseFloat(e.target.value); if (!k || !(v >= 0)) return; if (k === 'qty') qty = v; else if (k === 'price') { if (v > 0) price = v; } else { cost[k] = v; try { localStorage.cost = JSON.stringify({ store: cost.store, interest: cost.interest, loss: cost.loss }); } catch { /* private window */ } again(); } draw(); };
  draw();
}

export function trade(el, X) {
  const g = X.r.grid, m0 = +X.at.slice(5, 7) - 1;
  let top = []; g?.forEach((r, m) => r.forEach((c, i) => c && top.push({ m, h: i + 1, v: c[0], w: c[1], n: c[2] }))); top = top.filter(t => t.n >= 8 && t.w >= 60 && t.v > 0).sort((a, b) => b.v * b.w - a.v * a.w).slice(0, 5);
  const now = g?.[m0]?.map((c, i) => c && { h: i + 1, v: c[0], w: c[1], n: c[2] }).filter(Boolean).sort((a, b) => b.v - a.v)[0];
  const sm = Object.entries(X.core.crops[X.crop].states).filter(([, s]) => s && s.at >= shift(X.at, -1)).sort((a, b) => a[1].p - b[1].p);
  el.innerHTML = `<h2>${now ? now.v > 3 && now.w >= 60 ? `Buying now has usually paid` : now.v > 0 ? 'Buying now is close to break-even' : 'Buying now has usually lost money' : 'Buy and trade'}</h2>
   <p>${now ? `A trader who bought in ${months[m0]} and sold ${now.h} month${now.h > 1 ? 's' : ''} later had a middle result of ${pc(now.v)} after all costs, and made money in ${now.w} of 100 years (${now.n} years).` : 'This place needs at least five years of prices.'}</p>
   ${g ? `<h3>Buy in one month, sell later: middle result after costs</h3><div class="tw"><table class="heat"><tr><th>Buy in</th>${[1, 2, 3, 4, 5, 6, 7, 8].map(h => `<th>${h} mo</th>`).join('')}</tr>${g.map((r, m) => `<tr><th>${months[m]}</th>${r.map((c, i) => c ? `<td class="${m === m0 ? 'now' : ''}" style="background:${heat(c[0], 14)}" data-t="<b>Buy ${months[m]}, sell ${months[(m + i + 1) % 12]}</b><span>Middle result<em>${pc(c[0])}</em></span><span>Years in profit<em>${c[1]}% of ${c[2]}</em></span>">${Math.abs(c[0]) < .5 ? 0 : (c[0] > 0 ? '+' : '−') + Math.abs(c[0]).toFixed(0)}</td>` : '<td>·</td>').join('')}</tr>`).join('')}</table></div><p class="note">Last 15 years. Costs: ${rs(COST.store)} rent a month, ${COST.interest}% interest, ${COST.loss}% weight loss a month and ${COST.trade}% for the round trip. The outlined row is this month.</p>` : ''}
   ${top.length ? `<h3>Trades that paid most often here</h3><div class="tw"><table><tr><th>Buy</th><th class="l">Sell</th><th>Middle result</th><th>Years in profit</th></tr>${top.map(t => `<tr><td>${months[t.m]}</td><td class="l">${months[(t.m + t.h) % 12]}</td><td class="up">${pc(t.v)}</td><td>${t.w}% of ${t.n}</td></tr>`).join('')}</table></div><p class="note">These are the best of 96 combinations, so some of the lead is luck. Treat small gaps between them as noise.</p>` : ''}
   <h3>Cheapest and dearest states now</h3><div class="ch"></div><p class="note">A gap between states includes variety and quality. Take off freight, market fee and bags before you count it as profit.</p>`;
  el.onpointermove = e => { const t = e.target.closest('[data-t]'); showTip(t ? t.dataset.t : '', e.clientX, e.clientY); }; el.onpointerleave = () => showTip();
  bars($('.ch', el), { height: 240, fmt: v => rs(v), left: 58, lab: 1.6, bars: sm.map(([n, s]) => ({ k: n.length > 9 ? n.split(' ').map(w => w[0]).join('') : n, v: s.p, color: n === X.state ? C[1] : C[0], tip: `<b>${n}</b><span>${mon(s.at)}<em>${rs(s.p)}</em></span>`, go: () => X.go({ state: n, district: null }) })) });
}

export function mandi(el, X) {
  const now = X.r.now || [], vs = Object.entries(X.vars).map(([n, a]) => { const s = open(a), k = lastOf(s); return { n, k, p: s[k], y: s[shift(k, -12)] }; }).filter(v => v.k >= shift(X.at, -2)).sort((a, b) => b.p - a.p);
  const named = vs.filter(v => !/^(other|paddy|common|dhan|fine|rice|medium)$/i.test(v.n)).length > 1;
  const mk = Object.entries(X.r.mk || {}).map(([n, a]) => { const s = open(a), k = lastOf(s); return { n, s, k, p: s[k], y: s[shift(k, -12)] }; }).filter(v => v.k >= shift(X.at, -2)).sort((a, b) => b.p - a.p);
  el.innerHTML = `<h2>Mandis and varieties</h2>
   ${X.district ? '' : `<p>Choose a district to see each mandi. ${X.state ? 'Varieties below are averages for the state.' : 'Choose a state to see varieties.'}</p>`}
   ${now.length ? `<h3>Newest daily prices in ${esc(X.district)}</h3><div class="tw"><table><tr><th>Mandi</th><th class="l">Variety</th><th>Day</th><th>Price</th><th>Since the day before</th></tr>${now.slice(0, 24).map(r => `<tr><td>${esc(r[0])}</td><td class="l">${esc(r[1])}</td><td>${day(r[2])}</td><td><b>${rs(r[3])}</b></td><td class="${r[4] ? cls(r[3] - r[4]) : ''}">${r[4] ? (r[3] === r[4] ? 'same' : pc(100 * (r[3] / r[4] - 1))) : ''}</td></tr>`).join('')}</table></div><p class="note">A big jump in one mandi often means a different variety came that day.</p>` : ''}
   ${X.r.day?.length > 5 ? '<h3>District middle price, day by day</h3><div class="ch dy"></div>' : ''}
   ${mk.length ? `<h3>Month average by mandi</h3><div class="ch mk"></div>` : ''}
   <h3>${named ? `Varieties in ${esc(X.district && X.r.var && Object.keys(X.r.var).length ? X.district : X.state)}` : 'Varieties'}</h3>${named ? rows(vs.slice(0, 26).map(v => ({ k: esc(v.n), v: v.p, note: v.y ? `<span class="${cls(v.p - v.y)}">${pc(100 * (v.p / v.y - 1), 0)} in a year</span>` : mon(v.k) }))) : `<p class="none">${X.state ? `Mandis in ${esc(X.place)} report ${X.crop} without naming the variety. Chhattisgarh mandis name them, so choose that state to compare HMT, Shriram, 1010 or BPT.` : 'Choose a state.'}</p>`}`;
  if ($('.dy', el)) { const d = X.r.day, mx = Math.max(...d.map(x => x[1])); bars($('.dy', el), { height: 190, left: 58, fmt: v => rs(v), bars: d.slice(-45).map(([k, v]) => ({ k: day(k), v, color: C[0], tip: `<b>${day(k)}</b><span>Middle price<em>${rs(v)}</em></span>` })) }); }
  if ($('.mk', el)) bars($('.mk', el), { height: 210, left: 58, fmt: v => rs(v), refs: X.crop === 'paddy' ? [{ v: X.core.msp, name: 'Support price' }] : [], bars: mk.map(m => ({ k: m.n, v: m.p, color: C[0], top: rs(m.p), tip: `<b>${esc(m.n)}</b><span>${mon(m.k)}<em>${rs(m.p)}</em></span>${m.y ? `<span>One year<em>${pc(100 * (m.p / m.y - 1))}</em></span>` : ''}` })) });
}

export function drivers(el, X) {
  const F = X.r.factor, S = X.r.signals || [];
  el.innerHTML = `<h2>What moves the price here</h2>
   ${F ? `<p>Three things explain ${Math.round(100 * F.r2)}% of the harvest-to-harvest changes since ${F.con[0][0]}: the size of India’s rice crop, the support price, and how high the last price already was.</p>
   <dl class="facts"><div><dt>Crop 1% smaller</dt><dd class="${cls(-F.b[1])}">${pc(-F.b[1])}</dd></div><div><dt>Support price 1% higher</dt><dd class="${cls(F.b[2])}">${pc(F.b[2])}</dd></div><div><dt>Last price 10% higher</dt><dd class="${cls(F.b[3])}">${pc(100 * (Math.exp(F.b[3] * Math.log(1.1)) - 1))}</dd></div><div><dt>Right direction, blind test</dt><dd>${F.right} of ${F.blind.length}<small>years it had not seen</small></dd></div></dl>
   <h3>What pushed each harvest price</h3>${legend([['Rice crop size', C[0]], ['Support price', C[1]], ['Last price level', C[2]], ['Usual rise', '#C9D3E0'], ['Not explained', '#8696AC'], ['Actual change', INK]].map(([name, color]) => ({ name, color })))}<div class="ch dr"></div><div class="tw"><table><tr><th>Jul to Dec</th><th>Actual change</th><th>Crop size</th><th>Support price</th><th>Last price level</th><th>Usual rise</th><th>Not explained</th></tr>${F.con.slice(-12).reverse().map(c => `<tr><td>${c[0]}</td><td><b class="${cls(c[5])}">${pc(c[5])}</b></td>${[c[1], c[2], c[3], F.avg, c[4]].map(v => `<td>${pc(v)}</td>`).join('')}</tr>`).join('')}</table></div>
   <p class="note">${F.miss < F.base ? `In the blind test it missed by ${F.miss} points on average, against ${F.base} for simply assuming the usual rise.` : `It explains the past well, but in the blind test it missed by ${F.miss} points on average, no better than assuming the usual rise (${F.base}). Read it as an explanation, and use the range in Next 3 years, not the middle figure alone.`}</p>` : `<p>The driver model needs at least 12 years of July to December prices${X.crop === 'rice' ? ' and is built for paddy' : ''}. ${X.district ? 'Choose the state, or Chandrapur, to see it.' : ''}</p>`}
   <h3>Signals today</h3>${S.length ? `<p>Each signal is split into low, middle and high thirds of its own history. The last columns show what prices did over the next six months, beyond the usual season.</p><div class="tw"><table><tr><th>Signal</th><th>Now</th><th class="l">Level</th><th>Later change</th><th>Rose</th><th>Years</th><th class="l">Reading</th></tr>${S.map(s => `<tr><td>${esc(s.name)}</td><td>${num(s)}</td><td class="l">${s.band}</td><td class="${cls(s.after)}">${pc(s.after)}</td><td>${s.up}%</td><td>${s.years}</td><td class="l">${s.vote > 0 ? 'Up' : s.vote < 0 ? 'Down' : 'Unclear'}</td></tr>`).join('')}</table></div><p class="note">Months next to each other share the same weather and crop, so count the years, not the months. With eight signals, one or two will look strong by chance.</p>` : '<p class="none">Signals need at least five years of prices.</p>'}`;
  if (F) stack($('.dr', el), { height: 280, label: 'Parts of each yearly change', colors: [C[0], C[1], C[2], '#C9D3E0', '#8696AC'], rows: F.con.map(c => ({ k: String(c[0]), parts: [c[1], c[2], c[3], F.avg, c[4]], total: c[5], tip: `<b>Jul to Dec ${c[0]}: ${pc(c[5])}</b>` + [['Rice crop size', c[1], C[0]], ['Support price', c[2], C[1]], ['Last price level', c[3], C[2]], ['Usual rise', F.avg, '#C9D3E0'], ['Not explained', c[4], '#8696AC']].map(([n, v, k]) => `<span><i style="background:${k}"></i>${n}<em>${pc(v)}</em></span>`).join('') })) });
}

const S0 = { mon: 99, msp: 3, curb: 0, mode: 'mix' };
export function future(el, X) {
  const F = X.r.factor; if (!F) { el.innerHTML = `<h2>Next three years</h2><p>${X.crop === 'rice' ? 'The three-year model is built for paddy. Switch to paddy to use it.' : 'This place does not have the 12 years of harvest prices the model needs. Choose the state, or a district such as Chandrapur.'}</p>`; return; }
  const y = F.y0 + 1; S0.mode ||= 'mix';
  el.innerHTML = `<h2>${esc(X.place)}, ${y} to ${y + 2}</h2><p>Move the sliders to see how the rain, support price and export policy of ${y} change the price. The later years use every monsoon since 2000.</p>
   <div class="ctl"><div class="seg" role="group" aria-label="Monsoon"><button data-m="mix">All monsoons, weighted</button><button data-m="77">Severe drought</button><button data-m="87">Dry like 2026</button><button data-m="99">Normal</button><button data-m="106">Good</button></div></div>
   <div class="sl"><label>Monsoon ${y}, % of normal<input type="range" data-s="mon" min="75" max="112" value="${S0.mon}"><output></output></label><label>Support price rise a year<input type="range" data-s="msp" min="0" max="10" step=".5" value="${S0.msp}"><output></output></label><label>Export curb effect in ${y}<input type="range" data-s="curb" min="-15" max="0" value="${S0.curb}"><output></output></label></div>
   <div class="ch"></div><div class="tw"></div><p class="note"></p>`;
  const draw = () => {
    const mix = S0.mode === 'mix', r = X.sim(mix ? null : S0.mon, S0.msp / 100, S0.curb / 100), o = el.querySelectorAll('output'); o[0].textContent = mix ? 'mixed' : S0.mon + '%'; o[1].textContent = S0.msp + '%'; o[2].textContent = pc(S0.curb, 0);
    el.querySelectorAll('[data-m]').forEach(b => b.setAttribute('aria-pressed', mix ? b.dataset.m === 'mix' : b.dataset.m === String(S0.mon)));
    const s = { [X.at]: X.s[X.at] }, b = { [X.at]: [X.s[X.at], X.s[X.at]] }; r.forEach((z, i) => { for (const [k, h] of [['-04', 'h1'], ['-10', 'h2']]) { s[y + i + k] = z[h][1]; b[y + i + k] = [z[h][0], z[h][2]]; } });
    line($('.ch', el), { from: shift(X.at, -96), height: 300, gap: 8, series: [{ name: 'Actual', color: C[0], s: X.s }, { name: 'Middle of 4,000 runs', color: C[1], s, band: b }], refs: [{ v: X.core.msp, name: 'Support price now' }] });
    $('.tw', el).innerHTML = `<table><tr><th>Period</th><th>Low (1 in 10)</th><th>Middle</th><th>High (1 in 10)</th></tr>${r.flatMap((z, i) => [[`Jan to Jun ${y + i}`, z.h1], [`Jul to Dec ${y + i}`, z.h2], [`<b>Year ${y + i}</b>`, z.yr]]).map(([n, v]) => `<tr><td>${n}</td><td>${rs(v[0])}</td><td><b>${rs(v[1])}</b></td><td>${rs(v[2])}</td></tr>`).join('')}</table>`;
    $('.note', el).textContent = `Built from ${F.n} harvests. Past misses are added back in, so the range is as wide as the model has really been wrong. The export curbs of 2007 and 2022 to 2023 had no measurable effect on Chandrapur prices, so that slider is only a what-if.` + (F.good ? '' : ' In blind tests the model’s middle figure was no better than the usual rise, so lean on the range.');
  };
  el.oninput = e => { const k = e.target.dataset.s; if (!k) return; S0[k] = +e.target.value; if (k === 'mon') S0.mode = 'set'; draw(); };
  el.onclick = e => { const m = e.target.closest('[data-m]')?.dataset.m; if (!m) return; if (m === 'mix') S0.mode = 'mix'; else { S0.mode = 'set'; S0.mon = +m; el.querySelector('[data-s=mon]').value = m; } draw(); };
  draw();
}

export function rain(el, X) {
  const Cc = X.core, st = X.state && Cc.rain[X.state] ? X.state : 'Maharashtra', R = Cc.rain[st], O = Cc.outlook?.s?.[st], E = Cc.enso || {}, oni = E.oni || {}, k = lastOf(oni) || '', wk = Object.keys(E.week || {}).sort().pop(), P = E.prob || [];
  const jj = P.find(p => p[0] === 'JAS') || P[P.length - 1], ys = Object.entries(R?.years || {}).map(([y, v]) => [+y, v]).sort((a, b) => a[0] - b[0]);
  el.innerHTML = `<h2>${oni[k] >= .5 ? `El Niño is on, at ${oni[k].toFixed(1)}°C` : oni[k] <= -.5 ? `La Niña is on, at ${oni[k].toFixed(1)}°C` : `The Pacific is neutral, at ${(oni[k] ?? 0).toFixed(1)}°C`}</h2>
   <p>${jj ? `NOAA gives El Niño a ${jj[3]}% chance for ${SEAS[jj[0]] || jj[0]}. ` : ''}${wk ? `Last week’s sea surface reading was ${E.week[wk] > 0 ? '+' : ''}${E.week[wk].toFixed(1)}°C. ` : ''}Five of the six driest Indian monsoons since 2000 came with an El Niño.</p>
   <h3>Pacific sea temperature against normal</h3><div class="ch o"></div>
   ${P.length ? `<h3>Chances for the seasons ahead</h3>${legend([{ name: 'El Niño', color: C[4] }, { name: 'Neutral', color: '#B7C3D3' }, { name: 'La Niña', color: C[0] }])}<div class="pb"></div>` : ''}
   <h3>${st}: monsoon rain, % of its own average</h3>${X.state && X.state !== st ? `<p class="note">No rice-belt rain point for ${esc(X.state)}, so this shows ${st}.</p>` : ''}<div class="ch y"></div>
   ${O ? `<div class="two"><div><h3>Next 16 days, mm</h3><div class="ch d"></div></div><div><h3>Next months against normal, mm</h3><div class="ch s"></div></div></div><p class="note">Month outlooks this far ahead are often wrong. They show a lean, not a forecast to bet on.</p>` : ''}`;
  line($('.o', el), { height: 220, from: '2004-01', fmt: v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1), zero: true, series: [{ name: 'El Niño index', color: C[4], s: oni }], refs: [{ v: .5, name: 'El Niño above this' }, { v: -.5, name: 'La Niña below this' }] });
  if (P.length) $('.pb', el).innerHTML = P.map(p => `<div style="display:grid;grid-template-columns:92px 1fr 48px;gap:10px;align-items:center;margin:5px 0"><span>${SEAS[p[0]] || p[0]}</span><span style="display:flex;gap:2px;height:18px">${[[p[3], C[4]], [p[2], '#B7C3D3'], [p[1], C[0]]].map(([v, c]) => v ? `<i style="width:${v}%;background:${c};border-radius:3px"></i>` : '').join('')}</span><b>${p[3]}%</b></div>`).join('');
  bars($('.y', el), { height: 210, fmt: v => Math.round(v) + '%', refs: [{ v: 100, name: '' }], bars: ys.map(([y, v]) => ({ k: y, v, color: v < 90 ? C[4] : v > 110 ? C[0] : '#9DB0C8', tip: `<b>${y}</b><span>Rain<em>${v}% of normal</em></span>${Cc.annual.monsoon[y] ? `<span>All India (IMD)<em>${Cc.annual.monsoon[y]}%</em></span>` : ''}` })) });
  if (O) { bars($('.d', el), { height: 170, left: 34, fmt: v => Math.round(v), bars: O.days.map((d, i) => ({ k: day(d), v: O.mm[i], color: C[0], tip: `<b>${day(d)}</b><span>Rain<em>${(O.mm[i] ?? 0).toFixed(1)} mm</em></span><span>High<em>${Math.round(O.hi[i])}°C</em></span>` })) }); bars($('.s', el), { height: 170, left: 40, fmt: v => Math.round(v), bars: O.months.map((m, i) => ({ k: mon(m).split(' ')[0], v: O.anom[i], color: O.anom[i] < 0 ? C[4] : C[0], tip: `<b>${mon(m)}</b><span>Expected<em>${Math.round(O.mean[i])} mm</em></span><span>Against normal<em>${Math.round(O.anom[i])} mm</em></span>` })) }); }
}

let topic = '';
const TN = { export_curb: 'Export rules', export_demand: 'Export demand', world_price: 'World rice price', support: 'Support price and bonus', procurement: 'Government buying', stocks: 'Government stocks', ethanol: 'Ethanol', crop_down: 'Smaller crop', crop_up: 'Bigger crop', monsoon_bad: 'Weak rain', monsoon_good: 'Good rain', enso: 'El Niño', price: 'Mandi prices', input_cost: 'Fertiliser' };
export function news(el, X) {
  const N = X.core.news, O = X.core.newsold, T = Object.entries(N.topics || {}).filter(([, v]) => Math.abs(v) >= .1).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])), h = Object.entries(N.hist || {}).sort();
  el.innerHTML = `<h2>${N.index > 12 ? 'News points to firmer prices' : N.index < -12 ? 'News points to softer prices' : 'News is evenly balanced'}</h2>
   <p>${N.n} headlines from the last 45 days, in English, Marathi and Hindi. Written rules give each one a topic, a direction and a strength, and copies of one story count once. News loses half its weight every ten days.</p>
   <div class="gauge" role="img" aria-label="News index ${N.index}"><i style="left:50%"></i></div><div class="lg" style="justify-content:space-between"><span>Lower prices</span><b style="font-size:22px;color:${INK}">${N.index > 0 ? '+' : ''}${N.index}</b><span>Higher prices</span></div>
   ${T.length ? `<h3>Weight by topic</h3>${swing(T.map(([t, v]) => ({ k: TN[t] || t, v })))}<p class="note">El Niño, weak rain and a smaller crop are one story, so together they share one limit.</p>` : ''}
   ${O ? `<h3>Did old headlines help?</h3><p>${['3', '6', '1'].filter(k => O[k]).slice(0, 1).map(k => `Over ${O[k].n} months, the third with the most “up” headlines was followed by prices ${pc(O[k].high)} against the usual season ${k} months later, and the third with the most “down” headlines by ${pc(O[k].low)}. The link is ${Math.abs(O[k].r) < .15 ? 'too weak to trade on' : Math.abs(O[k].r) < .3 ? 'weak' : 'moderate'} (correlation ${O[k].r}).`).join('')} So news may move the expected gain by ${X.core.newscap}% at most. That limit rises by itself if the link becomes real.</p>` : `<p class="note">News moves the expected gain by ${X.core.newscap ?? .5}% at most, because its past record has not been proven yet.</p>`}
   <div class="ctl"><label for="tp">Topic</label><select id="tp"><option value="">All topics</option>${T.map(([t]) => `<option value="${t}" ${t === topic ? 'selected' : ''}>${TN[t] || t}</option>`).join('')}</select></div><ul class="news"></ul>`;
  requestAnimationFrame(() => requestAnimationFrame(() => { const g = $('.gauge i', el); if (g) g.style.left = (50 + N.index / 2) + '%'; }));
  const list = () => { $('.news', el).innerHTML = N.stories.filter(s => !topic || s.topic === topic).slice(0, topic ? 30 : 16).map(s => `<li><span class="s ${cls(s.s)}">${s.s > 0 ? 'Up' : 'Down'} ${Math.abs(s.s).toFixed(1)}</span><a href="${/^https:/.test(s.u) ? esc(s.u) : '#'}" target="_blank" rel="noopener">${esc(s.t)}</a><small>${day(s.d)}, ${esc(s.src)}${s.n > 1 ? ` and ${s.n - 1} more` : ''}. ${esc(s.label)}: found “${s.why.map(esc).join('”, “')}”</small></li>`).join('') || '<li>No headlines on this topic.</li>'; };
  $('#tp', el).onchange = e => { topic = e.target.value; list(); }; list();
}

export function world(el, X) {
  const W = X.core.world, A = X.core.annual, fx = X.core.fx, ys = Object.keys(A.crop).sort(), y = ys[ys.length - 1], th = open(W.thai5), k = lastOf(th), U = X.core.fill || {}, fill = p => Object.entries(U).filter(([a]) => a.startsWith(p)).map(([a, b]) => `${a.slice(p.length)}: ${b}`).join('. ');
  const yr = o => Object.fromEntries(Object.entries(o).map(([a, v]) => [a + '-12', v]));
  el.innerHTML = `<h2>World price, exports and policy</h2>
   <dl class="facts"><div><dt>Thai 5% rice, ${mon(k)}</dt><dd>$${Math.round(th[k])}<small>a tonne</small></dd></div><div><dt>Dollar</dt><dd>₹${fx.last?.[1]?.toFixed(2) ?? 'n/a'}<small>${fx.last ? day(fx.last[0]) : ''}</small></dd></div><div><dt>India’s rice crop, ${y}</dt><dd>${A.crop[y]} Mt<small>${pc(100 * (A.crop[y] / A.crop[y - 1] - 1))} on the year</small></dd></div><div><dt>Rice exports, ${y}</dt><dd>${A.exports[y]} Mt<small>${pc(100 * (A.exports[y] / A.exports[y - 1] - 1))} on the year</small></dd></div></dl>
   <h3>World rice, dollars a tonne</h3>${legend([{ name: 'Thailand 5%', color: C[0] }, { name: 'Vietnam 5%', color: C[1] }])}<div class="ch a"></div>
   <h3>Fertiliser, dollars a tonne</h3>${legend([{ name: 'Urea', color: C[0] }, { name: 'DAP', color: C[1] }])}<div class="ch b"></div>
   <div class="two"><div><h3>Rice crop, million tonnes</h3><div class="ch c"></div></div><div><h3>Exports, million tonnes</h3><div class="ch d"></div></div><div><h3>Stocks at year end, million tonnes</h3><div class="ch e"></div></div><div><h3>Paddy support price, ₹ a quintal</h3><div class="ch f"></div></div></div>
   <p class="note">Shaded years in the price charts are export curbs. ${['crop', 'exports', 'stocks', 'msp', 'monsoon'].map(p => fill(p) && `${p === 'msp' ? 'Support price' : p[0].toUpperCase() + p.slice(1)} ${fill(p)}.`).filter(Boolean).join(' ')}</p>`;
  const f = v => '$' + Math.round(v);
  line($('.a', el), { height: 220, from: '2005-01', fmt: f, series: [{ name: 'Thailand 5%', color: C[0], s: th }, { name: 'Vietnam 5%', color: C[1], s: open(W.viet5) }], shade: A.curbs }); line($('.b', el), { height: 200, from: '2005-01', fmt: f, series: [{ name: 'Urea', color: C[0], s: open(W.urea) }, { name: 'DAP', color: C[1], s: open(W.dap) }] });
  for (const [c, o, ff] of [['.c', A.crop, v => Math.round(v)], ['.d', A.exports, v => Math.round(v)], ['.e', A.stocks, v => Math.round(v)], ['.f', A.msp, v => rs(v)]]) bars($(c, el), { height: 170, left: c === '.f' ? 56 : 36, fmt: ff, bars: Object.keys(o).sort().map(a => ({ k: a, v: o[a], color: a === y ? C[1] : C[0], tip: `<b>${a}</b><span>${c === '.f' ? rs(o[a]) : o[a] + ' Mt'}</span>` })) });
}

function all(X) {
  const A = X.core.replay?.[X.crop]; if (!A?.sell) return '';
  return `<h3>The sell or store rule, replayed in every district</h3><div class="tw"><table><tr><th>When the rule said</th><th>Past cases</th><th>It was right</th><th>Holding returned</th></tr>${['store', 'split', 'sell'].filter(k => A[k]).map(k => `<tr><td>${WORD[k]}</td><td>${A[k].n.toLocaleString('en-IN')} in ${A[k].places} districts</td><td>${A[k].right}%</td><td class="${cls(A[k].avg)}">${pc(A[k].avg)}</td></tr>`).join('')}</table></div><p class="note">Harvest months October to January, judged with only the prices known then, after rent, interest and weight loss. Districts that mix basmati with common paddy are left out. Neighbouring districts move together, so these are far fewer independent cases than the count suggests.</p>`;
}
function rec(X) {
  const L = X.core.record || {}, d = L.done || {};
  if (!d.n) return `<p>From ${L.since ? mon(L.since) : 'now'} on, every forecast is saved when it is made and marked when the month ends. ${L.open || 0} forecasts are waiting for their first result.</p>`;
  return `<p>${d.n} saved forecasts since ${mon(L.since)} have been marked. They missed by ${d.miss}% on average, against ${d.same}% for “no change”, and the real price fell inside the range ${d.inside}% of the time (the aim is 80%).</p>`;
}
export function proof(el, X) {
  const T = X.r.test || {}, S = Object.values(X.core.sources || {}), ok = S.filter(s => s.ok).length, c = X.core.crops[X.crop].count;
  el.innerHTML = `<h2>Track record and sources</h2><p>Every forecast rule was replayed on past months using only what was known then. The test is whether it beats doing nothing, that is, assuming today’s price stays.</p>
   ${Object.keys(T).length ? `<div class="tw"><table><tr><th>${esc(X.place)}, looking ahead</th><th>Season rule missed by</th><th>“No change” missed by</th><th>Months tested</th><th class="l">Better</th></tr>${Object.entries(T).map(([h, t]) => `<tr><td>${h} month${h > 1 ? 's' : ''}</td><td>${t.season}%</td><td>${t.same}%</td><td>${t.n} in ${t.years} years</td><td class="l">${t.season < t.same ? 'Season rule' : 'No change'}</td></tr>`).join('')}</table></div>` : '<p class="none">This place has too few years to test.</p>'}
   ${all(X)}<h3>Live record</h3>${rec(X)}
   ${(X.core.changes || []).length ? `<h3>Judgments that changed</h3><ul class="why">${X.core.changes.slice(0, 8).map(c => `<li>${ic(c.to === 'store' ? 'up' : c.to === 'sell' ? 'down' : 'flat')}<div><b>${esc(c.place)}</b>, ${c.crop}: ${WORD[c.from].toLowerCase()} to ${WORD[c.to].toLowerCase()}, ${day(c.d)}</div></li>`).join('')}</ul>` : ''}
   <h3>Data in this portal</h3><p>${c.states} states, ${c.districts} districts and ${c.prices.toLocaleString('en-IN')} monthly district prices for ${X.crop}, plus daily prices from ${c.markets} mandis. Updated ${new Date(X.core.at).toLocaleString('en-IN', { day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' })}.</p>
   <h3>${ok} of ${S.length} sources answered last time</h3><div class="tw src"><table><tr><th>Source</th><th class="l">Last good update</th><th class="l">Result</th></tr>${S.map(s => `<tr><td><span class="dot ${s.ok ? '' : 'bad'}"></span><a href="${esc(s.url)}" target="_blank" rel="noopener" style="color:inherit">${esc(s.title)}</a></td><td class="l">${s.good ? new Date(s.good).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : 'never'}</td><td class="l" style="white-space:normal">${esc(s.ok ? s.note : 'Did not answer, older data kept. ' + s.error)}</td></tr>`).join('')}</table></div>`;
}
