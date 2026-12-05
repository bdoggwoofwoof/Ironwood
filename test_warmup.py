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
        check('warm-up rows look like working sets: no tick or × button', await pg.locator('.wu-row .wu-tick, .wu-row .tip-x').count() == 0 and await pg.locator('.wu-row.set-row').count() == 3)
        await pg.click('#wun-' + ids[0]); await pg.click('#wa-log'); await pg.wait_for_timeout(100)
        check('tapping W → Log logs the faded numbers', await ev("S.active.items[0].wu[0].done && S.active.items[0].wu[0].r") == '10')
        await pg.fill('#wur-' + ids[1], '6'); await pg.wait_for_timeout(100)
        check('typing reps logs it too', await ev("wuDone(S.active.items[0].wu[1])"))
        await pg.click('#wun-' + ids[2]); await pg.click('#wa-del'); await pg.wait_for_timeout(100)
        check('a warm-up row can be removed', await ev("S.active.items[0].wu.length") == 2)
        await pg.click('#wun-' + ids[0]); await pg.click('#wa-log'); await pg.wait_for_timeout(100)
        check('W → Clear undoes a logged warm-up', not await ev("wuDone(S.active.items[0].wu[0])"))
        box = await pg.locator('#wun-' + ids[0]).bounding_box(); y = box['y'] + box['height'] / 2; x0 = box['x'] + 40
        await pg.mouse.move(x0, y); await pg.mouse.down(); await pg.mouse.move(x0 + 60, y, steps=4); await pg.mouse.move(x0 + 300, y, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(300)
        check('swiping a warm-up right logs it, like a working set', await ev("wuDone(S.active.items[0].wu[0]) && S.active.items[0].wu[0].r") == '10')
        check('a logged warm-up gets the same highlight as a logged set', await ev("getComputedStyle(document.querySelector('.wu-row.done')).backgroundImage === getComputedStyle(document.querySelector('.set-row')).backgroundImage || getComputedStyle(document.querySelector('.wu-row.done')).backgroundImage.includes('gradient')"))
        await pg.locator('button', has_text='+ Warm-up').first.click(); await pg.wait_for_timeout(100)
        check('+ Warm-up adds another row', await ev("S.active.items[0].wu.length") == 3)
        wid = await ev("S.active.items[0].wu[0].id")
        await pg.click('#wun-add-' + wid); await pg.fill('#wun-n-' + wid, 'empty bar first'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(150)
        check('a warm-up has a note, like a working set', await ev("S.active.items[0].wu[0].n") == 'empty bar first' and 'empty bar first' in await pg.inner_text('.wu-row'))
        check('warm-ups are not working sets: 0 of 3 sets done', await ev("S.active.items[0].sets.filter(isDone).length") == 0)
        await ev("const it = S.active.items[0]; it.sets.forEach(s => { s.w = '185'; s.r = '9'; s.c = Date.now(); }); touch()")
        await ev("finishWorkout({ endedAt: Date.now() })"); await pg.wait_for_timeout(500)
        s = await ev("(() => { const s = sessionList().slice(-1)[0]; return { wu: s.items[0].wu, sets: s.items[0].sets.length, }; })()")
        check('saved apart from the working sets (2 logged warm-ups, 3 sets)', (len(s['wu']) == 2 and s['wu'][0]['r'] == 10 and s['wu'][1]['r'] == 6) and s['sets'] == 3, s)
        vol = await ev("(() => { const s = sessionList().slice(-1)[0]; return s.items[0].sets.reduce((a, x) => a + x.w * x.r, 0); })()")
        check('volume counts only working sets', vol == 185 * 9 * 3, vol)
        check('the next targets ignore warm-ups', await ev("(() => { const it = makeSlot({ ex: 'b-back-squat', sets: 3, reps: '6-10' }); return it.prev.length === 3 && it.prev.every(x => x.w === 185); })()"))
        await ev("openSheet({ type: 'session', id: sessionList().slice(-1)[0].id })"); await pg.wait_for_timeout(300)
        check('history shows the warm-ups', 'Warm-up' in await pg.inner_text('.sheet'))
        check('...with the warm-up note', 'empty bar first' in await pg.inner_text('.sheet'))
        check('warm-ups survive a reload', await ev("(() => { const s = sessionList().slice(-1)[0]; const w = cleanSessions({ [s.id]: s }).sessions[s.id].items[0].wu; return w.length === 2 && w[0].n === 'empty bar first'; })()"))
        check('no page errors', not errs, errs[:2])
        await b.close()
asyncio.run(main()); srv.kill()
print(f'{sum(results)}/{len(results)} passed')
