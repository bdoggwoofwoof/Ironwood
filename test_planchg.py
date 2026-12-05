"""Plan changes from a workout (Dec 5, Newt): structural changes made during a workout from a plan (swap, add or remove
an exercise, add or delete sets, rep range, superset, order) are asked about: just this workout, or the plan too from
next time. By default Ironwood asks once when you save the workout; it can ask after each change, or never."""
import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
PORT = 8873
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', 'dist'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (' - ' + str(detail) if detail else ''))
START = """(() => { commit(st => { st.active = null; }, 'active'); S.active = null; const r = getRoutine('bi-sapwood'); startWorkout(r, r.days[1]); UI.setTab('train'); closeSheet(); return S.active.items.map(i => [i.slot, i.ex, i.sets.length]); })()"""
LOGALL = "S.active.items.forEach(i => i.sets.forEach(x => { x.w = '50'; x.r = '10'; x.c = Date.now(); })); touch()"
PLAN = "getRoutine('bi-sapwood').days[1].items.map(i => [i.id, i.ex, +i.sets, !!i.ss])"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 844})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("try{['tourDone','setupOffered','bgOffered','swiped'].forEach(k=>localStorage.setItem('liftbook.'+k,'1'))}catch(e){}")
        await pg.goto(f'http://localhost:{PORT}/'); await pg.wait_for_timeout(1000)
        ev = pg.evaluate
        check('asks when you finish by default', await ev("planAsk()") == 'finish')
        plan0 = await ev(PLAN)
        items = await ev(START); await pg.wait_for_timeout(300)
        check('a workout from a plan remembers how it started', await ev("S.active.base.length") == len(items))
        # Swap + delete a set + add an exercise, nothing asked yet
        await ev("openSheet({ type: 'slot', it: S.active.items[2] })"); await pg.wait_for_timeout(300)
        await pg.click('#opt-swap'); await pg.wait_for_timeout(300); await pg.locator('#swap-top .opt').first.click(); await pg.wait_for_timeout(900)
        check('no question in the middle of the workout', await pg.locator('#pc-plan').count() == 0)
        check('the exercise sheet says when it will ask', await ev("(() => { openSheet({ type: 'slot', it: S.active.items[0] }); return true; })()") and 'when you finish' in await pg.inner_text('#slot-plan-note'))
        await ev("closeSheet()")
        swapped = await ev("S.active.items[2].ex")
        await ev("deleteSet(S.active.items[0], S.active.items[0].sets[S.active.items[0].sets.length - 1])"); await pg.wait_for_timeout(200)
        await ev("S.active.items.push(makeSlot({ ex: 'b-leg-extension', sets: 2, reps: '10-15' })); touch()"); await pg.wait_for_timeout(200)
        ch = await ev("planChanges(S.active).map(c => c.kind)")
        check('it finds a swap, a deleted set and an added exercise', sorted(ch) == ['add', 'ex', 'n'], ch)
        await ev(LOGALL)
        await ev("openSheet({ type: 'finish' })"); await pg.wait_for_timeout(300); await pg.click('#finish-save'); await pg.wait_for_timeout(300)
        t = await pg.inner_text('.sheet')
        check('Save workout asks first, listing each change', 'change the plan too?' in t.lower() and 'Swap' in t and 'instead of' in t and 'Add Leg Extension' in t, t[:300])
        # Untick the added exercise, update the plan with the other two
        k = await ev("planChanges(S.active).find(c => c.kind === 'add').k")
        await pg.click(f"[id='pc-{k}']"); await pg.wait_for_timeout(100)
        check('you can leave one out', 'with 2' in await pg.inner_text('#pc-plan'))
        await pg.click('#pc-plan'); await pg.wait_for_timeout(500)
        check('...then the workout is saved', await ev("!S.active") and await ev("sessionList().length") == 1)
        plan1 = await ev(PLAN)
        check('the plan has the swap and one set fewer on the first exercise', plan1[2][1] == swapped and plan1[0][2] == plan0[0][2] - 1 and len(plan1) == len(plan0), [plan0[:3], plan1[:3]])
        check('...a library plan becomes your edited copy', await ev("!!S.meta.routines['bi-sapwood'] && S.meta.routines['bi-sapwood'].base === 'bi-sapwood'"))
        await ev("closeSheet()")
        items2 = await ev(START)
        check('the next workout starts from the changed plan', items2[2][1] == swapped and items2[0][2] == plan1[0][2])
        # Just this workout: remove an exercise and reorder, keep them for today only
        await ev("const a = S.active; a.items.splice(1, 1); [a.items[2], a.items[3]] = [a.items[3], a.items[2]]; touch()"); await pg.wait_for_timeout(200)
        ch = await ev("planChanges(S.active).map(c => c.kind)")
        check('it finds a removed exercise and a new order', 'rm' in ch and 'ord' in ch, ch)
        await ev(LOGALL); await ev("openSheet({ type: 'finish' })"); await pg.wait_for_timeout(300); await pg.click('#finish-save'); await pg.wait_for_timeout(300)
        await pg.click('#pc-today'); await pg.wait_for_timeout(500)
        check('Just this workout saves and leaves the plan alone', await ev("!S.active") and await ev(PLAN) == plan1)
        await ev("closeSheet()")
        # After each change
        await ev(START); await ev("commit(x => { x.meta.settings.planAsk = 'each'; }, 'meta')"); await pg.wait_for_timeout(200)
        await ev("addSet(S.active.items[1])" if await ev("typeof addSet === 'function'") else "S.active.items[1].sets.push({ ...S.active.items[1].sets[0], id: uid('t'), w: '', r: '', c: 0 }); touch()"); await pg.wait_for_timeout(1200)
        check('"After each change" asks right after an added set', await pg.locator('#pc-plan').count() == 1 and 'instead of' in await pg.inner_text('#plan-chg-list'))
        await pg.click('#pc-today'); await pg.wait_for_timeout(1200)
        check('...and doesn’t ask again about a change you kept for today', await pg.locator('#pc-plan').count() == 0)
        await ev("S.active.items[0].sets.pop(); touch()"); await pg.wait_for_timeout(1200)
        check('...a deleted set is asked about too', await pg.locator('#pc-plan').count() == 1)
        # Never, set from the sheet itself
        await pg.locator('#pc-mode button', has_text='Never').click(); await pg.wait_for_timeout(200)
        check('the question itself can turn asking off', await ev("planAsk()") == 'never' and 'stay in the workout' in await pg.inner_text('.sheet'))
        await pg.click('#pc-today'); await pg.wait_for_timeout(300)
        await ev("S.active.items[1].sets.pop(); touch()"); await pg.wait_for_timeout(1200)
        check('Never: nothing is asked', await pg.locator('#pc-plan').count() == 0)
        await ev(LOGALL); await ev("openSheet({ type: 'finish' })"); await pg.wait_for_timeout(300); await pg.click('#finish-save'); await pg.wait_for_timeout(500)
        check('...and Save workout just saves', await ev("!S.active") and await ev(PLAN) == plan1)
        await ev("closeSheet(); UI.setTab('profile'); UI.setView({ type: 'advanced' })"); await pg.wait_for_timeout(300)
        check('More training settings has the choice', await pg.locator('#set-planAsk button').count() == 3)
        check('no page errors', not errs, errs[:2])
        await b.close()
asyncio.run(main()); srv.kill()
print(f'{sum(results)}/{len(results)} passed')
