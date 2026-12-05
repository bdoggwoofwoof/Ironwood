/* ============ Plan changes from a workout (Dec 5, Newt) ============
   "make the change thing for any structural change but also somehow give an option for it to not be asked everytime,
   perhaps only ask when the workout is finished" · "structural changes include deleting sets".
   A workout started from a plan remembers how it started (a.base). Structural changes made during it are found by
   comparing the workout with that start: a swapped exercise, an added or removed exercise, added or deleted sets, a new
   rep range, a superset linked or unlinked, and a new exercise order. Warm-ups, weights, reps and notes are not
   structural. Ironwood then asks whether each change is just for this workout or for the plan too, from next time.
   settings.planAsk: 'finish' (default: once, when you save the workout), 'each' (right after each change), 'never'
   (changes stay in this workout). Changing a library plan makes your edited copy of it, as Edit does.
   a.keep = changes you kept to this workout, so they aren't asked about again. */
const PLAN_ASK = [['finish', 'When I finish'], ['each', 'After each change'], ['never', 'Never']];
const planAsk = () => { const v = S.meta.settings.planAsk; return PLAN_ASK.some(o => o[0] === v) ? v : 'finish'; };
const baseOf = it => ({ id: it.id, slot: it.slot || null, ex: it.ex, n: it.sets.length, group: it.group || '', ss: !!it.ss });
function setPlanBase(a) { if (a && a.routineId && getRoutine(a.routineId)) { a.base = a.items.map(baseOf); a.keep = []; } }
function planOfWorkout(a) { return a && a.base && a.routineId ? getRoutine(a.routineId) : null; }
function planDayName(a) { const r = planOfWorkout(a); if (!r) return ''; const d = r.days.find(x => x.id === a.dayId); return r.name + (r.days.length > 1 && d ? ' · ' + d.name : ''); }
const setsTxt = n => n + ' set' + (n === 1 ? '' : 's');
/* The changes since the workout started, each { k, text, kind, id } */
function planChanges(a) {
  if (!planOfWorkout(a) || isMeasuredWorkout(a)) return [];
  const out = []; const now = new Map(a.items.map(it => [it.id, it])); const was = new Map(a.base.map(b => [b.id, b]));
  for (const b of a.base) if (!now.has(b.id) && b.slot) out.push({ k: 'rm:' + b.id, kind: 'rm', id: b.id, text: 'Remove ' + exName(b.ex) });
  a.items.forEach((it, i) => {
    const b = was.get(it.id);
    if (!b || !b.slot) { if (!b) out.push({ k: 'add:' + it.id, kind: 'add', id: it.id, text: 'Add ' + exName(it.ex) + ' (' + setsTxt(it.sets.length) + ')' }); return; }
    if (it.ex !== b.ex) out.push({ k: 'ex:' + it.id + ':' + it.ex, kind: 'ex', id: it.id, text: 'Swap ' + exName(b.ex) + ' for ' + exName(it.ex) });
    if (it.sets.length !== b.n) out.push({ k: 'n:' + it.id + ':' + it.sets.length, kind: 'n', id: it.id, text: exName(it.ex) + ': ' + setsTxt(it.sets.length) + ' instead of ' + b.n });
    if ((it.group || '') !== b.group) out.push({ k: 'g:' + it.id + ':' + (it.group || ''), kind: 'g', id: it.id, text: exName(it.ex) + ': ' + (it.group ? (RANGE_NAME[it.group] || it.group) : 'no') + ' rep range' + (b.group ? ' instead of ' + (RANGE_NAME[b.group] || b.group) : '') });
    if (!!it.ss !== b.ss && i > 0) out.push({ k: 'ss:' + it.id + ':' + (+!!it.ss), kind: 'ss', id: it.id, text: it.ss ? 'Superset ' + exName(it.ex) + ' with ' + exName(a.items[i - 1].ex) : exName(it.ex) + ' on its own, not in a superset' });
  });
  const order = a.items.filter(it => was.has(it.id) && was.get(it.id).slot).map(it => it.id);
  const order0 = a.base.filter(b => b.slot && now.has(b.id)).map(b => b.id);
  if (order.join() !== order0.join()) out.push({ k: 'ord:' + order.join(), kind: 'ord', text: 'New exercise order' });
  const keep = new Set(a.keep || []); return out.filter(c => !keep.has(c.k));
}
const isMeasuredWorkout = a => !!(a.run || a.fight || a.timer);
/* Write the chosen changes into the plan, then move the workout's start point so they aren't asked about again */
function applyPlanChanges(a, picks) {
  const id = a.routineId; const src = getRoutine(id); if (!src || !picks.length) return;
  commit(st => {
    const r = st.meta.routines[id] ? st.meta.routines[id] : (st.meta.routines[id] = libBase(id) ? { ...clone(src), source: 'mine', base: id, createdAt: Date.now() } : clone(src));
    const day = r.days.find(d => d.id === a.dayId) || r.days.find(d => d.items.some(x => a.base.some(b => b.slot === x.id))); if (!day) return;
    const find = slot => day.items.find(x => x.id === slot);
    for (const c of picks) {
      const it = c.id ? a.items.find(x => x.id === c.id) : null; const b = c.id ? a.base.find(x => x.id === c.id) : null;
      if (c.kind === 'rm') { const slot = b && b.slot; day.items = day.items.filter(x => x.id !== slot); a.base = a.base.filter(x => x.id !== c.id); }
      else if (c.kind === 'add' && it) {
        const nid = uid('ri'); const k = a.items.indexOf(it); let at = 0;
        for (let j = k - 1; j >= 0; j--) { const s = a.items[j].slot; const p = s ? day.items.findIndex(x => x.id === s) : -1; if (p >= 0) { at = p + 1; break; } }
        day.items.splice(at, 0, { id: nid, ex: it.ex, sets: it.sets.length, reps: (it.target && it.target.reps) || '', group: it.group || '', ss: !!it.ss && at > 0, note: '' });
        it.slot = nid; a.base.splice(Math.min(k, a.base.length), 0, baseOf(it));
      } else if (it && b && b.slot && find(b.slot)) {
        const x = find(b.slot);
        if (c.kind === 'ex') { x.ex = it.ex; b.ex = it.ex; delete it.planned; }
        if (c.kind === 'n') { x.sets = Math.max(1, (+x.sets || b.n) + it.sets.length - b.n); b.n = it.sets.length; }
        if (c.kind === 'g') { x.group = it.group || ''; if (it.group in RANGE_REPS) x.reps = RANGE_REPS[it.group]; b.group = it.group || ''; }
        if (c.kind === 'ss') { x.ss = !!it.ss; b.ss = !!it.ss; }
      }
      if (c.kind === 'ord') {
        const slots = a.items.map(t => { const bb = a.base.find(y => y.id === t.id); return bb && bb.slot; }).filter(s => s && find(s));
        const pos = day.items.map((x, j) => slots.includes(x.id) ? j : -1).filter(j => j >= 0); const moved = slots.map(find);
        pos.forEach((p, j) => { day.items[p] = moved[j]; });
        const ids = a.items.map(t => t.id); a.base.sort((p, q) => ids.indexOf(p.id) - ids.indexOf(q.id));
      }
    }
    if (day.items[0]) day.items[0].ss = false;
  }, 'meta');
  touch();
}
function keepPlanChanges(a, list) { a.keep = [...(a.keep || []), ...list.map(c => c.k)]; touch(); }
/* After each change (settings.planAsk 'each'): ask once things settle (no sheet open, not typing) */
let PLAN_ASK_T = 0;
function planAskSoon() {
  clearTimeout(PLAN_ASK_T); const a = S.active; if (!a || !a.base || planAsk() !== 'each') return;
  PLAN_ASK_T = setTimeout(() => {
    const ae = document.activeElement; if (SHEET_H.open || (ae && /INPUT|TEXTAREA/.test(ae.tagName)) || S.active !== a) return;
    const ch = planChanges(a); if (ch.length) openSheet({ type: 'planChg', when: 'each' });
  }, 700);
}
/* When you save the workout (settings.planAsk 'finish'): ask first, then save */
function finishWithPlanAsk() {
  const a = S.active; const ch = a && a.base && planAsk() === 'finish' ? planChanges(a) : [];
  if (ch.length) { openSheet({ type: 'planChg', when: 'finish' }); return; }
  closeSheet(); finishWorkout();
}
function PlanChgSheet({ when }) {
  const a = S.active; const ch = a ? planChanges(a) : []; const [off, setOff] = useState({}); const [, re] = useState(0);
  const done = () => { if (when === 'finish') { closeSheet(); finishWorkout(); } else closeSheet(); };
  if (!a || !ch.length) return html`<${Sheet} label="Plan changes"><p class="note">No changes to the plan.</p><button class="btn primary wide" onClick=${done}>${when === 'finish' ? 'Save workout' : 'Done'}</button><//>`;
  const picks = ch.filter(c => !off[c.k]);
  const mode = planAsk(); const setMode = v => { commit(x => { x.meta.settings.planAsk = v; }, 'meta', 600); re(n => n + 1); };
  return html`<${Sheet} label="Change the plan too?"><h2>Change the plan too?</h2>
    <p class="note">You changed this workout. Keep ${ch.length === 1 ? 'it' : 'them'} just for today, or update ${planDayName(a)} from next time. Logged workouts stay as they were.</p>
    <div class="stack" id="plan-chg-list" style="gap:4px;margin:10px 0 12px">${ch.map(c => html`<label key=${c.k} class="toggle-row" for=${'pc-' + c.k}><span>${c.text}</span><input type="checkbox" id=${'pc-' + c.k} checked=${!off[c.k]} onChange=${e => setOff({ ...off, [c.k]: !e.target.checked })}/></label>`)}</div>
    <div class="stack">
      <button class="btn primary wide" id="pc-plan" disabled=${!picks.length} onClick=${() => { applyPlanChanges(a, picks); keepPlanChanges(a, ch.filter(c => off[c.k])); showToast({ kind: 'info', text: (planOfWorkout(a) || {}).name + ' updated' }); done(); }}>${picks.length === ch.length ? 'Update the plan' : 'Update the plan with ' + picks.length}</button>
      <button class="btn wide" id="pc-today" onClick=${() => { keepPlanChanges(a, ch); done(); }}>Just this workout</button></div>
    <div style="margin-top:14px"><span class="lbl">Ask about plan changes</span><div class="seg wide" id="pc-mode">${PLAN_ASK.map(([k, l]) => html`<button key=${k} class=${mode === k ? 'on' : ''} aria-pressed=${mode === k} onClick=${() => setMode(k)}>${l}</button>`)}</div>
      ${mode === 'never' ? html`<p class="small muted" style="margin-top:6px">From now on, changes stay in the workout they're made in. Change this in More training settings.</p>` : null}</div><//>`;
}
