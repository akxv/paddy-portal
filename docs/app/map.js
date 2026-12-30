// India as terraced paddy fields. Height is always price; colour is the chosen layer. Click a state to open its districts.
import * as THREE from 'three';
import { OrbitControls } from '../lib/OrbitControls.js';

const K = .16, LON = 82.5, LAT = 22.6, CX = Math.cos(22 * Math.PI / 180);
const px = lon => (lon - LON) * CX * K, py = lat => (lat - LAT) * K;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches, coarse = matchMedia('(pointer: coarse)').matches;

export async function createMap(box, { onPick, onHover }) {
  const G = await (await fetch('lib/india.json')).json();
  const arcs = G.a.map(a => { let x = 0, y = 0; return a.map(p => { x += p[0]; y += p[1]; return [px(x * G.k[0] + G.o[0]), py(y * G.k[1] + G.o[1])]; }); });
  const ring = r => { const o = []; for (const i of r) { const a = i < 0 ? [...arcs[~i]].reverse() : arcs[i]; o.push(...(o.length ? a.slice(1) : a)); } return o; };
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, coarse ? 1.6 : 2)); renderer.shadowMap.enabled = !coarse; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.12; box.append(renderer.domElement);
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#0A1D38'); scene.fog = new THREE.Fog('#0A1D38', 11, 24);
  const cam = new THREE.PerspectiveCamera(36, 1, .05, 60);
  scene.add(new THREE.HemisphereLight('#CFE0FF', '#0E2545', 1.15));
  const sun = new THREE.DirectionalLight('#FFE2AE', 2.7); sun.position.set(-4.5, -3.5, 6.5); sun.castShadow = !coarse; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 5, bottom: -5, near: .5, far: 18 }); sun.shadow.bias = -.0012; sun.shadow.radius = 4; scene.add(sun);

  // flooded field around the country: slow ripples that catch the light
  const U = { t: { value: 0 } };
  const water = new THREE.Mesh(new THREE.PlaneGeometry(44, 44), new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec2 p; void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 p; uniform float t;
      float n(vec2 q){ return sin(q.x*1.7+t*.35+sin(q.y*1.3-t*.22)*1.4)*.5+sin(q.y*2.1-t*.28+sin(q.x*1.1+t*.17)*1.6)*.5; }
      void main(){ float d=length(p); float h=n(p*1.35); float l=smoothstep(.035,.0,abs(fract(h*2.2)-.5)); vec3 c=mix(vec3(.047,.128,.245),vec3(.030,.086,.170),smoothstep(1.,9.,d)); c+=vec3(.92,.70,.36)*l*.085*smoothstep(9.,2.,d); c+=vec3(.10,.17,.26)*smoothstep(.55,1.,h)*.35*smoothstep(9.,2.,d); gl_FragColor=vec4(c,1.); }` }));
  water.position.z = -.012; scene.add(water);
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.ShadowMaterial({ opacity: .34 })); shade.receiveShadow = true; shade.position.z = -.006; scene.add(shade);

  const line = new THREE.LineBasicMaterial({ color: '#FFF1D2', transparent: true, opacity: .42 }), thin = new THREE.LineBasicMaterial({ color: '#FFF1D2', transparent: true, opacity: .26 });
  function side() { // terrace bands cut into the edges
    const m = new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0 });
    m.onBeforeCompile = s => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vZ;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvZ=(modelMatrix*vec4(position,1.)).z;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vZ;').replace('#include <color_fragment>', '#include <color_fragment>\nfloat b=fract(vZ*11.); diffuseColor.rgb*=mix(.42,.86,smoothstep(.0,.16,b)*smoothstep(1.,.72,b));');
    };
    return m;
  }
  function block(name, state, geom, lineMat) {
    const shapes = [], pts = []; let bb = [9, 9, -9, -9], best = 0, cen = [0, 0];
    for (const poly of geom) {
      const rs = poly.map(ring); if (rs[0].length < 4) continue;
      const sh = new THREE.Shape(rs[0].map(p => new THREE.Vector2(p[0], p[1]))); for (const h of rs.slice(1)) sh.holes.push(new THREE.Path(h.map(p => new THREE.Vector2(p[0], p[1])))); shapes.push(sh);
      let ar = 0, cx = 0, cy = 0; rs[0].forEach((p, i) => { const n = rs[0][(i + 1) % rs[0].length], c = p[0] * n[1] - n[0] * p[1]; ar += c; cx += (p[0] + n[0]) * c; cy += (p[1] + n[1]) * c; bb = [Math.min(bb[0], p[0]), Math.min(bb[1], p[1]), Math.max(bb[2], p[0]), Math.max(bb[3], p[1])]; pts.push(p[0], p[1], 1.002, n[0], n[1], 1.002); });
      if (Math.abs(ar) > best) { best = Math.abs(ar); cen = [cx / (3 * ar), cy / (3 * ar)]; }
    }
    if (!shapes.length) return null;
    const g = new THREE.ExtrudeGeometry(shapes, { depth: 1, bevelEnabled: false });
    const m = new THREE.Mesh(g, [new THREE.MeshStandardMaterial({ roughness: .82, metalness: .02 }), side()]);
    m.castShadow = m.receiveShadow = !coarse; m.scale.z = .02;
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); m.add(new THREE.LineSegments(lg, lineMat));
    m.userData = { name, state, bb, cen, h: .02, th: .02, c: new THREE.Color('#2A456B'), tc: new THREE.Color('#2A456B'), lift: 0 };
    return m;
  }
  const states = {}, sg = new THREE.Group(), dg = new THREE.Group(); scene.add(sg, dg);
  for (const [n, g] of G.s) { const b = block(n, n, g, line); if (b) { states[n] = b; sg.add(b); } }
  let dist = {}, openState = null, zoom = 1;

  // rain, used on the rain layer
  const N = coarse ? 900 : 2200, rp = new Float32Array(N * 6), seeds = []; const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.BufferAttribute(rp, 3));
  const rain = new THREE.LineSegments(rg, new THREE.LineBasicMaterial({ color: '#A9D2FF', transparent: true, opacity: 0 })); rain.frustumCulled = false; rain.visible = false; scene.add(rain);
  let rainOn = false;
  function setRain(w) { // w: state -> rain % of normal
    rainOn = !!w && !still; if (!w) return; seeds.length = 0; const P = Object.entries(w).filter(([s]) => states[s]), tot = P.reduce((a, [, v]) => a + (v / 100) ** 2.2, 0);
    for (const [s, v] of P) { const u = states[s].userData, k = Math.round(N * (v / 100) ** 2.2 / tot); for (let i = 0; i < k && seeds.length < N; i++) seeds.push([u.bb[0] + Math.random() * (u.bb[2] - u.bb[0]), u.bb[1] + Math.random() * (u.bb[3] - u.bb[1]), Math.random() * 2.4, 1.6 + Math.random()]); }
  }

  cam.up.set(0, 0, 1); const ctl = new OrbitControls(cam, renderer.domElement);
  ctl.enableDamping = true; ctl.dampingFactor = .09; ctl.minPolarAngle = .12; ctl.maxPolarAngle = 1.16; ctl.minDistance = 1.2; ctl.maxDistance = 13; ctl.enablePan = false; ctl.zoomSpeed = .6; ctl.rotateSpeed = .55;
  if (coarse) { ctl.enabled = false; renderer.domElement.style.touchAction = 'pan-y'; }
  let fly = null, busy = 0; const home = { bb: [px(68), py(7), px(97.5), py(37)] };
  function goal(bb, tilt) {
    const w = bb[2] - bb[0], h = bb[3] - bb[1], f = Math.tan(cam.fov * Math.PI / 360), a = cam.aspect, d = Math.max(h * .5 / f * .95, w * .5 / (f * a) * 1.08) + .25;
    const c = new THREE.Vector3((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, 0); return { c, p: new THREE.Vector3(c.x + d * .1, c.y - d * Math.sin(tilt), d * Math.cos(tilt)) };
  }
  function flyTo(bb, tilt = .62, ms = 1300) { const g = goal(bb, tilt); if (still || !ms) { cam.position.copy(g.p); ctl.target.copy(g.c); ctl.update(); wake(); return; } fly = { t: performance.now(), ms, a: cam.position.clone(), b: g.p, c: ctl.target.clone(), d: g.c }; wake(); }

  function openDistricts(s) {
    for (const k in dist) { dg.remove(dist[k]); dist[k].geometry.dispose(); dist[k].material.forEach(m => m.dispose()); } dist = {};
    openState = s; if (s && states[s]) { const b = states[s].userData.bb; zoom = Math.max(.12, Math.min(.5, Math.max(b[2] - b[0], b[3] - b[1]) / 3.6)); }
    if (s) for (const [n, st, g] of G.d) if (st === s) { const b = block(n, s, g, thin); if (b) { dist[n] = b; dg.add(b); } }
    flyTo(s && states[s] ? states[s].userData.bb : home.bb, s ? .7 : .62);
  }

  // paint: {states:{name:{h,c}}, districts:{name:{h,c}}, sel:{state,district}}
  let sel = {};
  function paint(p) {
    sel = p.sel || {};
    for (const n in states) { const u = states[n].userData, v = p.states[n], inn = openState === n; u.tc.set(v ? v.c : '#22395A'); if (openState && !inn) u.tc.set('#14305A'); u.th = inn ? .012 : openState ? .022 : v?.h || .035; states[n].visible = !inn; }
    for (const n in dist) { const u = dist[n].userData, v = p.districts?.[n]; u.tc.set(v ? v.c : '#27466F'); u.th = (v?.h || .05) * zoom; if (sel.district === n) u.th += .12 * zoom; }
    wake();
  }

  const labels = document.createElement('div'); labels.className = 'labels'; labels.setAttribute('aria-hidden', 'true'); box.append(labels); let tags = [];
  function setLabels(a) { labels.replaceChildren(); tags = a.map(x => { const e = document.createElement('div'); e.className = 'lb' + (x.on ? ' on' : ''); e.innerHTML = `<b>${x.name}</b>${x.text ? `<span>${x.text}</span>` : ''}`; labels.append(e); return { e, k: x.key, d: x.d, on: x.on }; }); wake(); }
  const v3 = new THREE.Vector3();
  function place() {
    const W = box.clientWidth, H = box.clientHeight, used = [];
    for (const t of tags) {
      const m = t.d ? dist[t.k] : states[t.k]; if (!m || !m.visible) { t.e.style.opacity = 0; continue; }
      const u = m.userData; v3.set(u.cen[0], u.cen[1], u.h + .03).project(cam); const x = (v3.x + 1) / 2 * W, y = (1 - v3.y) / 2 * H, w = t.w ||= t.e.offsetWidth, h = t.h ||= t.e.offsetHeight;
      const r = [x - w / 2 - 3, y - h, x + w / 2 + 3, y + 2], hide = r[0] < 2 || r[2] > W - 2 || r[1] < 4 || r[3] > H || used.some(q => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]);
      t.e.style.opacity = hide ? 0 : 1; if (!hide) { used.push(r); t.e.style.transform = `translate(${(x - w / 2).toFixed(1)}px,${(y - h).toFixed(1)}px)`; }
    }
  }

  const ray = new THREE.Raycaster(), mv = new THREE.Vector2(); let hov = null;
  const hit = e => { const b = renderer.domElement.getBoundingClientRect(); mv.set((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2); ray.setFromCamera(mv, cam); const o = ray.intersectObjects([...sg.children.filter(m => m.visible), ...dg.children], false)[0]; return o?.object || null; };
  let dn = null;
  renderer.domElement.addEventListener('pointermove', e => { if (e.pointerType === 'touch') return; const m = hit(e); if (m !== hov) { hov = m; renderer.domElement.style.cursor = m ? 'pointer' : 'grab'; wake(); } onHover(m ? { state: m.userData.state, district: dist[m.userData.name] === m ? m.userData.name : null } : null, e); });
  renderer.domElement.addEventListener('pointerleave', () => { hov = null; onHover(null); wake(); });
  renderer.domElement.addEventListener('pointerdown', e => { dn = [e.clientX, e.clientY]; });
  renderer.domElement.addEventListener('pointerup', e => { if (!dn || Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) > 6) return; const m = hit(e); if (m) onPick({ state: m.userData.state, district: dist[m.userData.name] === m ? m.userData.name : null }); else if (openState) onPick({ state: null, district: null }); });

  let raf = 0, last = 0, vis = true, ok = true; const wake = () => { busy = performance.now(); if (!raf && vis && !document.hidden) raf = requestAnimationFrame(frame); };
  ctl.addEventListener('change', wake);
  function frame(t) {
    raf = 0; const dt = Math.min(.05, (t - last) / 1000 || .016); last = t; let moving = false;
    for (const m of [...sg.children, ...dg.children]) {
      const u = m.userData, k = still ? 1 : 1 - Math.exp(-dt * 5.5), want = u.th + (hov === m ? .06 * (openState ? zoom : 1) : 0); if (Math.abs(want - u.h) > .0006) { u.h += (want - u.h) * k; moving = true; } u.c.lerp(u.tc, k);
      m.scale.z = Math.max(.004, u.h); m.material[0].color.copy(u.c); if (hov === m || (sel.district && dist[sel.district] === m)) m.material[0].emissive.set('#5A4312'); else m.material[0].emissive.set('#000'); m.material[1].color.copy(u.c);
    }
    if (fly) { const p = Math.min(1, (t - fly.t) / fly.ms), e = 1 - (1 - p) ** 4; cam.position.lerpVectors(fly.a, fly.b, e); cam.position.z += Math.sin(p * Math.PI) * .35; ctl.target.lerpVectors(fly.c, fly.d, e); if (p >= 1) fly = null; moving = true; }
    ctl.update(); if (!still) U.t.value += dt;
    rain.material.opacity += ((rainOn ? .5 : 0) - rain.material.opacity) * .08; rain.visible = rain.material.opacity > .01;
    if (rain.visible) { for (let i = 0; i < N; i++) { const s = seeds[i], j = i * 6; if (!s) { rp[j + 2] = rp[j + 5] = -9; continue; } s[2] -= s[3] * dt; if (s[2] < 0) s[2] += 2.4; rp[j] = rp[j + 3] = s[0]; rp[j + 1] = rp[j + 4] = s[1]; rp[j + 2] = s[2]; rp[j + 5] = s[2] + .09; } rg.attributes.position.needsUpdate = true; }
    renderer.render(scene, cam); place();
    if (vis && !document.hidden && (!still || moving || t - busy < 600)) raf = requestAnimationFrame(frame);
  }
  const size = () => { const w = box.clientWidth, h = box.clientHeight; if (!w || !h) return; renderer.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); flyTo(openState ? states[openState].userData.bb : home.bb, openState ? .7 : .62, 0); };
  new ResizeObserver(size).observe(box); size();
  new IntersectionObserver(e => { vis = e[0].isIntersecting; if (vis) wake(); }).observe(box); document.addEventListener('visibilitychange', wake);
  renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); ok = false; });
  return { paint, openDistricts, setLabels, setRain, flyHome: () => flyTo(openState ? states[openState].userData.bb : home.bb, openState ? .7 : .62), names: { states: Object.keys(states), districts: s => G.d.filter(d => d[1] === s).map(d => d[0]) }, ok: () => ok, size: n => { const b = states[n]?.userData.bb; return b ? (b[2] - b[0]) * (b[3] - b[1]) : 0; } };
}
