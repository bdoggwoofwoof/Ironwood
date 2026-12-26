"""Plate calculator: total minus the bar, split per side, from the round button during a workout (Dec 26)."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
PORT = 8843
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', 'dist'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
results = []; SHOT = os.environ.get('SHOT')
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (' - ' + str(detail) if detail != '' and not ok else ''))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("try{localStorage.setItem('liftbook.tourDone','1');localStorage.setItem('liftbook.setupOffered','1');localStorage.setItem('liftbook.bgOffered','1')}catch(e){}")
        await pg.goto(f'http://localhost:{PORT}/'); await pg.wait_for_timeout(1200); ev = pg.evaluate
        async def shot(n):
            if SHOT: await pg.screenshot(path=f'{SHOT}/{n}.png')
        check('no button before a workout', await pg.locator('#plate-fab').count() == 0)
        await ev("""(() => { S.meta.settings.unit = 'lb'; S.meta.settings.bar = 45; startWorkout(null, null);
          for (const [ex, w] of [['b-bench-press', '225'], ['b-back-squat', '315'], ['b-leg-press', '360']]) { const it = makeSlot({ ex, sets: 3, reps: '5-8' }); it.sets.forEach(s => { s.gw = w; s.gr = '5'; }); S.active.items.push(it); } touch(); })()""")
        await pg.wait_for_timeout(300)
        names = await ev("S.active.items.map(i => exName(i.ex) + '/' + exKind(i.ex))"); check('test lifts exist', not any('Unknown' in n for n in names), names)
        f = await pg.locator('#plate-fab').bounding_box(); t = await pg.locator('.tabs').bounding_box()
        check('round button at the bottom right, above the tabs', f['x'] + f['width'] > 360 and f['y'] + f['height'] < t['y'] and f['width'] == f['height'] >= 44, f)
        await shot('workout')
        check('readout counts plates', await pg.inner_text('.plates >> nth=0') == 'Per side: 2×45', await pg.inner_text('.plates >> nth=0'))
        # a workout already in progress survives an app update (reload)
        await pg.wait_for_timeout(900); await pg.reload(); await pg.wait_for_timeout(1200)
        check('a workout in progress gets the button after a reload', await ev("S.active && S.active.items.length") == 3 and await pg.locator('#plate-fab').count() == 1)
        await pg.click('#plate-fab'); await pg.wait_for_timeout(350)
        check('starts on the current lift and weight', await pg.input_value('#pc-w') == '225')
        check('225 lb = 90 each side, 2 × 45', await pg.inner_text('#pc-side') == '90 lb' and (await pg.inner_text('#pc-list')).strip() == '2 × 45', await pg.inner_text('#pc-res'))
        check('shows the bar taken off', '225 − 45 bar = 180' in await pg.inner_text('#pc-math'))
        await pg.fill('#pc-w', '190'); await pg.wait_for_timeout(100)
        check('190 = 45, 25, 2.5', ' '.join((await pg.inner_text('#pc-list')).split()) == '1 × 45 1 × 25 1 × 2.5', await pg.inner_text('#pc-list')); await shot('sheet')
        await pg.fill('#pc-w', '192'); await pg.wait_for_timeout(100)
        check('a weight the plates can’t make offers the nearest two', '190' in await pg.inner_text('#pc-res .chip >> nth=0') and '195' in await pg.inner_text('#pc-res .chip >> nth=1'), await pg.inner_text('#pc-res')); await shot('near')
        await pg.fill('#pc-w', '30'); await pg.wait_for_timeout(100); check('lighter than the bar says so', 'Lighter than the bar' in await pg.inner_text('#pc-res'))
        await pg.fill('#pc-w', '45'); await pg.wait_for_timeout(100); check('empty bar', 'Empty bar' in await pg.inner_text('#pc-res'))
        await pg.fill('#pc-w', '185'); await pg.click('#pc-bar-35'); await pg.wait_for_timeout(150)
        check('another bar', await pg.inner_text('#pc-side') == '75 lb')
        await pg.click('#pc-bar-45'); await pg.wait_for_timeout(100); await pg.click('#pc-use'); await pg.wait_for_timeout(400)
        check('puts the weight in the next set', await ev("S.active.items[0].sets[0].w") == '185' and await pg.locator('.sheet').count() == 0)
        await pg.click('.plates >> nth=1'); await pg.wait_for_timeout(350); check('the Per side line opens it on that lift', await pg.input_value('#pc-w') == '315')
        await pg.click('.meas-det summary'); await pg.click('#pc-p-45'); await pg.wait_for_timeout(150)
        check('plates your gym has: no 45s', '45' not in await pg.inner_text('#pc-list'), await pg.inner_text('#pc-list')); await pg.click('#pc-p-45')
        await pg.click('.sheet .seg button >> nth=1'); await pg.wait_for_timeout(150)
        check('kg uses a 20 kg bar', '20 bar' in await pg.inner_text('#pc-math'), await pg.inner_text('#pc-math'))
        await ev("closeSheet()"); await pg.wait_for_timeout(200)
        await ev("openSheet({ type: 'plates', itId: S.active.items[2].id })"); await pg.wait_for_timeout(300)
        check('a leg press has no bar', await pg.inner_text('#pc-side') == '180 lb', await pg.inner_text('#pc-res')); await ev("closeSheet()")
        r = await ev("""(() => { const bad = []; for (const u of ['lb', 'kg']) for (let s = 0.25; s < 320; s += 0.25) { const l = plateList(u), r = splitSide(s, l); const sum = r.load.reduce((a, [p, n]) => a + p * n, 0);
          if (Math.abs(sum - r.below) > 1e-6 || r.below > s + 1e-6 || (r.exact && Math.abs(sum - s) > 1e-6) || (r.above != null && r.above < s - 1e-6)) bad.push([u, s, r]); } return bad.slice(0, 3); })()""")
        check('plates always add up', not r, r)
        check('30 a side from 25s and 10s only', await ev("JSON.stringify(splitSide(30, [25, 10]).load)") == '[[10,3]]')
        await ev("S.rest = { kind: 'set', until: Date.now() + 90000, total: 90, beeped: {} }; S.rerender()"); await pg.wait_for_selector('.restbar'); await pg.wait_for_timeout(300)
        f = await pg.locator('#plate-fab').bounding_box(); rb = await pg.locator('.restbar').bounding_box()
        check('sits above the rest timer', rb and f['y'] + f['height'] <= rb['y'], [f, rb]); await shot('rest')
        await ev("UI.setTab('meals')"); await pg.wait_for_timeout(200); check('only on the workout screen', await pg.locator('#plate-fab').count() == 0)
        if SHOT:
            await ev("UI.setTab('train'); document.documentElement.dataset.theme='light'; openSheet({ type: 'plates', w: 407.5 })"); await pg.wait_for_timeout(500); await shot('light')
        check('no page errors', not errs, errs[:3]); await b.close()
try: asyncio.run(main())
finally: srv.terminate()
print(f'{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)
