"""Optional local end-to-end checks with Chrome and Playwright."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from gradebook import document

with TemporaryDirectory() as temp, sync_playwright() as pw:
    page=Path(temp)/"practice.html"
    page.write_text(document(),encoding="utf-8")
    b=pw.chromium.launch(channel='chrome',headless=True)
    t=b.new_page()
    t.set_default_timeout(2000)
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.on('request',lambda req:errors.append(req.url) if req.url.startswith('http') else None)
    for w in (390,1280):
        t.set_viewport_size({'width':w,'height':840})
        t.goto(page.as_uri())
        orig=t.inner_text('#book')
        assert t.locator('#book tr').count()==6
        t.click('#cancel')
        assert t.is_disabled('#apply') and t.inner_text('#book')==orig
        t.click('#reset')
        t.click('#apply')
        assert '75.25' in t.inner_text('#book') and t.is_disabled('#apply')
        t.click('#undo')
        assert t.inner_text('#book')==orig and t.is_disabled('#undo')
        for k in ('Duplicate','Locked','Occupied','Interrupted','Lost write'):
            t.select_option('#choice',k)
            if k in ('Interrupted','Lost write'):
                t.click('#apply')
                assert '0 changed' in t.inner_text('#notice')
            assert t.is_disabled('#apply') and t.is_disabled('#undo')
            assert t.inner_text('#book')==orig
            assert t.evaluate('document.body.scrollWidth<=innerWidth')
        print(w,'six scenarios passed')
    assert not errors,errors
    b.close()
