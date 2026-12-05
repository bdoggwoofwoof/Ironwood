/* ============ Warm-up sets you log (Nov 30, Newt: "I need to be able to log things as a warmup set") ============
   An exercise can have warm-up rows above its working sets, marked W. They are kept apart from the working sets
   (it.wu in the workout, item.wu = [{ w, r }] in history), so they never count toward volume, sets per muscle, PRs,
   next-weight targets or reps-left. Add one with + Warm-up, or tap Add these on the warm-up suggestion. A row is logged
   like a working set (see WarmRow below; the faded numbers are used if the boxes are empty). */
function addWarmup(it, w, r) {
  it.wu = [...(it.wu || []), { id: uid('wu'), w: '', r: '', gw: w ? String(w) : '', gr: r ? String(r) : '', done: false }];
  touch(); S.rerender();
}
function addSuggestedWarmups(it) {
  const ws = typeof warmupSets === 'function' ? warmupSets(it) : [];
  if (!ws.length) return addWarmup(it, '', '');
  it.wu = [...(it.wu || []), ...ws.map(([w, r]) => ({ id: uid('wu'), w: '', r: '', gw: String(w), gr: String(r), done: false }))]; touch(); S.rerender();
}
const wuDone = x => !!x.done || Math.round(num(x.r)) >= 1;
/* Dec 5 (Newt): warm-up rows look and work like working sets — no tick or ×. Tap W for Log / Clear / Remove, swipe right
   to log (or clear), swipe left to remove, or type the reps. Logged rows get the same highlight as a logged set. */
function wuLog(it, x) { if (!x.w && x.gw) x.w = x.gw; if (!x.r && x.gr) x.r = x.gr; x.done = Math.round(num(x.r)) >= 1; touch(); S.rerender(); }
function wuClear(it, x) { x.done = false; x.r = ''; touch(); S.rerender(); }
function wuRemove(it, x) { it.wu = (it.wu || []).filter(y => y !== x); touch(); S.rerender(); }
function WarmRow({ it, x, k, u }) {
  const ref = useRef(null); const drag = useRef(null); const done = wuDone(x);
  const [ne, setNe] = useState(false); const noteRef = useRef(null);   /* Dec 5 (Newt): a note per warm-up, like working sets */
  useEffect(() => { if (ne && noteRef.current) noteRef.current.focus(); }, [ne]);
  const noteCell = ne
    ? html`<input ref=${noteRef} id=${'wun-n-' + x.id} class="note" type="text" autocomplete="off" translate=${false} value=${x.n || ''} placeholder="Note" aria-label=${'Warm-up ' + (k + 1) + ' note'}
        onInput=${e => { x.n = e.target.value; touch(); }} onBlur=${() => setNe(false)} onKeyDown=${enterBlur}/>`
    : x.n ? html`<button class="note-txt" translate=${false} aria-label=${'Edit note for warm-up ' + (k + 1)} onClick=${() => setNe(true)}>${x.n}</button>`
    : html`<button class="note-add" id=${'wun-add-' + x.id} aria-label=${'Add a note to warm-up ' + (k + 1)} onClick=${() => setNe(true)}>${I.note}</button>`;
  const setX = (v, anim) => { const el = ref.current; if (!el) return; el.style.transition = anim ? 'transform .18s ease-out' : 'none'; el.style.transform = v ? 'translateX(' + v + 'px)' : ''; };
  const down = e => { if (e.pointerType === 'mouse' && e.button !== 0) return; drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId, on: false, dx: 0 }; };
  const move = e => { const d = drag.current; if (!d || d.id !== e.pointerId) return; const dx = e.clientX - d.x, dy = e.clientY - d.y;
    if (!d.on) { if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) { drag.current = null; return; } if (Math.abs(dx) < 10 || Math.abs(dx) < Math.abs(dy) * 1.3) return;
      d.on = true; try { ref.current.setPointerCapture(e.pointerId); } catch (_) {} const ae = document.activeElement; if (ae && ref.current.contains(ae)) ae.blur(); }
    d.dx = dx; setX(dx, false); };
  const up = () => { const d = drag.current; drag.current = null; if (!d || !d.on) return; const W = ref.current.offsetWidth;
    if (d.dx > W * 0.4) { setX(0, true); done ? wuClear(it, x) : wuLog(it, x); }
    else if (d.dx < -W * 0.4) { setX(-W, true); setTimeout(() => wuRemove(it, x), 170); }
    else setX(0, true); };
  const cancel = () => { if (drag.current && drag.current.on) setX(0, true); drag.current = null; };
  return html`<div ref=${ref} class=${'set-row wu-row' + (done ? ' done' : '')} onPointerDown=${down} onPointerMove=${move} onPointerUp=${up} onPointerCancel=${cancel}>
    <button type="button" class="n wu-lbl" id=${'wun-' + x.id} aria-label=${'Warm-up ' + (k + 1) + (done ? ', logged' : '') + '. Actions'} onClick=${() => openSheet({ type: 'wuActs', it, x })}>W</button>
    <input id=${'wuw-' + x.id} type="text" inputmode="decimal" autocomplete="off" value=${x.w} placeholder=${x.gw || '–'} aria-label=${'Warm-up ' + (k + 1) + ' ' + u} onFocus=${selAll} onInput=${e => { x.w = e.target.value; touch(); }} onKeyDown=${enterBlur}/>
    <input id=${'wur-' + x.id} type="text" inputmode="numeric" autocomplete="off" value=${x.r} placeholder=${x.gr || '–'} aria-label=${'Warm-up ' + (k + 1) + ' reps'} onFocus=${selAll} onInput=${e => { x.r = e.target.value; x.done = Math.round(num(x.r)) >= 1; touch(); }} onChange=${() => S.rerender()} onKeyDown=${enterBlur}/>
    <div class="last-note">${noteCell}</div></div>`;
}
function WarmRows({ it }) {
  const rows = it.wu || []; if (!rows.length) return null; const u = it.u || U();
  return html`<div class="wu-rows" role="group" aria-label=${exName(it.ex) + ' warm-up sets'}>${rows.map((x, k) => html`<${WarmRow} key=${x.id} it=${it} x=${x} k=${k} u=${u}/>`)}</div>`;
}
function WuActsSheet({ it, x }) {
  const k = (it.wu || []).indexOf(x); if (k < 0) return null; const done = wuDone(x); const go = fn => { closeSheet(); fn(); };
  return html`<${Sheet} label=${'Warm-up ' + (k + 1)}><h2>Warm-up ${k + 1}</h2><p class="note">${exName(it.ex)}${done ? ' · logged' : ''}</p>
    <div class="stack" style="margin-top:12px">
      <button class="btn wide" id="wa-log" onClick=${() => go(() => done ? wuClear(it, x) : wuLog(it, x))}>${done ? 'Clear this warm-up' : 'Log this warm-up'}</button>
      <button class="btn wide danger" id="wa-del" onClick=${() => go(() => wuRemove(it, x))}>Remove warm-up</button>
      <button class="btn wide" onClick=${closeSheet}>Cancel</button></div><//>`;
}
/* For history: "Warm-up 95 × 10, 135 × 5" */
const wuText = (wu, u) => (wu || []).map(x => fmt(x.w) + ' × ' + x.r + (x.n ? ' (' + x.n + ')' : '')).join(', ') + (u ? ' ' + u : '');
