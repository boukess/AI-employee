"""Local screening answers. Never infer a negative from an absent preference."""
import re

def norm(text):
    return " ".join(text.lower().replace("u.s.","us").replace("u.s","us").strip(" *✱?:.\n").split())

def answer(label,p,required=False):
    q=norm(label)
    if not q or re.search(r'\b(agree|acknowledge|certify|consent|attest|signature|password|ssn|disability|race|ethnicity|social security|verification code)\b',q):
        return []
    key=None
    if re.fullmatch(r"(?:what are your |your )?(?:preferred )?pronouns(?: \(optional\))?",q):
        key="pronouns"
    elif re.fullmatch(r"(?:what is your )?gender|what gender do you identify as",q):
        key="gender"
    elif re.fullmatch(r"(?:protected |us |military )?veteran status|are you a (?:protected |us |military )?veteran",q):
        if "protected" in q and p.get("veteran") is True: return []
        key="veteran"
    elif re.fullmatch(r"(?:are you (?:currently |legally |legally and currently )*authorized (?:to work|for employment)|do you have (?:the )?(?:unrestricted |legal )?right to work) in (?:the )?(?:us|usa|united states(?: of america)?)(?: for any employer)?",q):
        key="authorized_us"
    elif re.fullmatch(r"(?:will you|do you|do you now or will you|do you now, or will you)(?: now| in the future| now or in the future| now, or in the future,| now or at any time in the future)? (?:require|need) (?:employment |visa |employment visa |immigration )?sponsorship(?: for employment visa status| to work in (?:the )?(?:us|united states))?(?: now or in the future)?(?: \(e\.g\.,? h-1b[^()]*\))?",q):
        key="requires_sponsorship"
    if key in ("gender","pronouns","veteran") and not required: return []
    if key is None:
        return [v for k,v in p.get("screening_examples",{}).items() if norm(k)==q and v]
    value=p.get(key)
    if value is False and key=="veteran":
        return ["No","I am not a veteran","I am not a protected veteran","I am not a veteran or protected veteran","Not a veteran"]
    if isinstance(value,bool): return ["Yes" if value else "No"]
    if not value: return []
    return [value]+(["Man"] if key=="gender" and value.lower()=="male" else [])

META="""x=>{
 const radio=x.type==='radio';
 const group=x.closest('fieldset,[role=radiogroup],.application-question,.ashby-application-form-field-entry');
 const ids=y=>(y?.getAttribute('aria-labelledby')||'').split(' ').map(i=>document.getElementById(i)?.innerText||'').join(' ').trim();
 const copy=x.labels?.[0]?.cloneNode(true);
 copy?.querySelectorAll('input,textarea,select,button').forEach(node=>node.remove());
 const label=radio ? (ids(group)||group?.querySelector('legend,.application-label,label:not(:has(input))')?.innerText) :
    (copy?.textContent?.trim()||ids(x)||x.getAttribute('aria-label'));
 const required=x.required||x.getAttribute('aria-required')==='true'||group?.getAttribute('aria-required')==='true'||/[*✱]/.test(label||'');
 const choice=x.labels?.[0]?.innerText||x.getAttribute('aria-label');
 const picked=radio ? (!x.name||Array.from(x.form?.elements||document.querySelectorAll('input')).some(y=>y.name===x.name&&y.checked)) :
   (x.value||x.closest('[class*=select__control]')?.querySelector('[class*=singleValue],[class*=single-value]'));
 return [label||'',!!required,choice||'',!!picked]
}"""

def fill(page,p,verify):
    count=0
    for field in page.locator('input[type=text],input:not([type]),input[type=radio],input[role=combobox],textarea,select').all():
        if not field.is_visible() or not field.is_enabled(): continue
        label,required,choice,picked=field.evaluate(META)
        if picked: continue
        values=answer(label,p,required)
        if not values: continue
        verify()
        kind=field.evaluate("x=>x.getAttribute('role')||x.type")
        allowed={norm(v) for v in values}
        if kind=="radio":
            if norm(choice) not in allowed: continue
            field.check(timeout=2000)
        elif kind=="select-one":
            options=field.locator('option:not(:disabled)').all_text_contents()
            matched=[x for x in options if norm(x) in allowed]
            if len(matched)!=1: continue
            field.select_option(label=matched[0],timeout=2000)
        elif kind=="combobox":
            field.click(timeout=2000)
            options=page.get_by_role("option")
            names=options.all_text_contents()
            matches=[i for i,x in enumerate(names) if norm(x) in allowed]
            if len(matches)!=1:
                field.press("Escape")
                continue
            verify()
            options.nth(matches[0]).click(timeout=2000)
        elif kind in ("text","textarea") and field.is_editable():
            field.fill(values[0],timeout=2000)
        else: continue
        count+=1
    return count
