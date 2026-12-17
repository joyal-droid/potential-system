/* Interactive system map. No dependencies; everything it needs is embedded in the page. */
(function () {
  'use strict';
  const root = document.documentElement;
  window.addEventListener('error', (e) => { root.dataset.atlasError = String(e.message || e.error || 'error'); });
  const D = JSON.parse(document.getElementById('atlas-data').textContent);
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const NS = 'http://www.w3.org/2000/svg';
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v;
      else if (k.startsWith('on')) el.addEventListener(k.slice(2), v); else el.setAttribute(k, v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    return el;
  }
  const s = (tag, attrs) => { const el = document.createElementNS(NS, tag); for (const k in attrs) el.setAttribute(k, attrs[k]); return el; };
  const comp = Object.fromEntries(D.components.map((c) => [c.id, c]));
  const zone = Object.fromEntries(D.zones.map((z) => [z.id, z]));
  const conn = Object.fromEntries(D.connections.map((c) => [c.id, c]));
  const svg = $('#scene'), fx = $('#fx'), panel = $('#panel'), flowbar = $('#flowbar');
  const esc = (v) => (window.CSS && CSS.escape ? CSS.escape(v) : String(v).replace(/"/g, '\\"'));
  const KIND = { service: 'A program we run', server: 'A program we run', app: 'A program we run', api: 'A program we run', worker: 'A background worker', job: 'A background worker',
    function: 'A small program that runs on demand', scheduler: 'A timer that runs background work', database: 'A database', cache: 'A fast temporary copy of data', queue: 'A waiting line for work',
    stream: 'A running record of events', storage: 'File storage', files: 'File storage', browser: 'Pages people open in a browser', web: 'Pages people open in a browser', mobile: 'A mobile app',
    user: 'People who use the system', people: 'People who use the system', device: 'A device', gateway: 'A front door that checks traffic', firewall: 'A front door that checks traffic',
    loadbalancer: 'A traffic director', search: 'Search', analytics: 'Reporting', auth: 'Sign-in', secrets: 'A safe for passwords and keys', ai: 'An AI model', notification: 'Notifications', docs: 'Documents',
    payment: 'A payment company', email: 'An email service', sms: 'A text-message service', monitoring: 'A monitoring service', cdn: 'A worldwide network that serves files', dns: 'The internet address book',
    external: 'A service someone else runs', saas: 'A service someone else runs', security: 'A security control', package: 'A packaged part', generic: 'A part of the system' };
  const PROFILE = { load: { S: ['Small load', 'One application and one database are plenty.'], M: ['Medium load', 'A few copies of the application, a standby database, a cache and a queue.'], L: ['Large load', 'Automatic scaling, database replicas and partitioned data.'], XL: ['Very large load', 'Data split across many databases and several regions.'] },
    criticality: { C0: ['Low stakes', 'A failure is an annoyance.'], C1: ['A real product', 'Downtime loses sales or blocks customers.'], C2: ['High stakes', 'Money, health or regulated data: extra rigor where the harm is.'] },
    team: { T0: ['One small team', 'One to five people: one thing to deploy.'], T1: ['A few teams', 'Six to twenty people.'], T2: ['Many teams', 'More than twenty people.'] },
    budget: { B0: ['Zero budget', 'Free plans, with their catches known.'], B1: ['Lean budget', 'Up to about 50 a month.'], B2: ['Funded', 'Hundreds a month.'], B3: ['Scale budget', 'Thousands a month or more.'] } };

  /* ---------- theme */
  const themeBtn = $('#theme');
  function setTheme(t) { root.dataset.theme = t; try { localStorage.setItem('atlas-theme', t); } catch (e) { /* private mode */ } }
  let saved = null; try { saved = localStorage.getItem('atlas-theme'); } catch (e) { /* ignore */ }
  setTheme(saved || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  themeBtn.addEventListener('click', () => setTheme(root.dataset.theme === 'dark' ? 'light' : 'dark'));

  /* ---------- views */
  const rendered = {};
  function show(view, quiet) {
    $$('.views button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.view === view)));
    $$('.view').forEach((v) => v.classList.toggle('on', v.id === 'v-' + view));
    if (!rendered[view] && RENDER[view]) { rendered[view] = true; RENDER[view]($('#v-' + view)); }
    if (!quiet) setHash(view === 'map' ? '' : 'view=' + view);
  }
  $$('.views button').forEach((b) => b.addEventListener('click', () => show(b.dataset.view)));

  /* ---------- pan and zoom */
  const home = svg.getAttribute('viewBox').split(/\s+/).map(Number);
  let vb = home.slice();
  const applyVb = () => svg.setAttribute('viewBox', vb.map((n) => n.toFixed(1)).join(' '));
  function zoomBy(f, cx, cy) {
    const w = Math.min(home[2] * 2.5, Math.max(home[2] / 6, vb[2] * f)), k = w / vb[2];
    cx = cx == null ? vb[0] + vb[2] / 2 : cx; cy = cy == null ? vb[1] + vb[3] / 2 : cy;
    vb = [cx - (cx - vb[0]) * k, cy - (cy - vb[1]) * k, w, vb[3] * k]; applyVb();
  }
  function toSvg(e) { const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; return p.matrixTransform(svg.getScreenCTM().inverse()); }
  svg.addEventListener('wheel', (e) => { e.preventDefault(); const p = toSvg(e); zoomBy(e.deltaY > 0 ? 1.12 : 0.89, p.x, p.y); }, { passive: false });
  let drag = null;
  svg.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, vb: vb.slice(), moved: false }; });
  svg.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const scale = vb[2] / svg.clientWidth, dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4 && !drag.moved) { drag.moved = true; svg.classList.add('drag'); svg.setPointerCapture(e.pointerId); }
    if (drag.moved) { const r = svg.getBoundingClientRect(), k = Math.max(vb[2] / r.width, vb[3] / r.height); vb[0] = drag.vb[0] - dx * k; vb[1] = drag.vb[1] - dy * k; applyVb(); void scale; }
  });
  const endDrag = () => { if (drag && drag.moved) setTimeout(() => { svg.classList.remove('drag'); }, 0); const was = drag && drag.moved; drag = null; return was; };
  svg.addEventListener('pointerup', endDrag); svg.addEventListener('pointercancel', endDrag);
  $('#zin').addEventListener('click', () => zoomBy(0.8)); $('#zout').addEventListener('click', () => zoomBy(1.25));
  $('#zfit').addEventListener('click', () => { vb = home.slice(); applyVb(); });

  /* ---------- selection */
  let current = null, suppressClick = false;
  svg.addEventListener('pointerup', () => { suppressClick = svg.classList.contains('drag'); });
  function clearMarks() {
    $$('.sel,.hl,.lit,.act', svg).forEach((n) => n.classList.remove('sel', 'hl', 'lit', 'act'));
    $$('.rlabel.show', svg).forEach((n) => n.classList.remove('show'));
    svg.classList.remove('focus');
  }
  const cEl = (id) => $('.comp[data-id="' + esc(id) + '"]', svg), lEl = (id) => $('.clabel[data-for="' + esc(id) + '"]', svg);
  const rEl = (id) => $('.road[data-id="' + esc(id) + '"]', svg), rlEl = (id) => $('.rlabel[data-road="' + esc(id) + '"]', svg);
  function light(ids) { ids.forEach((id) => { const a = cEl(id), b = lEl(id); if (a) a.classList.add('lit'); if (b) b.classList.add('lit'); }); svg.classList.add('focus'); }
  function select(type, id, quiet) {
    if (flow.id) stopFlow(true);
    clearMarks(); current = type ? { type, id } : null;
    if (type === 'comp' && comp[id]) {
      cEl(id).classList.add('sel');
      const near = new Set([id]);
      D.connections.filter((c) => c.from === id || c.to === id).forEach((c) => { rEl(c.id) && rEl(c.id).classList.add('hl'); rlEl(c.id) && rlEl(c.id).classList.add('show'); near.add(c.from); near.add(c.to); });
      light([...near]); panel.replaceChildren(compPanel(comp[id]));
    } else if (type === 'road' && conn[id]) {
      rEl(id).classList.add('sel'); rlEl(id) && rlEl(id).classList.add('show'); light([conn[id].from, conn[id].to]); panel.replaceChildren(roadPanel(conn[id]));
    } else if (type === 'zone' && zone[id]) {
      light(D.components.filter((c) => c.zone === id).map((c) => c.id)); panel.replaceChildren(zonePanel(zone[id]));
    } else { panel.replaceChildren(overview()); }
    annotate(panel); panel.scrollTop = 0;
    if (!quiet) setHash(type === 'comp' ? 'part=' + id : '');
  }
  svg.addEventListener('click', (e) => {
    if (suppressClick) { suppressClick = false; return; }
    const c = e.target.closest('.comp'), r = e.target.closest('.road'), z = e.target.closest('.ztab,.zone');
    if (c) select('comp', c.dataset.id); else if (r) select('road', r.dataset.id); else if (z) select('zone', z.dataset.zone); else if (!flow.id) select(null);
  });
  svg.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { const t = e.target.closest('.comp,.road,.ztab'); if (t) { e.preventDefault(); t.dispatchEvent(new MouseEvent('click', { bubbles: true })); } } });

  /* ---------- panels */
  const back = () => h('button', { class: 'back', text: 'Back to the overview', onclick: () => select(null) });
  function row(dl, label, value) { if (value) dl.append(h('dt', { text: label }), h('dd', { text: value })); }
  function compPanel(c) {
    const z = zone[c.zone] || {}, box = h('div', {}, back(), h('h2', { text: c.label }), h('p', { class: 'where', text: (KIND[c.kind] || KIND.generic) + (z.label ? ', in ' + z.label : '') }));
    if (c.plain) box.append(h('p', { class: 'lead', text: c.plain }));
    if (c.why) box.append(h('h3', { text: 'Why it is here' }), h('p', { text: c.why }));
    const dl = h('dl', { class: 'kv' });
    row(dl, 'Built with', c.tech); row(dl, 'Keeps', c.owns); row(dl, 'Costs', c.cost); row(dl, 'Healthy when', c.watch); row(dl, 'How to check', c.check);
    if (dl.children.length) box.append(dl);
    if (health[c.id]) box.append(h('p', { class: 'status ' + (health[c.id].ok ? 'ok' : 'bad'), text: health[c.id].ok ? 'Answering now (' + health[c.id].ms + ' ms)' : 'Not answering: ' + (health[c.id].error || health[c.id].code) }));
    const list = h('ul', { class: 'links' });
    D.connections.forEach((k) => {
      if (k.from === c.id) list.append(h('li', {}, h('span', { text: (k.label || 'talks') + ' to ' }), h('button', { text: comp[k.to].label, onclick: () => select('comp', k.to) })));
      if (k.to === c.id) list.append(h('li', {}, h('span', { text: (k.label || 'talks') + ' from ' }), h('button', { text: comp[k.from].label, onclick: () => select('comp', k.from) })));
    });
    if (list.children.length) box.append(h('h3', { text: 'Talks to' }), list);
    const later = D.deferred.filter((d) => d.attach_to === c.id);
    if (later.length) { box.append(h('h3', { text: 'Deliberately not built here yet' })); later.forEach((d) => box.append(h('p', {}, h('strong', { text: d.label + '. ' }), 'Add it when: ' + d.trigger))); }
    if (c.adr) { const key = D.docKeys[c.adr]; if (key) box.append(h('button', { class: 'act', text: 'Read the decision record', onclick: () => openDoc(key) })); }
    return box;
  }
  function roadPanel(k) {
    const a = comp[k.from], b = comp[k.to];
    return h('div', {}, back(), h('h2', { text: k.label || 'Connection' }), h('p', { class: 'where', text: a.label + ' to ' + b.label }),
      h('p', { class: 'lead', text: k.note || (k.kind === 'async' ? a.label + ' sends this and carries on without waiting for an answer.' : a.label + ' asks and waits for the answer.') }),
      h('button', { class: 'act', text: a.label, onclick: () => select('comp', a.id) }), h('button', { class: 'act', text: b.label, onclick: () => select('comp', b.id) }));
  }
  function zonePanel(z) {
    const box = h('div', {}, back(), h('h2', { text: z.label }), z.note ? h('p', { class: 'lead', text: z.note }) : null, h('h3', { text: 'What is here' }));
    D.components.filter((c) => c.zone === z.id).forEach((c) => box.append(h('button', { class: 'act', onclick: () => select('comp', c.id) }, c.label, h('small', { text: c.plain || c.sub || '' }))));
    return box;
  }
  function overview() {
    const box = h('div', {}, h('h2', { text: 'What you are looking at' }), h('p', { class: 'lead', text: D.summary || D.tagline || '' }));
    const chips = h('div', { class: 'chips' });
    for (const axis of ['load', 'criticality', 'team', 'budget']) { const v = (D.profile || {})[axis], p = v && PROFILE[axis][v]; if (p) chips.append(h('span', { class: 'chip', title: p[1], text: p[0] })); }
    if (chips.children.length) box.append(chips);
    if (D.facts.length) box.append(h('div', { class: 'facts' }, D.facts.map((f) => h('div', {}, h('b', { text: f.value }), h('span', { text: f.label })))));
    if (D.flows.length) { box.append(h('h3', { text: 'Walk through it' })); D.flows.forEach((f) => box.append(h('button', { class: 'act', onclick: () => startFlow(f.id) }, f.title, h('small', { text: f.summary || f.steps.length + ' steps' })))); }
    if (D.sizing) box.append(h('h3', { text: 'See how it grows' }), h('button', { class: 'act', onclick: () => { clearMarks(); panel.replaceChildren(simPanel()); } }, 'Change the number of users', h('small', { text: 'Find out which parts come under pressure, and when to add what was left out' })));
    box.append(h('h3', { text: 'How to read the map' }), h('ul', { class: 'legend-list' },
      h('li', {}, h('i', {}), 'asks and waits for an answer'), h('li', {}, h('i', { class: 'dash' }), 'sends and carries on'),
      h('li', {}, h('i', { class: 'cloudy' }), 'run by another company'), h('li', {}, 'Each platform is one area. Select any part to see what it does.')));
    return box;
  }

  /* ---------- flows */
  const flow = { id: null, step: 0, timer: null, raf: 0 };
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function stepRoad(st) {
    if (st.at) return null;
    const fwd = D.connections.find((c) => c.from === st.from && c.to === st.to); if (fwd) return { c: fwd, rev: false };
    const rev = D.connections.find((c) => c.from === st.to && c.to === st.from); return rev ? { c: rev, rev: true } : null;
  }
  function flowPicker() {
    flowbar.replaceChildren(h('div', { class: 'pick' }, h('span', { text: D.flows.length ? 'Walk through a journey:' : 'No journeys are described yet.' }),
      D.flows.map((f) => h('button', { class: 'pillbtn', text: f.title, onclick: () => startFlow(f.id) }))));
  }
  function startFlow(id, step) { const f = D.flows.find((x) => x.id === id); if (!f) return; show('map', true); current = null; flow.id = id; panel.replaceChildren(flowPanel(f)); annotate(panel); showStep(step || 0); }
  function stopFlow(silent) { clearTimeout(flow.timer); cancelAnimationFrame(flow.raf); flow.timer = null; flow.id = null; fx.replaceChildren(); drawRings(); flowPicker(); if (!silent) select(null); }
  function flowPanel(f) {
    const list = h('ol', { class: 'steplist' }, f.steps.map((st, i) => h('li', {}, h('button', { text: st.text, onclick: () => { pause(); showStep(i); } }))));
    return h('div', {}, h('button', { class: 'back', text: 'Back to the overview', onclick: () => stopFlow() }), h('h2', { text: f.title }), f.summary ? h('p', { class: 'lead', text: f.summary }) : null, h('h3', { text: 'Steps' }), list);
  }
  function showStep(i) {
    const f = D.flows.find((x) => x.id === flow.id); if (!f) return;
    i = Math.max(0, Math.min(f.steps.length - 1, i)); flow.step = i; cancelAnimationFrame(flow.raf);
    const st = f.steps[i], hit = stepRoad(st); clearMarks(); fx.replaceChildren();
    light(st.at ? [st.at] : [st.from, st.to]);
    if (hit) { rEl(hit.c.id).classList.add('act'); rlEl(hit.c.id) && rlEl(hit.c.id).classList.add('show'); moveToken(rEl(hit.c.id).querySelector('.band'), hit.rev); }
    const playing = !!flow.timer;
    flowbar.replaceChildren(
      h('div', { class: 'steps' }, h('span', { class: 'ftitle', text: f.title }), f.steps.map((_, n) => h('button', { class: 'n' + (n === i ? ' cur' : n < i ? ' done' : ''), text: n + 1, 'aria-label': 'Step ' + (n + 1), onclick: () => { pause(); showStep(n); } }))),
      h('div', { class: 'caption' }, h('div', { style: 'flex:1' }, h('p', { text: st.text }), st.fails ? h('p', { class: 'fails', text: 'If it goes wrong: ' + st.fails }) : null),
        h('div', { class: 'ctl' }, h('button', { class: 'pillbtn', text: 'Back', onclick: () => { pause(); showStep(i - 1); } }),
          h('button', { class: 'pillbtn primary', text: playing ? 'Pause' : 'Play', onclick: () => (playing ? (pause(), showStep(i)) : play()) }),
          h('button', { class: 'pillbtn', text: 'Next', onclick: () => { pause(); showStep(i + 1); } }), h('button', { class: 'pillbtn', text: 'Close', onclick: () => stopFlow() }))));
    $$('.steplist li', panel).forEach((li, n) => li.classList.toggle('cur', n === i));
    annotate(flowbar); setHash('flow=' + f.id + ':' + (i + 1));
  }
  function pause() { clearTimeout(flow.timer); flow.timer = null; }
  function play() {
    const f = D.flows.find((x) => x.id === flow.id); if (!f) return;
    const next = () => { if (flow.step >= f.steps.length - 1) { pause(); showStep(flow.step); return; } flow.timer = setTimeout(next, 3200); showStep(flow.step + 1); };
    flow.timer = setTimeout(next, flow.step >= f.steps.length - 1 ? 0 : 2400);
    if (flow.step >= f.steps.length - 1) { flow.step = -1; }
    showStep(Math.max(flow.step, 0));
  }
  function moveToken(path, rev) {
    const len = path.getTotalLength(), dot = s('circle', { class: 'token', r: 7 }); fx.append(dot);
    const place = (t) => { const p = path.getPointAtLength(rev ? len * (1 - t) : len * t); dot.setAttribute('cx', p.x); dot.setAttribute('cy', p.y); };
    if (reduce) { place(1); return; }
    const t0 = performance.now(), dur = Math.min(1500, Math.max(600, len * 3));
    const tick = (now) => { const t = Math.min(1, (now - t0) / dur); place(t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2); if (t < 1) flow.raf = requestAnimationFrame(tick); };
    place(0); flow.raf = requestAnimationFrame(tick);
  }
  document.addEventListener('keydown', (e) => {
    if (e.target.matches('input')) return;
    if (flow.id && e.key === 'ArrowRight') { pause(); showStep(flow.step + 1); } else if (flow.id && e.key === 'ArrowLeft') { pause(); showStep(flow.step - 1); }
    else if (e.key === 'Escape') { flow.id ? stopFlow() : select(null); } else if (e.key === '/') { e.preventDefault(); $('#find').focus(); }
  });

  /* ---------- growth simulator */
  const sim = { dau: D.sizing ? D.sizing.dau : 0, marks: {} };
  function measure(dau) {
    const z = D.sizing, r = z.reads_per_user_per_day || 20, w = z.writes_per_user_per_day || 2, pf = z.peak_factor || 3;
    return { dau, peak_rps: dau * (r + w) / 86400 * pf, peak_write_tps: dau * w / 86400 * pf, data_gb: dau * w * (z.record_kb || 1) * 365 * (1 + (z.index_overhead == null ? 0.5 : z.index_overhead)) / 1e6, realtime_conns: dau * (z.concurrent_fraction || 0) };
  }
  function tierOf(m) { for (const [name, lim] of D.tiers) if (Object.keys(lim).every((k) => m[k] < lim[k])) return name; return 'XL'; }
  const fmt = (n) => (n >= 100 ? Math.round(n).toLocaleString('en') : n >= 10 ? n.toFixed(1) : n >= 1 ? n.toFixed(1) : n.toFixed(2));
  function dueState(d, m) { if (!d.when) return null; const ratio = m[d.when.metric] / d.when.gte; return ratio >= 1 ? 'due' : ratio >= 0.6 ? 'near' : 'fine'; }
  function drawRings() {
    $$('.ring', fx).forEach((n) => n.remove());
    for (const [id, state] of Object.entries(sim.marks)) { const p = D.pos[id]; if (p && state !== 'fine') fx.append(s('ellipse', { class: 'ring ' + state, cx: p[0], cy: p[1] + 2, rx: 78, ry: 39 })); }
  }
  function simPanel() {
    const out = h('div', { class: 'sim' }), slider = h('input', { type: 'range', min: 2, max: 8, step: 0.02, value: Math.log10(sim.dau || 1000), 'aria-label': 'Daily users' });
    const big = h('div', { class: 'big' }), dl = h('dl', {}), list = h('div', {});
    function update() {
      let dau = Math.pow(10, Number(slider.value)); const mag = Math.pow(10, Math.floor(Math.log10(dau)) - 1); dau = Math.round(dau / mag) * mag; sim.dau = dau;
      const m = measure(dau), tier = tierOf(m); big.textContent = dau.toLocaleString('en') + ' people a day';
      dl.replaceChildren(h('dt', { text: 'Requests a second at the busiest moment' }), h('dd', { text: fmt(m.peak_rps) }), h('dt', { text: 'Changes saved a second' }), h('dd', { text: fmt(m.peak_write_tps) }),
        h('dt', { text: 'New data in a year' }), h('dd', { text: fmt(m.data_gb) + ' GB' }), h('dt', { text: 'Size class' }), h('dd', { text: PROFILE.load[tier][0] }));
      sim.marks = {}; list.replaceChildren(h('p', { class: 'note', text: PROFILE.load[tier][1] }), h('h3', { text: 'What was left out, and whether it is time' }));
      D.deferred.forEach((d) => {
        const st = dueState(d, m); if (st && d.attach_to && (st !== 'fine')) sim.marks[d.attach_to] = sim.marks[d.attach_to] === 'due' ? 'due' : st;
        list.append(h('p', {}, h('strong', { text: d.label + ': ' }), st === 'due' ? h('span', { class: 'due', text: 'time to add it. ' }) : st === 'near' ? h('span', { class: 'near', text: 'getting close. ' }) : st === 'fine' ? 'not needed yet. ' : 'depends on a decision, not on size. ', h('span', { class: 'note', text: d.trigger })));
      });
      drawRings();
    }
    slider.addEventListener('input', update); out.append(big, slider, dl); update();
    return h('div', {}, back(), h('h2', { text: 'See how it grows' }), h('p', { class: 'where', text: 'Drag to change how many people use the system each day.' }), out, list,
      h('p', { class: 'note', text: 'This is arithmetic on the design\'s planning numbers, not a load test. Rings on the map mark where something would be added.' }));
  }

  /* ---------- reading views */
  const RENDER = {
    data(el) {
      const page = h('div', { class: 'page' }, h('h2', { text: 'What is stored' }), h('p', { class: 'sub', text: 'Each card is one kind of record. Select a link to jump to the record it points at.' }));
      const groups = {}; D.entities.forEach((e) => (groups[e.group || 'Records'] = groups[e.group || 'Records'] || []).push(e));
      if (!D.entities.length) page.append(h('p', { class: 'note', text: 'The data model has not been described yet. Add "entities" to the model.' }));
      for (const [g, list] of Object.entries(groups)) {
        page.append(h('div', { class: 'group-title', text: g }), h('div', { class: 'cards' }, list.map((e) => h('div', { class: 'ent', id: 'ent-' + e.id }, h('h4', { text: e.label }), e.plain ? h('p', { text: e.plain }) : null,
          h('table', {}, e.fields.map((f) => h('tr', {}, h('td', { text: f.name }), h('td', { text: f.type || '' }), h('td', { text: f.key === 'pk' ? 'key' : f.key === 'fk' ? 'link' : f.key || '' })))),
          e.links.length ? h('div', { class: 'rel' }, e.links.map((l) => h('div', {}, (l.text || 'points at') + ' ', h('button', { text: l.to, onclick: () => flash('ent-' + l.to) })))) : null))));
      }
      el.append(page); annotate(page);
    },
    states(el) {
      const page = h('div', { class: 'page' }, h('h2', { text: 'How things change over time' }), h('p', { class: 'sub', text: 'Each box is a state a record can be in. Under it is everything that can happen next.' }));
      if (!D.lifecycles.length) page.append(h('p', { class: 'note', text: 'No lifecycles are described yet. Add "lifecycles" to the model.' }));
      D.lifecycles.forEach((life) => {
        page.append(h('div', { class: 'group-title', text: life.title }), life.plain ? h('p', { text: life.plain }) : null,
          h('div', { class: 'states' }, life.states.map((st) => h('div', { class: 'state k-' + st.kind, id: 'st-' + life.id + '-' + st.id }, h('h4', { text: st.label }), st.plain ? h('p', { text: st.plain }) : null,
            h('ul', {}, life.transitions.filter((t) => t.from === st.id).map((t) => h('li', {}, (t.text || 'then') + ', then ', h('button', { text: t.to, onclick: () => flash('st-' + life.id + '-' + t.to) }))),
              life.transitions.some((t) => t.from === st.id) ? null : h('li', { class: 'note', text: 'Nothing follows. This is an end state.' }))))));
      });
      el.append(page); annotate(page);
    },
    decisions(el) {
      const page = h('div', { class: 'page' }, h('h2', { text: 'What was built, what was left out, and why' }), h('p', { class: 'sub', text: 'A design is as much about what it leaves out. Each item that was left out says what would make it worth adding.' }));
      page.append(h('div', { class: 'group-title', text: 'Built now' }), h('table', { class: 'rows' }, h('tr', {}, h('th', { text: 'Part' }), h('th', { text: 'Why it earns its place' })),
        D.components.filter((c) => c.why).map((c) => h('tr', {}, h('td', {}, h('button', { text: c.label, onclick: () => { show('map'); select('comp', c.id); } })), h('td', { text: c.why })))));
      if (D.deferred.length) page.append(h('div', { class: 'group-title', text: 'Deliberately not built' }), h('table', { class: 'rows' }, h('tr', {}, h('th', { text: 'Not building' }), h('th', { text: 'Used instead' }), h('th', { text: 'Add it when' })),
        D.deferred.map((d) => h('tr', {}, h('td', { text: d.label }), h('td', { text: d.instead || '' }), h('td', { text: d.trigger })))));
      if (D.floor.length) page.append(h('div', { class: 'group-title', text: 'Never skipped' }), h('table', { class: 'rows' }, D.floor.map((f) => h('tr', {}, h('td', {}, h('span', { class: f.done === false ? 'gap' : 'tick', text: f.done === false ? 'Partly ' : 'Done ' }), f.label), h('td', { text: f.how || '' })))));
      if (D.decisions.length) page.append(h('div', { class: 'group-title', text: 'Decision records' }), h('table', { class: 'rows' }, D.decisions.map((d) => { const key = D.docKeys[d.file]; return h('tr', {}, h('td', {}, key ? h('button', { text: d.title, onclick: () => openDoc(key) }) : d.title), h('td', { text: d.why || d.status || '' })); })));
      el.append(page); annotate(page);
    },
    operate(el) {
      const page = h('div', { class: 'page' }, h('h2', { text: 'Running it' }), h('p', { class: 'sub', text: 'How to tell that each part is alive and healthy, and the signs that it is time to grow.' }));
      page.append(h('table', { class: 'rows', id: 'ops' }, h('tr', {}, h('th', { text: 'Part' }), h('th', { text: 'How to check it is alive' }), h('th', { text: 'Healthy when' }), h('th', { text: 'Now' })),
        D.components.filter((c) => c.check || c.watch || c.health_url).map((c) => h('tr', {}, h('td', {}, h('button', { text: c.label, onclick: () => { show('map'); select('comp', c.id); } })), h('td', { text: c.check || '' }), h('td', { text: c.watch || '' }),
          h('td', {}, h('span', { class: 'status', 'data-health': c.id, text: c.health_url ? 'not checked' : '' }))))));
      if (!D.live) page.append(h('p', { class: 'note', text: 'Live status appears here when the page is opened through the preview server with live checks turned on.' }));
      if (D.deferred.length) page.append(h('div', { class: 'group-title', text: 'Growth watchlist' }), h('table', { class: 'rows' }, h('tr', {}, h('th', { text: 'Watch for' }), h('th', { text: 'Then add' })), D.deferred.map((d) => h('tr', {}, h('td', { text: d.trigger }), h('td', { text: d.label })))));
      el.append(page); annotate(page); paintHealth();
    },
    docs(el) {
      const toc = $('.toc', el);
      D.docs.forEach((d) => { toc.append(h('button', { class: 'doc-title', 'data-key': d.key, text: d.title, onclick: () => openDoc(d.key) })); d.headings.filter((x) => x.level === 2).forEach((x) => toc.append(h('button', { class: 'h3', 'data-key': d.key, text: x.text, onclick: () => openDoc(d.key, x.anchor) }))); });
      $('.doc-body', el).addEventListener('click', (e) => { const a = e.target.closest('a[data-doc]'); if (a) { e.preventDefault(); openDoc(a.dataset.doc); } });
      if (D.docs.length) openDoc(D.docs[0].key, null, true);
    },
    glossary(el) {
      const dl = h('dl', { class: 'gloss' }), input = h('input', { type: 'search', placeholder: 'Filter the terms', 'aria-label': 'Filter the terms' });
      const fill = () => { const q = input.value.toLowerCase(); dl.replaceChildren(...D.glossary.filter((g) => !q || (g.term + ' ' + g.aliases.join(' ') + ' ' + g.plain).toLowerCase().includes(q)).flatMap((g) => [h('dt', { id: 'term-' + g.i, text: g.term }), h('dd', { text: g.plain })])); };
      input.addEventListener('input', fill); fill();
      el.append(h('div', { class: 'page' }, h('h2', { text: 'Words used here, in plain language' }), h('p', { class: 'sub', text: 'Only the terms this system\'s documents actually use. They are also explained where they appear: rest the pointer on a dotted word.' }), input, dl));
    }
  };
  function flash(id) { const el = document.getElementById(id); if (!el) return; el.scrollIntoView({ block: 'center', behavior: reduce ? 'auto' : 'smooth' }); el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1400); }
  function openDoc(key, anchor, quiet) {
    show('docs', true); let shown = null;
    $$('.doc').forEach((a) => { a.hidden = a.dataset.doc !== key; if (!a.hidden) shown = a; });
    $$('.toc button').forEach((b) => b.classList.toggle('cur', b.dataset.key === key && b.classList.contains('doc-title')));
    if (shown && !shown.dataset.done) { annotate(shown); shown.dataset.done = '1'; }
    const target = anchor && document.getElementById(anchor); if (target) target.scrollIntoView(); else $('.doc-body').scrollTop = 0;
    if (!quiet) setHash('doc=' + key);
  }

  /* ---------- glossary hints */
  const aliasMap = new Map(); let termRe = null;
  D.glossary.forEach((g) => g.aliases.forEach((a) => aliasMap.set(a.toLowerCase(), { g, exact: /[A-Z]/.test(a) ? a : null })));
  if (aliasMap.size) { try { termRe = new RegExp('(?<![\\w-])(' + [...aliasMap.keys()].sort((a, b) => b.length - a.length).map((a) => a.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![\\w-])', 'gi'); } catch (e) { termRe = null; } }
  function annotate(rootEl) {
    if (!termRe) return; const seen = new Set();
    const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.parentElement.closest('code,pre,a,button,h1,h2,h3,h4,.term,input,dt') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) });
    const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const text = node.nodeValue; let last = 0, frag = null, m; termRe.lastIndex = 0;
      while ((m = termRe.exec(text))) {
        const hit = aliasMap.get(m[1].toLowerCase()); if (!hit || (hit.exact && hit.exact !== m[1]) || seen.has(hit.g.i)) continue;
        seen.add(hit.g.i); frag = frag || document.createDocumentFragment(); frag.append(text.slice(last, m.index), h('span', { class: 'term', tabindex: 0, 'data-term': hit.g.i, text: m[1] })); last = m.index + m[1].length;
      }
      if (frag) { frag.append(text.slice(last)); node.replaceWith(frag); }
    });
  }
  let tip = null;
  function showTip(el) { hideTip(); const g = D.glossary[Number(el.dataset.term)]; if (!g) return; tip = h('div', { class: 'tip', role: 'tooltip' }, h('b', { text: g.term }), g.plain); document.body.append(tip); const r = el.getBoundingClientRect(); tip.style.left = Math.max(8, Math.min(innerWidth - tip.offsetWidth - 8, r.left)) + 'px'; tip.style.top = (r.bottom + 8 + tip.offsetHeight > innerHeight ? r.top - tip.offsetHeight - 8 : r.bottom + 8) + 'px'; }
  function hideTip() { if (tip) { tip.remove(); tip = null; } }
  document.addEventListener('mouseover', (e) => { const t = e.target.closest && e.target.closest('.term'); if (t) showTip(t); }); document.addEventListener('mouseout', (e) => { if (e.target.closest && e.target.closest('.term')) hideTip(); });
  document.addEventListener('focusin', (e) => { if (e.target.classList && e.target.classList.contains('term')) showTip(e.target); }); document.addEventListener('focusout', hideTip);

  /* ---------- find */
  const find = $('#find'), results = $('#results');
  const index = [].concat(D.components.map((c) => ({ kind: 'Part', title: c.label, text: (c.sub || '') + ' ' + (c.plain || ''), go: () => { show('map'); select('comp', c.id); } })),
    D.flows.map((f) => ({ kind: 'Journey', title: f.title, text: f.summary || '', go: () => startFlow(f.id) })),
    D.entities.map((e) => ({ kind: 'Record', title: e.label, text: e.plain || '', go: () => { show('data'); flash('ent-' + e.id); } })),
    D.docs.flatMap((d) => d.headings.filter((x) => x.level <= 3).map((x) => ({ kind: d.title, title: x.text, text: '', go: () => openDoc(d.key, x.anchor) }))),
    D.glossary.map((g) => ({ kind: 'Term', title: g.term, text: g.aliases.join(' ') + ' ' + g.plain, go: () => { show('glossary'); flash('term-' + g.i); } })));
  function search() {
    const q = find.value.trim().toLowerCase(); if (!q) { results.hidden = true; return; }
    const hits = index.filter((x) => x.title.toLowerCase().includes(q)).concat(index.filter((x) => !x.title.toLowerCase().includes(q) && x.text.toLowerCase().includes(q))).slice(0, 8);
    results.replaceChildren(...(hits.length ? hits.map((x, n) => h('button', { class: n ? '' : 'cur', onclick: () => { results.hidden = true; find.value = ''; x.go(); } }, x.title, h('small', { text: x.kind }))) : [h('button', { text: 'Nothing matches. Try a part name or a term.' })]));
    results.hidden = false;
  }
  find.addEventListener('input', search);
  find.addEventListener('keydown', (e) => { if (e.key === 'Enter') { const b = $('button.cur', results); if (b) b.click(); } else if (e.key === 'Escape') { results.hidden = true; find.blur(); } });
  document.addEventListener('click', (e) => { if (!e.target.closest('.tools')) results.hidden = true; });

  /* ---------- save a picture */
  $('#save').addEventListener('click', (e) => {
    const copy = svg.cloneNode(true); copy.querySelector('#fx').remove(); $$('.sel,.hl,.lit,.act,.show', copy).forEach((n) => n.classList.remove('sel', 'hl', 'lit', 'act', 'show')); copy.classList.remove('focus', 'drag');
    copy.setAttribute('viewBox', home.join(' ')); copy.setAttribute('width', home[2]); copy.setAttribute('height', home[3]); copy.setAttribute('xmlns', NS); copy.removeAttribute('id');
    const cs = getComputedStyle(root), css = $('#scene-css').textContent.replace(/var\(--([a-z-]+)\)/g, (_, k) => cs.getPropertyValue('--' + k).trim());
    const style = s('style', {}); style.textContent = css; copy.prepend(s('rect', { x: home[0], y: home[1], width: home[2], height: home[3], fill: cs.getPropertyValue('--paper').trim() })); copy.prepend(style);
    const text = new XMLSerializer().serializeToString(copy), name = (D.name || 'system').toLowerCase().replace(/[^a-z0-9]+/g, '-') + '-map';
    const save = (blob, ext) => { const a = h('a', { href: URL.createObjectURL(blob), download: name + ext }); document.body.append(a); a.click(); a.remove(); };
    if (!e.shiftKey) { save(new Blob([text], { type: 'image/svg+xml' }), '.svg'); return; }
    const img = new Image(); img.onload = () => { const c = h('canvas', { width: home[2] * 2, height: home[3] * 2 }); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); c.toBlob((b) => save(b, '.png')); }; img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(text);
  });

  /* ---------- live preview and live health */
  const health = {};
  function paintHealth() {
    $$('.health', fx).forEach((n) => n.remove());
    for (const [id, st] of Object.entries(health)) { const p = D.pos[id]; if (p) fx.append(s('circle', { class: 'health ' + (st.ok ? 'ok' : 'bad'), cx: p[0] - 66, cy: p[1], r: 6.5 })); }
    $$('[data-health]').forEach((el) => { const st = health[el.dataset.health]; if (st) { el.className = 'status ' + (st.ok ? 'ok' : 'bad'); el.textContent = st.ok ? 'answering (' + st.ms + ' ms)' : 'not answering'; } });
  }
  if (D.live) {
    let version = null;
    setInterval(() => fetch('/__atlas/version').then((r) => r.text()).then((v) => { if (version && v !== version) location.reload(); version = v; }).catch(() => {}), 1500);
    const poll = () => fetch('/__atlas/status').then((r) => r.json()).then((st) => { Object.assign(health, st); paintHealth(); }).catch(() => {});
    poll(); setInterval(poll, 10000);
  }

  /* ---------- addresses */
  function setHash(v) { try { history.replaceState(null, '', v ? '#' + v : location.pathname + location.search); } catch (e) { /* file pages in some browsers */ } }
  function route() {
    const m = /^#(\w+)=(.+)$/.exec(decodeURIComponent(location.hash)); flowPicker();
    if (!m) { select(null, true); return; }
    if (m[1] === 'part' && comp[m[2]]) select('comp', m[2], true); else if (m[1] === 'flow') { const [id, n] = m[2].split(':'); select(null, true); startFlow(id, (Number(n) || 1) - 1); }
    else if (m[1] === 'doc') { select(null, true); openDoc(m[2], null, true); } else if (m[1] === 'view' && RENDER[m[2]]) { select(null, true); show(m[2], true); }
    else if (m[1] === 'grow' && D.sizing) { select(null, true); sim.dau = Number(m[2]) || sim.dau; panel.replaceChildren(simPanel()); } else select(null, true);
  }
  function selfTest() {
    /* Exercise every view, part, journey and the simulator once, so a build can prove the page works. */
    Object.keys(RENDER).forEach((v) => show(v, true));
    D.docs.forEach((d) => openDoc(d.key, null, true));
    D.components.forEach((c) => select('comp', c.id, true)); D.connections.forEach((c) => select('road', c.id, true)); D.zones.forEach((z) => select('zone', z.id, true));
    D.flows.forEach((f) => { startFlow(f.id); f.steps.forEach((_, i) => showStep(i)); stopFlow(true); });
    if (D.sizing) { panel.replaceChildren(simPanel()); sim.marks = {}; drawRings(); }
    find.value = 'a'; search(); find.value = ''; results.hidden = true;
    show('map', true); select(null, true); setHash(''); root.dataset.atlasSelftest = 'ok';
  }
  if (location.hash === '#selftest') { flowPicker(); selfTest(); } else route();
  root.dataset.atlasReady = '1';
})();
