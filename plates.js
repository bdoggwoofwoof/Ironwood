/* ============ Plate calculator (Dec 26, Newt) ============
   A small round button at the bottom right during a workout. Type the total weight: it takes off the bar and shows the
   plates for each side. It starts on the lift you're doing, and can put the weight in your next set. The "Per side"
   line under a barbell lift opens it too, as does ⋯ → Plate calculator.
   meta.exBar[ex] = { v, u }: the bar for one exercise (EZ bar, trap bar, no bar on a leg press).
   settings.plateSet[u] = [...]: the plates your gym has. Without it, the usual set plus the small ones your smallest jump needs. */
const PLATE_SIZES = { lb: [55, 45, 35, 25, 15, 10, 5, 2.5, 1.25, 0.5], kg: [25, 20, 15, 10, 5, 2.5, 1.25, 0.5, 0.25] };
const BAR_SIZES = { lb: [45, 35, 25, 15, 0], kg: [20, 15, 10, 7.5, 0] };
const PLATE_MAX = { lb: 2000, kg: 900 };
const r2 = n => Math.round(n * 100) / 100;
const fmtP = n => String(r2(n));
function plateList(u) {
  const own = (S.meta.settings.plateSet || {})[u]; if (Array.isArray(own) && own.length) return own.slice().sort((a, b) => b - a);
  const fn = fineFor(u);
  return u === 'kg' ? [25, 20, 15, 10, 5, 2.5, 1.25].concat(fn <= 1 ? [0.5] : [], fn <= 0.5 ? [0.25] : []) : [45, 35, 25, 10, 5, 2.5].concat(fn <= 2.5 ? [1.25] : [], fn <= 1 ? [0.5] : []);
}
const mainBar = u => { const st = S.meta.settings; return u === st.unit ? +st.bar || 0 : UNIT_DEFAULTS[u].bar; };
function barFor(ex, u) {
  const b = ex && (S.meta.exBar || {})[ex];
  if (b && isFinite(+b.v)) return b.u === u ? +b.v : r05(conv(+b.v, b.u, u));
  return ex && exKind(ex) === 'machine' ? 0 : mainBar(u);
}
const usesBar = ex => !!ex && (exKind(ex) === 'barbell' || !!(S.meta.exBar || {})[ex]);
/* Biggest plates first, the way people load a bar; if that can't land on the weight, any mix that does.
   Returns { side, load: [[plate, count]], exact, below, above } with below / above the nearest side weights you can load. */
