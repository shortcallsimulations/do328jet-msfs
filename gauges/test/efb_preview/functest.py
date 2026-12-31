# DO328 EFB preview functional test: drives the UI with mouse events in Chromium and checks the SimVar / DataStorage writes
import os, re, sys, time, json
sys.argv = [sys.argv[0], '/tmp/claude-0/efbshots_ft', 'x|']
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shoot.py')).read().split("SCENES =")[0])
from playwright.sync_api import sync_playwright
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 744, 'height': 1133}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{port}/preview/index.html?sb=154032'); pg.wait_for_function('window.__ready === true'); time.sleep(0.5)
    def tap(sel, i=0, text=None):
        el = pg.locator(sel, has_text=re.compile('^' + re.escape(text))) .first if text else pg.locator(sel).nth(i)
        bb = el.bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); time.sleep(0.45)
    app = lambda name: tap('.grid .icon', text=name)                 # v1.85: apps / rows by their label (the home grid grew since v0.x)
    side = lambda name: tap('.appv.on .side .row.tap', text=name)
    # SimBrief: open app, fetch (fixture), send to FMS, load into W&B -> open W&B
    app('SimBrief'); tap('.appv.on .nav-r .nav-btn'); time.sleep(0.8)
    res['ofp'] = pg.evaluate('__do328Efb.state.ofp && __do328Efb.state.ofp.sum.origin.icao')
    tap('.appv.on .actions .btn', 0)
    res['uplink'] = pg.evaluate("GetStoredData('DO328_EFB_UPLINK').split('|')[1].length > 100")
    tap('.appv.on .actions .btn', 1); tap('.al-btn.bold')
    res['wb_open'] = pg.evaluate("__do328Efb.shell.isOpen('wb')")
    res['pax'] = pg.evaluate('__do328Efb.state.load.seats.filter(x=>x).length')
    tap('.appv.on .seat:not(.crew)', 0)                        # toggle L01
    res['pax_after_tap'] = pg.evaluate('__do328Efb.state.load.seats.filter(x=>x).length')
    tap('.appv.on .st-b', 1)                                    # passengers +
    res['pax_after_plus'] = pg.evaluate('__do328Efb.state.load.seats.filter(x=>x).length')
    tap('.appv.on .nav-r .nav-btn'); tap('.al-btn.bold')       # Apply -> confirm
    res['station4'] = pg.evaluate("SimVar.GetSimVarValue('PAYLOAD STATION WEIGHT:4')")
    res['station8'] = pg.evaluate("SimVar.GetSimVarValue('PAYLOAD STATION WEIGHT:8')")
    res['fuelL_gal'] = pg.evaluate("Math.round(SimVar.GetSimVarValue('FUEL TANK LEFT MAIN QUANTITY'))")
    pg.screenshot(path='/tmp/claude-0/efbshots_ft/after_apply.png')
    # home indicator -> home; settings -> units kg
    tap('.hind'); res['home'] = pg.evaluate('!document.querySelector(".appv.on")')
    app('Settings'); side('Weight & Balance'); tap('.appv.on .detail .seg-i', 1)
    res['units'] = pg.evaluate('__do328Efb.state.units')
    pg.screenshot(path='/tmp/claude-0/efbshots_ft/settings_wb.png')
    # keyboard: type into the SimBrief prompt
    side('SimBrief'); tap('.appv.on .detail .row.tap', 0)
    for k in ['t', 'e', 's', 't']: pg.locator('.kb-k', has_text=k).first.click(); time.sleep(0.1)
    tap('.sheet .nav-btn.bold'); res['sbid'] = pg.evaluate("GetStoredData('DO328_SIMBRIEF_ID')")
    # systems app tab switch
    tap('.hind'); app('328 Systems'); tap('.appv.on .tab', 4)
    res['sys_tab'] = pg.evaluate('document.querySelector(".appv.on .tab.on").textContent')
    pg.screenshot(path='/tmp/claude-0/efbshots_ft/sys_fuel.png')
    b.close()
print(json.dumps(res)); print('errors:', errs[:5])
# v1.85: checks (was print-only)
C = [(res['ofp'] == 'EKCH', 'SimBrief fixture loaded (EKCH)'), (res['uplink'], 'flight plan uplinked to the FMS'), (res['wb_open'], 'Load into W&B opens W&B'),
     (res['pax_after_tap'] == res['pax'] - 1, 'tapping seat L01 empties it'), (res['pax_after_plus'] == res['pax_after_tap'] + 1, 'passengers + adds one'),
     (res['station4'] > 0 and res['station8'] > 0 and res['fuelL_gal'] > 0, 'Apply writes the payload stations and the fuel'),
     (res['home'], 'home indicator goes home'), (res['units'] == 'kg', 'Settings > W&B units kg'), (str(res['sbid']).endswith('test'), 'keyboard types into the SimBrief ID'),
     (res['sys_tab'] == 'FUEL', '328 Systems tab switch'), (not errs, 'no page errors')]
for ok, m in C: print(('ok   ' if ok else 'FAIL ') + m)
print('ALL PASS' if all(ok for ok, _ in C) else '%d FAIL' % sum(1 for ok, _ in C if not ok))
