"""Posted compensation is a discovery signal. Keep verified base rates separate."""
import re
from decimal import Decimal

HOURS = 2080
FLOOR = 20
NUMBER = r"\d[\d,]*(?:\.\d+)?[kK]?"
AMOUNT = re.compile(
    rf"(?:USD\s*\$?|\$)\s*({NUMBER})(?:\s*(?:[-–—]|to)\s*(?:USD\s*)?\$?\s*({NUMBER}))?"
    r"\s*(?:USD\s*)?(?:(?:/|per\s+|an?\s+)?\s*(hours?|hrs?|hourly|yearly|years?|yrs?|annually|annual)\b)?", re.I)
BASE = re.compile(r"\b(base(?: pay| salary| compensation| rate)?|hourly (?:rate|wage|pay)|salary|pay range|wage)\b",re.I)
EXCLUDE = re.compile(r"\b(ote|on.target earnings|total (?:pay|compensation)|stipend|allowance|reimbursement|bonus|commission|equity|up to|maximum|potential|estimated|CAD|AUD|NZD|weekly|monthly|per month|per week)\b",re.I)

def amount(raw):
    k=raw.lower().endswith("k")
    return Decimal(raw.lower().rstrip("k").replace(",",""))*(1000 if k else 1)

def posted(text):
    rates=[]
    for hit in AMOUNT.finditer(text):
        before=text[max(0,hit.start()-72):hit.start()].split("\n")[-1]
        after=text[hit.end():hit.end()+48].split("\n")[0]
        if re.search(r"(?:\d|\d[kK])\s*(?:[-–—]|to)\s*$",before): continue
        if re.search(r"\b(?:C|A|NZ|CA|AU)$",before): continue
        if re.match(r"\s*(?:CAD|AUD|NZD|/mo|/wk|/day|bonus|stipend|commission|OTE|incentive|equity|allowance|per month|per week)\b",after,re.I): continue
        if EXCLUDE.search(before) and not re.search(r"\bbase(?: salary| pay)?\s*[:(]?\s*$",before,re.I): continue
        if re.search(r"up to\b",before[-24:],re.I): continue
        if re.match(r"\s*(?:-|–|—|to\b)",after) and not hit[2]: continue
        try:
            values=[amount(s) for s in hit.group(1,2) if s]
        except ArithmeticError:
            continue
        value=min(values)
        units=(hit[3] or "").lower()
        named=BASE.search(before[-48:]) or re.match(r"\s*base\b",after,re.I) or re.search(r"\bpay\s*:?\s*$",before,re.I)
        if units.startswith("h") or (not units and named and value<500):
            if value<500: rates.append(value)
        elif value>=1000 and (units or named):
            rates.append(value/HOURS)
    return min(rates,default=None)

def annotate(j,verified=None):
    rate=Decimal(str(verified)) if verified is not None else posted(j['description'])
    j['hourly']=float(rate) if rate is not None else None
    j['pay_label']=('Check base pay' if rate is None else
        ('Verified base' if verified is not None else 'Posted estimate')+f' · ${rate:.2f}/hr')
    j['pay_group']=2 if rate is None else (1 if rate>FLOOR else 3)
    j['pay_verified']=verified is not None and rate>FLOOR
    return j
