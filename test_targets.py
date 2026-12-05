"""Targets to beat (Nov 24, Newt): holding a weight aims one more rep per set; a new weight aims for the reps last time's
sets predict at it; a weight clearly outside the range moves after one workout (at most 20% down or 25% up)."""
import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
PORT = 8856
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', 'dist'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (' - ' + str(detail) if detail else ''))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 844})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'http://localhost:{PORT}/'); await pg.wait_for_timeout(1000)
        ev = pg.evaluate
        async def plan(ex, w, reps, target, sets=3, ri=None):
            return await ev(f"""(() => {{ commit(st => {{ st.sessions = {{}}; st.active = null; const t = Date.now() - 3 * 864e5;
              st.sessions.h = {{ id: 'h', name: 'W', startedAt: t, endedAt: t + 3e6, items: [{{ id: 'i', ex: '{ex}', sets: {reps}.map((r, j, a) => ({{ w: {w}, r, ...(j === a.length - 1 && {ri if ri is not None else 'null'} != null ? {{ ri: {ri if ri is not None else 'null'} }} : {{}}) }})) }}] }}; }}, 'sessions');
              startWorkout(null, null); S.active.items.push(makeSlot({{ ex: '{ex}', sets: {sets}, reps: '{target}' }})); touch();
              const it = S.active.items[0]; const o = {{ gw: it.sets.map(s => s.gw), gr: it.sets.map(s => s.gr), prog: it.prog && it.prog.mode, msg: it.prog && it.prog.msg }}; commit(st => {{ st.active = null; }}, 'active'); return o; }})()""")
        r = await plan('b-leg-extension', 150, [7, 7, 5], '12-15')
        check('too heavy (150 × 7, 7, 5 on 12–15): lighter after one workout', r['gw'][0] == '125' and r['prog'] == 'step' and 'Lighter today' in r['msg'], r)
        check('...aiming inside the range', all(12 <= int(x) <= 15 for x in r['gr']), r['gr'])
        r = await plan('b-bench-press', 135, [8, 7, 6], '6-10')
        check('holding: one more rep per set', r['gw'] == ['135'] * 3 and r['gr'] == ['9', '8', '7'] and r['prog'] == 'beat', r)
        r = await plan('b-bench-press', 135, [10, 10, 10], '6-10')
        check('all at the top: heavier, reps predicted from last time (not reset to the bottom)', r['gw'][0] == '140' and r['gr'] == ['8', '8', '8'], r)  # 135 × 10 predicts about 8.6 at 140
        r = await plan('b-leg-curl', 100, [20, 19, 18], '10-12')
        check('too light (20, 19, 18 on 10–12): heavier after one workout, at most 25%', r['prog'] == 'bump' and 100 < float(r['gw'][0]) <= 125 and 'Heavier today' in r['msg'], r)
        r = await plan('b-lateral-raises', 20, [8, 8, 8], '12-15')
        check('a big cut is capped: 20 lb with 5 lb steps holds', r['gw'][0] == '20', r)
        # Dec 1 (Newt): targets read as one plan, never higher on a later set (Seated Cable Row: 110 × 8, 100 × 8, 100 × 8 on 10–12)
        async def plan2(ex, sets, target, n=3, drops=False):
            return await ev(f"""(() => {{ commit(st => {{ st.sessions = {{}}; st.active = null; const t = Date.now() - 3 * 864e5;
              st.sessions.h = {{ id: 'h', name: 'W', startedAt: t, endedAt: t + 3e6, items: [{{ id: 'i', ex: '{ex}', sets: {sets} }}] }}; }}, 'sessions');
              startWorkout(null, null); S.active.items.push(makeSlot({{ ex: '{ex}', sets: {n}, reps: '{target}' }})); touch();
              const it = S.active.items[0]; const o = {{ gw: it.sets.map(s => s.gw), gr: it.sets.map(s => +s.gr), prog: it.prog && it.prog.mode, msg: it.prog && it.prog.msg }}; commit(st => {{ st.active = null; }}, 'active'); return o; }})()""")
        mono = lambda g: all(g[i] >= g[i + 1] for i in range(len(g) - 1))
        r = await plan2('b-seated-cable-row', "[{ w: 110, r: 8 }, { w: 100, r: 8 }, { w: 100, r: 8 }]", '10-12')
        check('lighter weight: no dip, each set at or below the one before (no reps-left answer)', r['gw'] == ['100'] * 3 and mono(r['gr']) and r['gr'][0] == 11 and min(r['gr']) >= 10, r)
        r = await plan2('b-seated-cable-row', "[{ w: 110, r: 8 }, { w: 100, r: 8 }, { w: 100, r: 8, ri: 3 }]", '10-12')
        check('...with 3 left on the last set, the sets hold steady', r['gr'] == [11, 11, 11], r)
        r = await plan2('b-bench-press', "[{ w: 135, r: 10 }, { w: 135, r: 8 }, { w: 135, r: 9 }]", '6-10')
        check('holding a weight: one more rep per set, smoothed so no set asks more than the one before', r['gr'] == [10, 9, 9] and r['prog'] == 'beat', r)
        r = await plan2('b-leg-extension', "[{ w: 100, r: 16 }, { w: 100, r: 14 }, { w: 100, r: 12 }]", '8-12')
        check('heavier weight: later sets allow for the reps you lost per set last time', mono(r['gr']) and r['gr'][0] > r['gr'][2], r)
        # Drop sets: reps left is about the last drop; the main weight counts as taken to failure
        r = await plan2('b-cable-curl', "[{ w: 30, r: 12 }, { w: 30, r: 12 }, { w: 30, r: 8, ri: 4, dr: [{ w: 25, r: 4 }] }]", '8-12')
        r0 = await plan2('b-cable-curl', "[{ w: 30, r: 12 }, { w: 30, r: 12 }, { w: 30, r: 8, ri: 4 }]", '8-12')
        check('a drop set\u2019s reps-left answer doesn\u2019t say the main weight was easy', r['prog'] != 'push' and r0['prog'] == 'push', [r, r0])
        await ev("""(() => { commit(st => { st.sessions = {}; st.active = null; }, 'sessions'); startWorkout(null, null); const it = makeSlot({ ex: 'b-cable-curl', sets: 1, reps: '8-12' }); S.active.items.push(it);
          const s = it.sets[0]; s.w = '30'; s.r = '8'; s.c = Date.now(); s.drops = [{ id: 'd1', w: '25', r: '4' }]; touch(); UI.setTab('train'); S.rerender(); })()""")
        await pg.wait_for_timeout(300)
        t = await ev("(document.querySelector('.rir-row') || {}).textContent || ''")
        check('on a drop set the question reads Reps left on the last drop?', 'Reps left on the last drop?' in t, t[:60])
        await ev("commit(st => { st.active = null; }, 'active')")
        # Dec 5 (Newt): a ↓ badge on a lighter weight, tap for why
        await ev("""(() => { commit(st => { st.sessions = {}; st.active = null; const t = Date.now() - 3 * 864e5; st.sessions.h = { id: 'h', name: 'W', startedAt: t, endedAt: t + 3e6, items: [{ id: 'i', ex: 'b-cable-fly', u: 'lb', sets: [{ w: 40, r: 8 }, { w: 40, r: 6 }, { w: 40, r: 3 }] }, { id: 'j', ex: 'b-bench-press', u: 'lb', sets: [{ w: 135, r: 8 }] }] }; }, 'sessions');
          startWorkout(null, null); S.active.items.push(makeSlot({ ex: 'b-cable-fly', sets: 3, reps: '10-15' }), makeSlot({ ex: 'b-bench-press', sets: 1, reps: '6-10' })); touch(); UI.setTab('train'); S.rerender(); })()""")
        await pg.wait_for_timeout(400)
        check('lighter sets get a badge on the weight; same weight doesn\u2019t', await pg.locator('.w-dn').count() == 3)
        await pg.locator('.w-dn').first.click(); await pg.wait_for_timeout(300)
        t = await ev("(document.querySelector('.toast') || {}).textContent || ''")
        check('tapping it says why', 'Lighter today: 35 lb instead of 40' in t and 'under the 10–15 range' in t, t)
        check('...and the explanation line stays on the exercise', await pg.locator('.hint.prog-step').count() == 1)
        sid = await ev("S.active.items[0].sets[0].id")
        await pg.fill('#w-' + sid, '40'); await pg.wait_for_timeout(200)
        check('typing your own weight removes the badge', await pg.locator('#wdn-' + sid).count() == 0)
        await ev("commit(st => { st.active = null; }, 'active')")
        check('no page errors', not errs, errs[:2])
        await b.close()
asyncio.run(main()); srv.kill()
print(f'{sum(results)}/{len(results)} passed')
