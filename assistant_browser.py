"""Run a visible, isolated application session for the jobs selected in CareerDesk."""
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import engine as e
import materials as m
import screening

HOSTS={"lever":{"jobs.lever.co"},"greenhouse":{"boards.greenhouse.io","job-boards.greenhouse.io"},"ashby":{"jobs.ashbyhq.com"}}
RECEIPT=re.compile(r"thank you for applying|thanks for applying|your application (?:has been|was) (?:successfully )?(?:submitted|received)|application submitted successfully|we.ve received your application",re.I)

def supported(j):
    if "/" not in j["source"]: return False
    ats,slug=j["source"].split("/",1)
    u=urlsplit(e.validate(j["url"]))
    if u.hostname not in HOSTS.get(ats,set()): return False
    parts=u.path.strip("/").split("/")
    if parts[0].lower()!=slug.lower(): return False
    if ats=="greenhouse": return len(parts)==3 and parts[1]=="jobs" and parts[2].isdigit()
    return len(parts)==3 and bool(re.fullmatch("[a-fA-F0-9-]{20,40}",parts[1])) and parts[2] in ("application","apply")

def check_page(page,j):
    if not supported(j) or e.identity(page.url)!=e.identity(j["url"]):
        raise ValueError("Redirect or unsupported form. Open the original link manually.")
    title=" ".join((page.title(),*page.locator("h1,h2").all_text_contents()))
    normalize=lambda s: re.sub(r"\W","",s.casefold())
    if not normalize(j["title"]) or normalize(j["title"]) not in normalize(title):
        raise ValueError("The live job title differs from the selected posting.")

def fill(page,j,p,path):
    page.locator("input[type=email],#email,#_systemfield_email").first.wait_for(timeout=12000)
    check_page(page,j)
    info=p["personal_information"]
    inputs={
        "#first_name":info["name"],"#last_name":info["surname"],
        "input[name=name],#_systemfield_name":m.name(p),
        "#email,input[name=email],#_systemfield_email":info["email"],
        "#phone,input[name=phone],#_systemfield_phone":info["phone"],
        "input[name='urls[LinkedIn]']":info["linkedin"],
        "input[name='urls[Portfolio]']":info["portfolio"],
        "input[name=location],#candidate-location":info["city"]+", "+info["state"]
    }
    total=0
    for selector,value in inputs.items():
        field=page.locator(selector).first
        if value and field.is_visible() and field.is_editable() and not field.input_value():
            check_page(page,j)
            field.fill(value,timeout=3000)
            field.press("Tab",timeout=2000)
            total+=1
    total+=screening.fill(page,p.get("preferences",{}),lambda:check_page(page,j))
    resume=page.locator("input[type=file]#resume,input[type=file][name=resume],input[type=file]#_systemfield_resume")
    if resume.count()!=1: return f"{total} fields filled. Attach your PDF manually."
    check_page(page,j)
    resume.set_input_files(str(path),timeout=6000)
    page.wait_for_timeout(1500)
    return f"{total} fields filled. Check the PDF upload and complete remaining questions."

def auto_ready(page,j):
    check_page(page,j)
    if page.locator('iframe[src*="captcha"],iframe[src*="challenges."],.g-recaptcha,.h-captcha').count():
        return False
    # A batch may submit only short forms whose visible inputs are known and complete.
    return page.evaluate("""() => {
      const inputs = [...document.querySelectorAll('input,textarea,select,[contenteditable=true],[role=combobox],[role=checkbox],[role=radio]')];
      const known = ['first_name','last_name','name','email','phone','_systemfield_name','_systemfield_email','_systemfield_phone','urls[LinkedIn]','urls[Portfolio]'];
      const visible = inputs.filter(x=>x.getClientRects().length && x.type!=='file' && x.type!=='hidden');
      return visible.length>=2 && visible.some(x=>(x.name||x.id).includes('email')) &&
        visible.some(x=>(x.name||x.id).includes('name')) &&
        visible.every(x=>known.includes(x.name||x.id) && x.value?.trim() && x.checkValidity()) &&
        !document.querySelector('[aria-invalid=true],[role=alert]:not(:empty)') &&
        inputs.some(x=>x.type==='file' && x.files.length===1 && ['resume','_systemfield_resume'].includes(x.name||x.id)) &&
        !/I (agree|accept|consent|certify|acknowledge)|by (clicking|submitting)|signature required|attest that/i.test(document.body.innerText)
    }""")

def submit(page,j):
    if not auto_ready(page,j): return "Review","Additional questions, consent or verification. Review manually."
    button=page.get_by_role("button",name=re.compile(r"^submit application$",re.I))
    if button.count()!=1 or not button.is_enabled(): return "Review","Review the submit control."
    check_page(page,j)
    button.click(timeout=5000)
    try:
        page.get_by_text(RECEIPT).first.wait_for(timeout=12000)
        if not button.is_visible(): return "Applied","Confirmation appeared after submission."
    except Exception: pass
    return "Check receipt","Submission attempted. Verify receipt before any retry."

def run(batch,auto,progress,stop):
    db=e.connect()
    with sync_playwright() as w:
        try: browser=w.chromium.launch(channel="chrome",headless=False)
        except Exception: browser=w.chromium.launch(channel="msedge",headless=False)
        try:
            for j,p,path in batch:
                if stop() or not browser.is_connected(): break
                if not supported(j): continue
                with db:
                    claimed=db.execute("""UPDATE jobs SET status='Review',note='Application opened',changed=?
                         WHERE id=? AND status IN ('Inbox','Saved','Queued','Review')
                         AND data=? AND EXISTS (SELECT 1 FROM base_pay
                            WHERE job=jobs.id AND fingerprint=? AND hourly>?)""",
                         (e.now(),j["id"],j["_snapshot"],e.pay_key(j),e.pay.FLOOR)).rowcount
                if not claimed: continue
                progress(f"Opening {j['company']}…")
                page=browser.new_page()
                page.set_default_timeout(6000)
                state="Review"
                try:
                    page.goto(j["url"],wait_until="domcontentloaded",timeout=25000)
                    if stop(): break
                    note=fill(page,j,p,path)
                    if auto and not stop() and "Check the PDF" in note and auto_ready(page,j):
                        state="Check receipt"
                        e.change(db,j["id"],state,"Submission started. Check receipt before retrying.")
                        state,note=submit(page,j)
                except Exception as ex:
                    note=str(ex).splitlines()[0][:150] or "Review form in browser."
                e.change(db,j["id"],state,note)
                progress(f"{j['company']}   ·   {note}")
                if state=="Applied":
                    page.close()
                    continue
                if state=="Check receipt": break
                if not page.is_closed():
                    progress(f"{j['company']}   ·   {note} Close this tab to continue.")
                    while not stop() and not page.is_closed() and browser.is_connected():
                        try:
                            if page.get_by_text(RECEIPT).first.is_visible() and not page.locator("input[type=email],#email,#_systemfield_email").first.is_visible():
                                e.change(db,j["id"],"Check receipt","Possible confirmation. Verify and mark Applied.")
                                progress("Check receipt in Chrome. Close tab to continue.")
                                break
                            page.wait_for_timeout(700)
                        except Exception: break
                    while not stop() and not page.is_closed() and browser.is_connected():
                        try: page.wait_for_timeout(500)
                        except Exception: break
            if browser.is_connected() and not stop():
                for context in browser.contexts:
                    for tab in context.pages:
                        while not tab.is_closed() and not stop():
                            try: tab.wait_for_timeout(500)
                            except Exception: break
        finally:
            browser.close()
            db.close()
    return "Session finished. Check Review and Check receipt for pending applications."

