/* ============ Warm-up sets you log (Nov 30, Newt: "I need to be able to log things as a warmup set") ============
   An exercise can have warm-up rows above its working sets, marked W. They are kept apart from the working sets
   (it.wu in the workout, item.wu = [{ w, r }] in history), so they never count toward volume, sets per muscle, PRs,
   next-weight targets or reps-left. Add one with + Warm-up, or tap Add these on the warm-up suggestion. A row is logged
   with its tick (the faded numbers are used if the boxes are empty) or by typing its reps. */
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
function WarmRows({ it }) {
  const rows = it.wu || []; if (!rows.length) return null; const u = it.u || U();
  const log = x => { if (!x.w && x.gw) x.w = x.gw; if (!x.r && x.gr) x.r = x.gr; x.done = Math.round(num(x.r)) >= 1; touch(); S.rerender(); };
  return html`<div class="wu-rows" role="group" aria-label=${exName(it.ex) + ' warm-up sets'}>${rows.map((x, k) => html`<div key=${x.id} class=${'wu-row' + (wuDone(x) ? ' done' : '')}>
    <span class="wu-lbl" aria-hidden="true">W</span>
    <input id=${'wuw-' + x.id} type="text" inputmode="decimal" autocomplete="off" value=${x.w} placeholder=${x.gw || '–'} aria-label=${'Warm-up ' + (k + 1) + ' ' + u} onFocus=${selAll} onInput=${e => { x.w = e.target.value; touch(); }} onKeyDown=${enterBlur}/>
    <input id=${'wur-' + x.id} type="text" inputmode="numeric" autocomplete="off" value=${x.r} placeholder=${x.gr || '–'} aria-label=${'Warm-up ' + (k + 1) + ' reps'} onFocus=${selAll} onInput=${e => { x.r = e.target.value; x.done = Math.round(num(x.r)) >= 1; touch(); }} onChange=${() => S.rerender()} onKeyDown=${enterBlur}/>
    <button class=${'wu-tick' + (wuDone(x) ? ' on' : '')} id=${'wut-' + x.id} aria-pressed=${wuDone(x)} aria-label=${(wuDone(x) ? 'Warm-up ' + (k + 1) + ' logged. Undo' : 'Log warm-up ' + (k + 1))} onClick=${() => { if (wuDone(x)) { x.done = false; x.r = ''; touch(); S.rerender(); } else log(x); }}>${I.check}</button>
    <button class="tip-x" aria-label=${'Remove warm-up ' + (k + 1)} onClick=${() => { it.wu = it.wu.filter(y => y !== x); touch(); S.rerender(); }}>${I.x}</button></div>`)}</div>`;
}
/* For history: "Warm-up 95 × 10, 135 × 5" */
const wuText = (wu, u) => (wu || []).map(x => fmt(x.w) + ' × ' + x.r).join(', ') + (u ? ' ' + u : '');
