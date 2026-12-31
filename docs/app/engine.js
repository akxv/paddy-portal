// The same rules as paddy/analysis.py, so the calculator and sliders answer at once. tests/test_same.py checks both agree.
export const COST = { store: 8, interest: 12, loss: 0.5, trade: 1.5 };
export const H = 8;
export const shift = (k, n) => { const t = +k.slice(0, 4) * 12 + +k.slice(5, 7) - 1 + n; return String(Math.floor(t / 12)).padStart(4, '0') + '-' + String(t % 12 + 1).padStart(2, '0'); };
export const mean = v => v.reduce((a, b) => a + b, 0) / v.length;
export const q = (v, p) => { const s = [...v].sort((a, b) => a - b), i = p * (s.length - 1), a = Math.floor(i); return a + 1 >= s.length ? s[a] : s[a] + (s[a + 1] - s[a]) * (i - a); };
export const median = v => q(v, .5);
export const open = a => { const o = {}; if (!a) return o; let k = a[0]; for (const v of a[1]) { if (v != null) o[k] = v; k = shift(k, 1); } return o; };

export function changes(s, month, h, before, back = 20) {
  const out = {};
  for (const k in s) if (+k.slice(5, 7) === month) { const e = shift(k, h); if (e in s && (!before || e <= before)) out[k.slice(0, 4)] = Math.log(s[e] / s[k]); }
  return Object.keys(out).sort().slice(-back).map(y => [+y, out[y]]);
}
export const centre = v => v.length ? median(v) * v.length / (v.length + 3) : 0;
export const net = (p, c, h, k = COST) => 100 * (p * Math.exp(c) * (1 - k.loss / 100) ** h - p * (1 + k.interest / 1200) ** h - k.store * h) / p;

export function hold(s, cost = COST, price) {
  const at = Object.keys(s).sort().pop(), P = price || s[at], m = +at.slice(5, 7), rows = [];
  for (let h = 1; h <= H; h++) {
    const c = changes(s, m, h, at).map(x => x[1]);
    if (c.length < 3) continue;
    const g = centre(c);
    rows.push({ h, to: shift(at, h), n: c.length, mid: Math.round(P * Math.exp(g)), lo: Math.round(P * Math.exp(Math.min(g, q(c, .15)))), hi: Math.round(P * Math.exp(Math.max(g, q(c, .85)))),
      net: +net(P, g, h, cost).toFixed(1), win: Math.round(100 * c.filter(x => net(P, x, h, cost) > 0).length / c.length), past: changes(s, m, h, at).map(x => [x[0], net(P, x[1], h, cost)]) });
  }
  return rows;
}
export function verdict(rows, tilt = 0, mixed = false) {
  const r = rows.filter(x => x.n >= 5);
  if (!r.length) return { v: 'none' };
  const key = x => (x.net + tilt * Math.min(1, x.h / 3)) * (x.net > 0 ? x.win / 100 : 1);
  const b = r.reduce((a, x) => key(x) > key(a) ? x : a), g = b.net + tilt * Math.min(1, b.h / 3);
  return { v: g >= 4 && b.win >= 65 && !mixed ? 'store' : g <= 1 || b.win < 50 ? 'sell' : 'split', h: b.h, to: b.to, net: +g.toFixed(1), win: b.win, n: b.n };
}

// advice that lost money when replayed across the country is taken back
export const allow = (v, t = {}) => { let x = v.v; if (x === 'store' && t.store === false) x = 'split'; if (x === 'split' && t.split === false) x = 'sell'; return x === v.v ? v : { ...v, v: x, cut: v.v }; };

function rng(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// Three years ahead. mons(random, i) gives the monsoon %, curb is the % change from an export curb in the first year.
export function simulate(F, C, mons, mon0, mspG = .03, curb = 0, n = 4000, seed = 7) {
  const r = rng(seed), pick = a => a[Math.floor(r() * a.length)], gauss = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.283185 * r());
  const out = [0, 1, 2].map(() => ({ h1: [], h2: [], yr: [] }));
  for (let t = 0; t < n; t++) {
    let H2 = F.h2, msp = F.msp0, pm = mon0;
    for (let i = 0; i < 3; i++) {
      const H1 = i ? H2 * Math.exp(pick(F.w1)) : F.dec * Math.exp(pick(F.w)), m = mons(r, i);
      const g = C.b[0] + C.b[1] * (m - pm) / 10 + gauss() * C.sd;
      const x = F.b[0] + F.b[1] * g + F.b[2] * Math.log(1 + mspG) + F.b[3] * Math.log(H2 / msp) + pick(F.loo) + (i ? 0 : Math.log(1 + curb));
      H2 *= Math.exp(x); msp *= 1 + mspG; pm = m;
      out[i].h1.push(H1); out[i].h2.push(H2); out[i].yr.push((H1 + H2) / 2);
    }
  }
  return out.map(o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, [.1, .5, .9].map(p => Math.round(q(v, p)))])));
}
