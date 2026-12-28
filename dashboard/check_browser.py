"""Run against an isolated migrated service with a worker and registered network."""
import json
import re
import os
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = 'http://127.0.0.1:3000'
OUT = Path(os.getenv('CAPTURE_DIR', '.'))
REFERENCE = json.loads((ROOT/'docs/evidence/16-pairs.json').read_bytes())['pairs'][1]


def connect(page, role):
    page.goto(URL)
    page.get_by_label('Access token').fill(os.environ[role+'_TOKEN'])
    page.get_by_label('Access token').press('Enter')


def button(page, name):
    return page.get_by_role('button', name=name, exact=True)


def verify(browser):
    errors = []
    page = browser.new_page(viewport={'width':1440, 'height':960})
    page.on('pageerror', lambda e:errors.append(str(e)))
    connect(page,'OPERATOR')
    expect(page.locator('header .status')).to_have_text(re.compile('Completed|Empty'), timeout=12000)
    page.locator('.hit').nth(3).focus()
    page.keyboard.press('Enter')
    expect(page.locator('.sub')).to_contain_text('1408524841#1_3')
    button(page,'New pair').click()
    button(page,'Select tested lane 0').click()
    page.get_by_label('Demand seed').select_option('280')
    button(page,'Launch paired run').click()
    expect(page.locator('header .status')).to_have_text('Processing',timeout=12000)
    expect(page.locator('header .status')).to_have_text('Completed',timeout=60000)
    expect(page.locator('.sub')).to_contain_text('1408524841#1_0')
    with page.expect_download() as download:
        button(page,'Export JSON').click()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'result.json'
        download.value.save_as(path)
        actual = json.loads(path.read_bytes())
        for key in ('baseline','closure'):
            assert actual[key]['body']['result']==REFERENCE[key], key
            assert all(frame['tick']==20*i for i,frame in enumerate(actual[key]['frames'],1))
        assert actual['delta']==REFERENCE['delta']
    print('PASS keyboard lane selection, launch, both ledgers and comparison export',flush=True)
    button(page,'Play comparison').click()
    expect(page.locator('.transport b')).not_to_have_text('00:35')
    button(page,'Pause playback').click()
    slider=page.get_by_label('Review second')
    slider.focus()
    slider.press('Home')
    expect(page.locator('.transport b')).to_have_text('00:06')
    for _ in range(8):
        slider.press('PageUp')
    button(page,'Layers').click()
    button(page,'Vehicles').click()
    expect(button(page,'Vehicles')).to_have_attribute('aria-pressed','false')
    button(page,'Vehicles').click()
    button(page,'Layers').click()
    button(page,'Urban Planning').click()
    button(page,'Save view').click()
    expect(page.get_by_role('dialog')).to_contain_text('Overhead view saved')
    page.keyboard.press('Escape')
    button(page,'Lane closed').click()
    page.mouse.move(2,2)
    page.wait_for_timeout(350)
    page.screenshot(path=OUT/'URBANX-Step-22.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_timeout(350)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.screenshot(path=OUT/'URBANX-Step-22-Mobile.png',full_page=True)
    assert not errors,errors
    print('PASS playback, layer controls, planning view, narrow screen',flush=True)
    page.close()


def resilience(browser):
    page=browser.new_page()
    page.clock.install()
    pending = []
    page.route('**/api/pairs',lambda route:pending.append(route))

    connect(page,'VIEWER')
    expect(page.locator('header .status')).to_have_text('Loading')
    page.wait_for_timeout(200)
    pending[0].fulfill(json=[])
    expect(page.locator('header .status')).to_have_text('Empty')
    expect(button(page,'Export JSON')).to_be_disabled()
    page.unroute('**/api/pairs')
    page.clock.fast_forward(16000)
    expect(page.locator('header .status')).to_have_text('Completed')
    button(page,'New pair').click()
    button(page,'Launch paired run').click()
    expect(page.get_by_role('dialog')).to_contain_text('permissions')
    page.keyboard.press('Escape')
    page.route('**/api/pairs',lambda route:route.fulfill(status=503,json={}))
    page.clock.fast_forward(16000)
    expect(page.locator('header .status')).to_have_text('Reconnecting')
    page.clock.fast_forward(16000)
    expect(page.locator('header .status')).to_have_text('Stale')
    expect(button(page,'Export JSON')).to_be_disabled()
    page.unroute('**/api/pairs')
    button(page,'Retry').click()
    expect(page.locator('header .status')).to_have_text('Completed')
    def failed(route):
        data = route.fetch().json()
        data['closure']['state'] = 'failed'
        data['closure']['body']['result'] = None
        data['closure']['frames'] = []
        route.fulfill(json=data)
    page.route('**/api/pairs/*',failed)
    page.clock.fast_forward(16000)
    expect(page.locator('header .status')).to_have_text('Incomplete')
    expect(button(page,'Export JSON')).to_be_disabled()
    page.close()
    print('PASS loading, failed arm, empty, viewer denial, failed refresh, stale and reconnect',flush=True)


if __name__=='__main__':
    with sync_playwright() as p:
        chromium = p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        verify(chromium)
        resilience(chromium)
        chromium.close()
