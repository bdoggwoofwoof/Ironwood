"""Warm-up sets you log (Nov 30, Newt): W rows above the working sets, added from + Warm-up or the suggestion, saved apart
from the working sets so they never count toward volume, PRs or next-weight targets, and shown in history."""
import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
PORT = 8859
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', 'dist'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (' - ' + str(detail) if detail else ''))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 844})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("try{localStorage.setItem('liftbook.tourDone','1');localStorage.setItem('liftbook.setupOffered','1');localStorage.setItem('liftbook.bgOffered','1')}catch(e){}")
        await pg.goto(f'http://localhost:{PORT}/'); await pg.wait_for_timeout(1000)
        ev = pg.evaluate
        # Last time: squat 185 × 8 so the plan has a working weight
        await ev("""commit(st => { const t = Date.now() - 3 * 864e5; st.sessions.h = { id: 'h', name: 'W', startedAt: t, endedAt: t + 3e6, items: [{ id: 'i', ex: 'b-back-squat', sets: [{ w: 185, r: 8 }, { w: 185, r: 8 }, { w: 185, r: 8 }] }] }; }, 'sessions')""")
        await ev("startWorkout(null, null); S.active.items.push(makeSlot({ ex: 'b-back-squat', sets: 3, reps: '6-10' })); touch(); UI.setTab('train'); S.rerender()"); await pg.wait_for_timeout(400)
        it = await ev("S.active.items[0].id")
        check('the suggestion offers Add these as warm-up sets', await pg.locator('#warm-add-' + it).count() == 1)
        await pg.click('#warm-add-' + it); await pg.wait_for_timeout(200)
        rows = await ev("S.active.items[0].wu.map(x => [x.gw, x.gr])")
        check('it adds the suggested warm-ups as W rows (about 40/60/80%)', len(rows) == 3 and [r[1] for r in rows] == ['10', '5', '3'] and float(rows[2][0]) < 185, rows)
        check('W rows show above the working sets', await pg.locator('.wu-row').count() == 3 and await pg.locator('.wu-lbl').first.inner_text() == 'W')
        check('the suggestion line goes away once added', await pg.locator('#warm-' + it).count() == 0)
        ids = await ev("S.active.items[0].wu.map(x => x.id)")
        await pg.click('#wut-' + ids[0]); await pg.wait_for_timeout(100)
        check('the tick logs the faded numbers', await ev("S.active.items[0].wu[0].done && S.active.items[0].wu[0].r") == '10')
        await pg.fill('#wur-' + ids[1], '6'); await pg.wait_for_timeout(100)
        check('typing reps logs it too', await ev("wuDone(S.active.items[0].wu[1])"))
        await pg.click(f"button[aria-label='Remove warm-up 3']"); await pg.wait_for_timeout(100)
        check('a warm-up row can be removed', await ev("S.active.items[0].wu.length") == 2)
        await pg.locator('button', has_text='+ Warm-up').first.click(); await pg.wait_for_timeout(100)
        check('+ Warm-up adds another row', await ev("S.active.items[0].wu.length") == 3)
        check('warm-ups are not working sets: 0 of 3 sets done', await ev("S.active.items[0].sets.filter(isDone).length") == 0)
        await ev("const it = S.active.items[0]; it.sets.forEach(s => { s.w = '185'; s.r = '9'; s.c = Date.now(); }); touch()")
        await ev("finishWorkout({ endedAt: Date.now() })"); await pg.wait_for_timeout(500)
        s = await ev("(() => { const s = sessionList().slice(-1)[0]; return { wu: s.items[0].wu, sets: s.items[0].sets.length, }; })()")
        check('saved apart from the working sets (2 logged warm-ups, 3 sets)', s['wu'] == [{'w': 75, 'r': 10}, {'w': 115, 'r': 6}] or (len(s['wu']) == 2 and s['wu'][0]['r'] == 10 and s['wu'][1]['r'] == 6) and s['sets'] == 3, s)
        vol = await ev("(() => { const s = sessionList().slice(-1)[0]; return s.items[0].sets.reduce((a, x) => a + x.w * x.r, 0); })()")
        check('volume counts only working sets', vol == 185 * 9 * 3, vol)
        check('the next targets ignore warm-ups', await ev("(() => { const it = makeSlot({ ex: 'b-back-squat', sets: 3, reps: '6-10' }); return it.prev.length === 3 && it.prev.every(x => x.w === 185); })()"))
        await ev("openSheet({ type: 'session', id: sessionList().slice(-1)[0].id })"); await pg.wait_for_timeout(300)
        check('history shows the warm-ups', 'Warm-up' in await pg.inner_text('.sheet'))
        check('warm-ups survive a reload', await ev("(() => { const s = sessionList().slice(-1)[0]; return cleanSessions({ [s.id]: s }).sessions[s.id].items[0].wu.length; })()") == 2)
        check('no page errors', not errs, errs[:2])
        await b.close()
asyncio.run(main()); srv.kill()
print(f'{sum(results)}/{len(results)} passed')