function splitSide(side, list) {
  const out = []; let left = side; const add = p => { const l = out[out.length - 1]; if (l && l[0] === p) l[1]++; else out.push([p, 1]); };
  for (const p of list) while (left >= p - 1e-6) { add(p); left -= p; }
  if (left < 1e-6) return { side, load: out, exact: true, below: side, above: side };
  /* quarter-unit steps: every plate size is a multiple of 0.25 */
  const q = list.map(p => Math.round(p * 4)); const T = Math.floor(side * 4 + 1e-6), N = T + (q[0] || 0);
  const n = new Array(N + 1).fill(Infinity), last = new Array(N + 1).fill(-1); n[0] = 0;
  for (let i = 1; i <= N; i++) for (let k = 0; k < q.length; k++) if (q[k] <= i && n[i - q[k]] + 1 < n[i]) { n[i] = n[i - q[k]] + 1; last[i] = k; }
  let lo = T; while (lo > 0 && last[lo] < 0) lo--;
  let hi = Math.ceil(side * 4 - 1e-6); while (hi <= N && hi > 0 && last[hi] < 0) hi++;
  const mix = []; for (let i = lo; i > 0; i -= q[last[i]]) mix.push(list[last[i]]);
  const load = []; mix.sort((a, b) => b - a).forEach(p => { const l = load[load.length - 1]; if (l && l[0] === p) l[1]++; else load.push([p, 1]); });
  return { side, load, exact: Math.abs(lo / 4 - side) < 1e-6, below: lo / 4, above: hi <= N ? hi / 4 : null };
}
/* The short line under a barbell lift: "Per side: 2×45 · 25" */
function plates(total, unit, ex) {
  const u = unit || U(); const side = (total - barFor(ex, u)) / 2; if (side < -1e-9 || total > PLATE_MAX[u]) return null;
  if (side < 1e-9) return 'Empty bar';
  const r = splitSide(side, plateList(u)); const over = side - r.below;
  return 'Per side: ' + r.load.map(([p, n]) => (n > 1 ? n + '×' : '') + fmtP(p)).join(' · ') + (over > 0.01 ? ' (+' + fmtP(over) + ')' : '');
}
const nextSet = it => it.sets.find(x => !isDone(x)) || null;
const setTotal = (it, s) => { const w = s ? num(s.w || s.gw) : 0; return w > 0 ? r2(exSideOn(it.ex) ? w * 2 + barFor(it.ex, it.u || U()) : w) : 0; };
/* The lifts to offer: bar lifts in this workout, the one you're on first */
function plateLifts() {
  const a = S.active; if (!a) return [];
  const l = a.items.filter(it => usesBar(it.ex)); const cur = a.items.find(it => nextSet(it));
  const open = l.filter(nextSet); return (open.length ? open : l).slice().sort((x, y) => (y === cur) - (x === cur));
}
function PlateSheet({ itId, w: w0 }) {
  const lifts = plateLifts(); const all = (S.active && S.active.items) || [];
  const [id, setId] = useState(() => itId || (lifts[0] && lifts[0].id) || null);
  const it = all.find(x => x.id === id) || null; const ns = it && nextSet(it);
  const [u, setUnit] = useState(() => (it && it.u) || U());
  const start = x => { const t = setTotal(x, nextSet(x) || x.sets[x.sets.length - 1]); return t ? fmtP(t) : ''; };
  const [w, setW] = useState(() => w0 ? fmtP(w0) : it ? start(it) : '');
  const [own, setOwn] = useState(null); const [loose, setLoose] = useState(null);
  const bar = own != null ? Math.max(0, num(own) || 0) : it ? barFor(it.ex, u) : loose != null ? loose : mainBar(u);
  const list = plateList(u); const total = num(w) || 0; const side = r2((total - bar) / 2);
  const big = total > PLATE_MAX[u]; const res = total > 0 && side > 0 && !big ? splitSide(side, list) : null;
  const step = 2 * (list.includes(2.5) ? 2.5 : list[list.length - 1]);
  const pickLift = x => { setId(x.id); setUnit(x.u || U()); setW(start(x)); setOwn(null); };
  const saveBar = v => { if (!it) { setLoose(v); return; }
    commit(st => { st.meta.exBar = { ...(st.meta.exBar || {}), [it.ex]: { v, u } }; }, 'meta', 400); touch(); };
  const pickBar = v => { setOwn(null); saveBar(v); };
  const switchU = x => { if (x === u) return; setUnit(x); setOwn(null); setLoose(null); if (total > 0) setW(fmtP(Math.round(conv(total, u, x)))); };
  const togPlate = p => { const l = list.includes(p) ? list.filter(x => x !== p) : list.concat(p); if (!l.length) return;
    commit(st => { st.meta.settings.plateSet = { ...(st.meta.settings.plateSet || {}), [u]: l.sort((a, b) => b - a) }; }, 'meta', 400); S.rerender(); };
  const loads = res ? r2(res.below * 2 + bar) : 0;
  const j = ns ? it.sets.indexOf(ns) + 1 : 0; const setVal = ns && exSideOn(it.ex) ? side : total;
  const canUse = !!(ns && u === (it.u || U()) && total > 0 && side >= 0 && !big);
  const use = () => { ns.w = fmtP(setVal); afterEdit(it, ns); touch(); closeSheet(); showToast({ kind: 'info', text: 'Set ' + j + ' of ' + exName(it.ex) + ': ' + fmtP(setVal) + ' ' + u + (exSideOn(it.ex) ? ' each side' : '') }); };
  const bars = BAR_SIZES[u].includes(bar) || own != null ? BAR_SIZES[u] : [bar].concat(BAR_SIZES[u]);
  const say = res ? 'Each side: ' + res.load.map(([p, n]) => n + ' × ' + fmtP(p)).join(', ') : '';
  const discs = res ? res.load.reduce((o, [p, n]) => o.concat(new Array(n).fill(p)), []) : [];
  const top = PLATE_SIZES[u][0];
  return html`<${Sheet} label="Plate calculator"><h2>Plate calculator</h2>
    <p class="note">${it ? exName(it.ex) + (ns ? ' · set ' + j : '') : 'Total weight, bar included'}</p>
    ${lifts.length > 1 ? html`<div class="row wrap" style="gap:6px;margin-top:8px" role="group" aria-label="Exercise">${lifts.map(x => html`<button key=${x.id} class=${'chip' + (x.id === id ? ' on' : '')} aria-pressed=${x.id === id} onClick=${() => pickLift(x)}>${exName(x.ex)}</button>`)}</div>` : null}
    <div class="row" style="margin-top:14px;gap:8px;align-items:flex-end">
      <div style="flex:1;min-width:0"><label class="lbl" for="pc-w">Total weight (${u})</label><div class="row" style="gap:8px">
        <button class="btn pc-step" aria-label=${fmtP(step) + ' ' + u + ' less'} disabled=${total <= bar} onClick=${() => setW(fmtP(Math.max(bar, total - step)))}>−</button>
        <input class="field pc-w" id="pc-w" type="text" inputmode="decimal" enterkeyhint="done" autocomplete="off" placeholder=${fmtP(mainBar(u))} value=${w} onFocus=${selAll} onInput=${e => setW(e.target.value)} onKeyDown=${enterBlur}/>
        <button class="btn pc-step" aria-label=${fmtP(step) + ' ' + u + ' more'} onClick=${() => setW(fmtP(total > 0 ? total + step : bar + step))}>+</button></div></div>
      <div class="seg" role="group" aria-label="Unit">${['lb', 'kg'].map(x => html`<button key=${x} class=${u === x ? 'on' : ''} aria-pressed=${u === x} onClick=${() => switchU(x)}>${x}</button>`)}</div></div>
    <div class="card pc-res" id="pc-res" aria-live="polite">${big ? html`<p class="note">That’s more than this can work out. Check the number.</p>`
      : !(total > 0) ? html`<p class="note">Type the total weight to see what goes on each side.</p>`
      : side < 0 ? html`<p class="note">Lighter than the bar, which is ${fmtP(bar)} ${u} on its own.</p>`
      : side === 0 ? html`<b class="num">${bar ? 'Empty bar' : '0'}</b><p class="note">No plates needed.</p>`
      : html`<div class="row" style="align-items:baseline;gap:8px"><b class="num" id="pc-side">${fmtP(side)} ${u}</b><span class="note">each side</span></div>
        <p class="small muted num" id="pc-math">${bar ? fmtP(total) + ' − ' + fmtP(bar) + ' bar = ' + fmtP(total - bar) + ', split in two' : fmtP(total) + ' split in two, no bar'}</p>
        ${discs.length ? html`<div class="pc-bar" role="img" aria-label=${say}><span class="pc-sleeve"></span><span class="pc-collar"></span>${discs.map((p, k) => html`<span key=${k} class="pc-disc" style=${{ height: Math.round(34 + 58 * Math.sqrt(p / top)) + 'px' }}>${fmtP(p)}</span>`)}</div>
        <div class="pc-list num" id="pc-list">${res.load.map(([p, n]) => html`<span key=${p}><b>${n}</b> × ${fmtP(p)}</span>`)}</div>` : null}
        ${res.exact ? null : html`<p class="note" id="pc-near">Your plates can’t make ${fmtP(total)} exactly. ${discs.length ? 'Shown: ' + fmtP(loads) + ' ' + u + '.' : ''}</p>
          <div class="row wrap" style="gap:6px;margin-top:6px">${[res.below, res.above].filter(x => x != null).map(x => r2(x * 2 + bar)).filter(x => x > 0).map(x => html`<button key=${x} class="chip" onClick=${() => setW(fmtP(x))}>Use ${fmtP(x)}</button>`)}</div>`}`}</div>
    <div style="margin-top:14px"><span class="lbl pc-lbl">Bar (${u})</span><div class="row wrap" style="gap:6px;margin-top:6px" role="group" aria-label="Bar weight">${bars.map(b => html`<button key=${b} class=${'chip' + (own == null && b === bar ? ' on' : '')} id=${'pc-bar-' + String(b).replace('.', '_')} aria-pressed=${own == null && b === bar} onClick=${() => pickBar(b)}>${b ? fmtP(b) : 'No bar'}</button>`)}
      <button class=${'chip' + (own != null ? ' on' : '')} id="pc-bar-own" aria-pressed=${own != null} onClick=${() => setOwn(own != null ? null : '')}>Other</button></div>
      ${own != null ? html`<input class="field" style="margin-top:8px" id="pc-own" type="text" inputmode="decimal" autocomplete="off" aria-label=${'Bar weight in ' + u} placeholder="Bar weight" value=${own} onInput=${e => { setOwn(e.target.value); if (num(e.target.value) > 0) saveBar(num(e.target.value)); }} onKeyDown=${enterBlur}/>` : null}
      ${it ? html`<p class="small muted" style="margin-top:6px">Remembered for ${exName(it.ex)}.</p>` : null}</div>
    <details class="meas-det"><summary><b>Plates your gym has</b><span class="small muted">${list.length} sizes</span></summary>
      <div class="row wrap" style="gap:6px;margin:6px 0 4px" role="group" aria-label="Plate sizes">${PLATE_SIZES[u].map(p => html`<button key=${p} class=${'chip' + (list.includes(p) ? ' on' : '')} id=${'pc-p-' + String(p).replace('.', '_')} aria-pressed=${list.includes(p)} onClick=${() => togPlate(p)}>${fmtP(p)}</button>`)}</div></details>
    <div class="stack" style="margin-top:14px">${canUse ? html`<button class="btn primary wide" id="pc-use" onClick=${use}>Use ${fmtP(setVal)} ${u}${exSideOn(it.ex) ? ' each side' : ''} for set ${j}</button>` : null}
      <button class="btn wide" onClick=${closeSheet}>Done</button></div><//>`;
}
/* The button: only on the workout screen, where the quick-log + isn't shown. Not on runs, rounds and timed-only sessions. */
function PlateFab({ tab, view }) {
  const a = S.active; if (tab !== 'train' || view || !a) return null;
  if (a.items.length && a.items.every(it => isMeasured(exKind(it.ex)))) return null;
  return html`<button class=${'fab mini-fab' + (S.rest ? ' over-rest' : '')} id="plate-fab" aria-label="Plate calculator" onClick=${() => openSheet({ type: 'plates' })}>${I.calc}</button>`;
}
