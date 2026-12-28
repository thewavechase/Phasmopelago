"""Optional real Chromium regression (requires playwright + Chromium).
Run with python -m tests.journal_browser; no hosted room is contacted.
"""
import asyncio
import os
import shutil
import tempfile
from pathlib import Path
from scripts.standalone_import import load_pure_module

J=load_pure_module('journal.session')
S=load_pure_module('journal.server')

async def main():
    from playwright.async_api import async_playwright, expect
    journal=J.Journal()
    await journal.demo()
    with tempfile.TemporaryDirectory() as td:
        server,url=S.start_http(journal,asyncio.get_running_loop(),preferences_path=Path(td)/'preferences.json')
        try:
            async with async_playwright() as p:
                browser=await p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
                context=await browser.new_context(viewport={'width':1600,'height':1000})
                page=await context.new_page()
                errors=[]
                context.on('page',lambda new:new.on('pageerror',lambda e:errors.append(str(e))))
                page.on('pageerror',lambda e:errors.append(str(e)))
                await page.goto(url)
                await expect(page.get_by_role('heading',name='Investigation Journal')).to_be_visible()
                await expect(page.locator('#truck-summary')).to_contain_text('Souls')
                await expect(page.locator('.truck-image')).to_be_visible()
                assert await page.locator('.truck-image').evaluate('(img) => img.complete && img.naturalWidth > 0')
                await expect(page.locator('.truck-item').first).to_be_visible()
                old_truck=(await page.locator('.truck-image').bounding_box())['width']
                # Dock width resize changes the actual rendered grid, not merely a JS variable.
                dock=page.locator('#truck-inventory')
                old=(await dock.bounding_box())['width']
                handle=page.locator('[data-resize=truck]')
                main_width=(await page.locator('#main-content').bounding_box())['width']
                await handle.focus()
                for _ in range(3):await page.keyboard.press('ArrowRight')
                await asyncio.sleep(.5)
                assert (await dock.bounding_box())['width']>old+40
                assert (await page.locator('.truck-image').bounding_box())['width']>old_truck+40
                assert (await page.locator('#main-content').bounding_box())['width']<main_width-40
                assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                await expect(page.locator('#truck-hint-summary')).to_be_visible()
                assert await page.locator('.map-tile').count()==len(journal.snapshot()['maps'])
                assert await page.locator('.map-list').evaluate('(el)=>el.scrollHeight<=el.clientHeight+1')
                assert await page.locator('[data-list=ghosts]').evaluate('(el)=>el.scrollHeight<=el.clientHeight+1')
                center=page.locator('[data-resize=activity]')
                before=(await page.locator('#main-content').bounding_box())['width']
                await center.focus()
                await page.keyboard.press('ArrowRight')
                await asyncio.sleep(.2)
                assert (await page.locator('#main-content').bounding_box())['width']>=before+15
                await page.keyboard.press('ArrowLeft')
                await page.locator('.nav[data-page=settings]').click()
                await page.locator('#pref-activity_black').check()
                await expect(page.locator('#activity-dock')).to_have_css('background-color','rgb(0, 0, 0)')
                await page.locator('[data-action=log-font-up]').click()
                await expect(page.locator('.activity-row').first).to_have_css('font-size','16px')
                await page.locator('[data-action=reset-layout]').click()
                await expect(page.locator('#pref-activity_black')).to_be_checked()
                await page.locator('.nav[data-page=journal]').click()
                for width in (1280,1000,800,1600):
                    await page.set_viewport_size({'width':width,'height':1000})
                    await expect(page.locator('#truck-inventory')).to_be_visible()
                    await expect(page.locator('#activity-dock')).to_be_visible()
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                assert await page.locator('.discoveries-grid').evaluate('(e)=>e.children[1].getBoundingClientRect().left>e.children[0].getBoundingClientRect().left')
                await page.locator('#truck-inventory [data-action=remaining]').click()
                remaining=page.locator('#remaining-panel')
                await expect(remaining).to_be_visible()
                await expect(remaining).to_contain_text('Locked difficulties')
                assert await page.evaluate('page')=='journal'
                # Real demo hint and actual activity message, no inventory mutation.
                count_before=journal.phasmo_counts().copy()
                hint=remaining.locator('[data-hint]').first
                name=await hint.get_attribute('data-hint')
                await hint.click()
                await expect(page.locator('#confirmation')).to_be_visible()
                await page.locator('#confirmation button[value=cancel]').click()
                assert journal.phasmo_counts()==count_before
                await hint.click()
                await page.locator('#confirm-accept').click()
                await expect(page.locator('#activity-body')).to_contain_text('Practice hint: '+name)
                assert journal.phasmo_counts()==count_before
                await expect(page.locator('#activity-body .activity-row').last).to_contain_text('Practice hint')
                await remaining.locator('[data-action=close-remaining]').click()
                # Open separate truck and log windows, each authenticated to the same session.
                async with page.expect_popup() as pi:
                    await page.locator('[data-action="pop:truck"]').click()
                truck=await pi.value
                await expect(truck.locator('#truck-inventory')).to_be_visible()
                await expect(truck.locator('#main-content')).to_be_hidden()
                await expect(page.locator('#truck-inventory')).to_be_hidden()
                await truck.locator('#truck-inventory [data-action=remaining]').click()
                await expect(truck.locator('#remaining-panel')).to_be_visible()
                await expect(truck.locator('#remaining-panel')).to_contain_text('Locked difficulties')
                await truck.locator('[data-action=close-remaining]').click()
                async with page.expect_popup() as pi:
                    await page.locator('[data-action="pop:activity"]').click()
                log=await pi.value
                await expect(log.locator('#activity-dock')).to_be_visible()
                await expect(page.locator('#activity-dock')).to_be_hidden()
                async with page.expect_popup() as pi:
                    await page.locator('[data-action="pop:journal"]').click()
                popped_journal=await pi.value
                await expect(popped_journal.get_by_role('heading',name='Investigation Journal')).to_be_visible()
                await expect(page.get_by_role('heading',name='Journal is popped out')).to_be_visible()
                # Change the simulated test backend directly; the released UI has no demo controls.
                await journal.reroll_demo('maps')
                await expect(truck.locator('#truck-summary')).not_to_contain_text('Souls')
                await expect(popped_journal.locator('.victory-check')).to_be_visible()
                await expect(log.locator('#activity-body')).to_contain_text('Demo room loaded')
                await page.locator('[data-action="dock:journal"]').click()
                await expect(page.get_by_role('heading',name='Investigation Journal')).to_be_visible()
                assert popped_journal.is_closed()
                await truck.close()
                await expect(page.locator('#truck-inventory')).to_be_visible()
                await log.close()
                await expect(page.locator('#activity-dock')).to_be_visible()
                # Shop image dimensions, balances and hidden descriptions.
                await page.locator('.section-nav [data-action=open-shop]').click()
                await page.get_by_role('button',name='Go back to Journal').click()
                await expect(page.get_by_role('heading',name='Investigation Journal')).to_be_visible()
                await page.locator('.section-nav [data-action=open-shop]').click()
                await expect(page.locator('.shop-wallet .wallet-coin')).to_be_visible()
                await expect(page.locator('.price-coin').first).to_be_visible()
                assert set(await page.locator('.offer-icon').evaluate_all('(els)=>els.map(e=>e.getBoundingClientRect().width)'))=={78}
                assert 'Recipient: You' not in await page.locator('#page').inner_text()
                assert 'Always open' not in await page.locator('#page').inner_text()
                await page.locator('.nav[data-page=settings]').click()
                slider=page.locator('#truck-icon-size')
                await slider.fill('56')
                await slider.dispatch_event('change')
                await expect(page.locator('#truck-icon-size-value')).to_have_text('56 px')
                await expect(page.locator('#workspace')).to_have_css('--truck-icon-size','56px')
                await page.locator('#pref-dark_mode').check()
                await expect(page.locator('body')).to_have_class('dark-mode')
                await page.locator('.nav[data-page=journal]').click()
                shot_dir=os.environ.get('JOURNAL_TEST_SCREENSHOTS')
                if shot_dir:
                    await page.screenshot(path=str(Path(shot_dir)/'journal-dark.png'),full_page=False)
                await page.locator('.nav[data-page=settings]').click()
                await page.locator('#pref-dark_mode').uncheck()
                await expect(page.locator('body')).not_to_have_class('dark-mode')
                await page.locator('.nav[data-page=journal]').click()
                if shot_dir:
                    await page.screenshot(path=str(Path(shot_dir)/'journal-light.png'),full_page=False)
                await page.locator('.nav[data-page=yaml]').click()
                await page.locator('#yaml-name').fill('ChaseTest')
                await expect(page.locator('#yaml-validation')).to_contain_text('Saved locally')
                await page.reload()
                await page.locator('.nav[data-page=yaml]').click()
                await expect(page.locator('#yaml-name')).to_have_value('ChaseTest')
                await page.locator('.nav[data-page=journal]').click()
                await page.set_viewport_size({'width':390,'height':844})
                await expect(page.locator('#truck-inventory')).to_be_visible()
                await page.locator('#truck-inventory [data-action=remaining]').click()
                await expect(page.locator('#remaining-panel')).to_be_visible()
                assert (await page.locator('#remaining-panel').bounding_box())['x']>=0
                assert not errors,errors
                await browser.close()
        finally:
            await journal.disconnect()
            await asyncio.to_thread(server.shutdown)
            server.server_close()
    print('PASS: real Chromium resize, pop-outs, shared session, live preference updates, hints, goals, shop art, dark mode and mobile anchored inventory.')

if __name__=='__main__':asyncio.run(main())
