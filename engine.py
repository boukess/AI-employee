"""Local discovery, matching and repository adapters."""
import ast
import concurrent.futures as futures
import hashlib
import html
import importlib.util
import json
import os
import re
import sqlite3
import ssl
import time
import urllib.request
from datetime import datetime
from functools import cache
from pathlib import Path
from urllib.parse import urlsplit
import yaml
import pay

ROOT = Path(os.environ.get("CAREERDESK_HOME", Path.home() / "AppData/Local/CareerDesk"))
DATA = ROOT / "data"
SRC = ROOT / "sources"
PROFILE = DATA / "profile.yaml"
AUTO = SRC / "AutoApply-AI-Agentic-Browser-Automation-for-Job-Search"
HAWK = SRC / "Auto_Jobs_Applier_AIHawk/data_folder_example"
BOARDS = SRC / "career-ops/employers/boards"
TEMPLATE = SRC / "browserbase/templates/python/job-application/main.py"
KEYFILE = SRC / "ai-job-search/tools/job_key.py"
DEFAULT = """discord riotgames twitch roblox epicgames 2k seatgeek axs reddit duolingo dropbox
figma webflow cloudflare twilio toast gitlab stripe instacart doordashusa affirm brex coinbase
gusto klaviyo okta sofi datadog mongodb verkada ziprecruiter zscaler tripadvisor lyft unity3d
spotify gopuff includedhealth jumpcloud matchgroup palantir veeva zoox lever
ramp notion openai vanta ashby zapier linear 1password replit posthog perplexity supabase
hubspot clickup airtable asana calendly squarespace greenhouse intercom mixpanel addepar
sproutsocial braze robinhood chime discord canva fivetran amplitude gong forefront
crunchyroll eventbrite niantic bungie discord fanduel draftkings skillz coursera
azragames dreamgames eleventhhourgames fortisgames hubspotjobs insomniac
knightedgaming neteasegames netlify rockstargames sonyinteractiveentertainmentglobal
vercel wargamingen theorycraftgames aurorasolar badrobotgames fnatic webfx
airbnb pinterest snap taboola samsara laika plaid adyen aircall sentry launchdarkly""".split()

# Each title pattern maps to evidence in the editable profile.
TRACKS = {
    "Web & software": (r"front[ -]?end|web (?:design|develop|engineer|producer|content)|react developer|javascript|software (?:developer|engineer)|full[ -]?stack|developer intern|engineering intern|ui engineer|webmaster|web intern|web production",0),
    "Sales": (r"sales|account (?:executive|manager|representative|coordinator)|business development|sdr|bdr|lead generation|revenue operations",1),
    "Customer support": (r"customer (?:care|service|success|experience|support|advocate)|client (?:success|service|support)|technical support|support (?:specialist|agent|associate|representative)|help desk|it support|product support",2),
    "Retail & logistics": (r"retail|warehouse|inventory|fulfillment|stock (?:associate|clerk)|merchandis\w*|logistics|store associate|product flow",2),
    "Gaming & esports": (r"esports|e-sports|player support|gaming community|tournament|game operations|community (?:coordinator|manager|associate|specialist)|fan engagement",3),
    "Business operations": (r"operations (?:associate|intern|specialist|coordinator|analyst|manager|assistant|representative)|business operations|partnerships|project coordinator|program coordinator|event[s]? (?:planning|coordinator|assistant|intern|operations)|operations$",3),
    "Creative & marketing": (r"social media|digital marketing|content (?:creator|producer|coordinator)|marketing (?:associate|specialist|intern|coordinator|assistant)|brand (?:strategist|coordinator|ambassador)|graphic design\w*|video (?:production|producer|editor)",3),
    "Data & reporting": (r"data analyst|business analyst|reporting analyst|analytics intern|data analytics|sales analyst",1),
}
SENIOR = re.compile(r"\b(senior|sr|staff|principal|director|head of|chief|vp|vice president|lead engineer|iii|iv|distinguished|enterprise|strategic accounts?)\b",re.I)
ENTRY = re.compile(r"\b(intern\w*|junior|jr|graduate|entry|associate|coordinator|representative|assistant|early career|apprentice\w*|sdr|bdr)\b",re.I)
STATES = ["Inbox","Saved","Queued","Review","Check receipt","Applied","Interview","Offer","Closed","Hidden","Expired"]

def read_profile():
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8-sig"))
    schema = yaml.safe_load((HAWK/"plain_text_resume.yaml").read_text(encoding="utf8"))
    for key in ("personal_information","experience_details","education_details"):
        if key not in schema or not p.get(key):
            raise ValueError(f"Check AIHawk profile section {key}")
    return p

def write_profile(p):
    draft = PROFILE.with_suffix(".tmp")
    draft.write_text(yaml.safe_dump(p,allow_unicode=True,sort_keys=False,width=110),encoding="utf8")
    draft.replace(PROFILE)

@cache
def key_module():
    # Load only the inspected upstream helper at its pinned digest.
    source=KEYFILE.read_bytes()
    if hashlib.sha256(source.replace(b"\r\n",b"\n")).hexdigest() != "dfaff4a4b973e8d1b367016935a211bdd42b332419f2e1279979ae3fb8aba707":
        raise RuntimeError("Unexpected ai-job-search job_key.py version")
    spec = importlib.util.spec_from_file_location("job_key",KEYFILE)
    module = importlib.util.module_from_spec(spec)
    exec(compile(source,str(KEYFILE),"exec"),module.__dict__)
    return module

@cache
def aliases():
    tree = ast.parse((AUTO/"backend/app/core/ats/skill_matcher.py").read_text(encoding="utf8"))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.AnnAssign)
                and getattr(n.target,"id","") == "SKILL_VARIATIONS")

@cache
def registry():
    boards = {}
    for ats in ("greenhouse","lever","ashby"):
        for f in (BOARDS/ats).glob("*.ndjson"):
            for line in f.read_text(encoding="utf8").splitlines():
                if not line.strip(): continue
                d=json.loads(line)
                slug=d["board"]
                if d.get("region")=="eu" or not re.fullmatch(r"[\w.-]+",slug): continue
                boards[ats+"/"+slug]=(ats,slug,d["name"])
    return boards

def defaults():
    names=set(DEFAULT)
    return sorted(k for k,(_,slug,_) in registry().items() if slug.lower() in names)

def selected(p):
    return p["boards"] or defaults()

def skills(p):
    return list(dict.fromkeys(s for e in p["experience_details"] for s in e["skills_acquired"])) + p["skills"]

@cache
def terms(s):
    variants=[s]+aliases().get(s.lower(),[])
    return re.compile(r"(?<!\w)(?:"+"|".join(map(re.escape,variants))+r")(?!\w)",re.I)

REMOTE_LABEL=re.compile(r"\b(?:remote(?:ly)?|anywhere|work[- ]from[- ]home|wfh)\b",re.I)
OFFICE_LABEL=re.compile(r"\b(?:hybrid|on[- ]?site|in[- ](?:office|person)|field[- ]based|office[- ]based|part(?:ial)?ly remote|remote[- ]eligible|remote[- ]optional|remote[- ]friendly)\b",re.I)
OFFICE_TEXT=re.compile(
    r"\b(?:need to be in (?:the |our )?office|time in (?:the |our )?office|report in person|"
    r"in[- ]person (?:collaboration|meetings?|engagement|events?|(?:revenue )?bootcamp)|"
    r"travel (?:up to|regularly|to (?:customer|client|partner|merchants?|visit|meet)|for in[- ]person)|"
    r"travel (?:is )?(?:required|expected|mandatory)|(?:requires?|willingness to|ability to|mandatory) travel)\b"
    r"|\b[1-9]\d*%\s*(?:of )?travel\b|"
    r"\b(?:non[- ]remote|not (?:a |an )?(?:fully |100% )?remote|remote (?:work )?(?:is )?not (?:available|permitted|allowed)|"
    r"temporarily remote|remote (?:until|for the first)|(?:partially|partly|mostly) remote|"
    r"(?:this|the) (?:role|position|job) (?:is|will be) (?:an? )?(?:hybrid|on[- ]?site|in[- ]person|in[- ]office|field[- ]based)|"
    r"(?:hybrid|on[- ]?site|in[- ]office) (?:role|position|schedule|workplace|work(?:ing)? (?:model|policy|schedule|arrangement))|"
    r"(?:required|mandatory|must|expected|requires?) [^.\n]{0,65}(?:in[- ]person|on[- ]?site|in (?:the |our )?office|report to (?:an |the |our )?office)|"
    r"(?:on[- ]?site|in[- ]person|in[- ]office) (?:onboarding|training|orientation|attendance|working sessions?|required)|"
    r"(?:in[- ]office|on[- ]?site|office attendance) (?:is )?(?:required|mandatory)|"
    r"(?:in[- ]office|office|on[- ]?site) (?:at least )?(?:\d+|one|two|three|four|five) days?|"
    r"(?:\d+|one|two|three|four|five) days? (?:a |per |each )?(?:week |month )?(?:in (?:the |our )?office|on[- ]?site))\b"
    r"|#li[- ]+(?:hybrid|onsite)\b",re.I)

US_STATES=re.compile(
    r"\b(?:Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|"
    r"Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|"
    r"Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|"
    r"New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|"
    r"South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|"
    r"Wisconsin|Wyoming|District of Columbia)\b",re.I)
US_POSTAL=re.compile(
    r"\b(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|"
    r"NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b")

def remote_only(j):
    """Require explicit remote work and reject conflicting workplace signals."""
    loc=j["location"].strip()
    label=" ".join((loc,j["title"],j.get("workplace","")))
    if OFFICE_LABEL.search(label) or j.get("is_remote") is False: return False
    desc=j["description"]
    if not (j.get("is_remote") or REMOTE_LABEL.search(label)):
        return False
    if OFFICE_TEXT.search(label) or OFFICE_TEXT.search(desc): return False
    region=re.search(r"\b(?:us|usa|united states|u\.s\.?a?\.?|north america|worldwide|global|amer)\b",loc,re.I)
    if not region and not re.search(r"\b(?:canada|germany|india|australia|united kingdom|europe|emea|apac|latam)\b",loc,re.I):
        region=US_STATES.search(loc) or US_POSTAL.search(loc)
    unspecified=not re.sub(r"\b(?:fully|only|work from|home|anywhere|remote|wfh|100)\b|[\W_]+","",loc,flags=re.I)
    return bool(region or unspecified)

def evaluate(j,p):
    title=j["title"]
    loc=j["location"]
    track=next((k for k,(pat,_) in TRACKS.items() if re.search(r"\b(?:"+pat+r")\b",title,re.I)),None)
    if any(x.lower() in title.lower() for x in p["targets"]): track=track or "Custom"
    if not track or any(x.lower() in (j["company"]+" "+title).lower() for x in p["blocked"]): return None
    if re.search(r"\b(?:security operations|clinical|nurse|pharma|machine learning|security engineer|embedded|hardware|android|ios|infrastructure|backend|back-end|devops|site reliability|firmware|robotics|database|mechanical|electrical|distributed systems|salesforce developer|sales engineer|salesforce architect|credit risk|legal operations)\b",title,re.I): return None
    if not remote_only(j): return None
    body=title+" "+j["description"]
    if re.search(r"\b(retail sales associate|store associate|retail key holder)\b", title, re.I) or (
        track=="Business operations" and re.search(r"\b(picking|stocking|warehouse associate|stockroom)\b",body,re.I)):
        track="Retail & logistics"
    if re.search(r"\b(sales analytics|sales analyst)\b",title,re.I): track="Data & reporting"
    lower=body.lower()
    matches=[s for s in (p["pdf_skills"] if p.get("custom_pdf") else skills(p))
             if (s.lower() in lower or any(a in lower for a in aliases().get(s.lower(),[]))) and terms(s).search(body)]
    warnings=[]
    score=47+min(len(matches)*5,30)
    if ENTRY.search(title) and "manager" not in title.lower(): score+=17
    if SENIOR.search(title) or re.search(r"\blead$",title,re.I):
        score-=30
        warnings.append("Check seniority")
    if re.search(r"\b(?:[4-9]|1\d)(?:\s*[-\u2013]\s*\d+)?\+?\s*years?(?: of)? (?:\w+ ){0,3}experience",body,re.I):
        score-=15
        warnings.append("Check years required")
    warnings.append("Verify remote eligibility")
    if re.search(r"\b(future opportunities|talent pool|talent network)\b",title,re.I):
        warnings.append("Potential future opening")
        score-=20
    if re.search(r"manager|executive",title,re.I): score-=9
    if track=="Web & software" and not re.search(r"front|web|react|javascript|typescript|html",body,re.I): score-=12
    if not matches: warnings.append("Title match only")
    return dict(score=max(1,min(score,99)),track=track,matches=matches,warnings=warnings)

def clean(s):
    s=html.unescape(s or "")
    s=re.sub(r"(?i)</(?:li|p|h\d|div)>|<br\s*/?>","\n",s)
    s=html.unescape(re.sub(r"<[^>]{1,1200}>","",s))
    return re.sub(r"\n\s*\n+","\n\n",re.sub(r"[ \t]+"," ",s)).strip()[:30000]

def validate(url):
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.port or "\\" in url or any(c.isspace() for c in url):
        raise ValueError("A valid HTTPS posting URL is required")
    return url

def identity(url):
    u=urlsplit(validate(url))
    if u.hostname in ("job-boards.greenhouse.io","boards.greenhouse.io","jobs.lever.co","jobs.ashbyhq.com"):
        return u.hostname.replace("job-boards.","boards.")+re.sub(r"/apply$|/application$","",u.path.rstrip("/"))
    return url.split("#")[0]

@cache
def context():
    return ssl.create_default_context()

def fetch(key):
    ats,slug,name=registry()[key]
    endpoint={"greenhouse":f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true",
              "lever":f"https://api.lever.co/v0/postings/{slug}?mode=json",
              "ashby":f"https://api.ashbyhq.com/posting-api/job-board/{slug}"}[ats]
    request=urllib.request.Request(endpoint,headers={"Accept":"application/json","User-Agent":"CareerDesk/1.0"})
    with urllib.request.urlopen(request,timeout=13,context=context()) as r:
        payload=json.loads(r.read(32*1024*1024))
    rows=[]
    for x in (payload if ats=="lever" else payload["jobs"]):
        if ats=="greenhouse":
            title,loc,url,desc=x["title"],x["location"]["name"],x["absolute_url"],x.get("content")
        elif ats=="lever":
            title,loc,url=x["text"],x["categories"].get("location",""),x["applyUrl"]
            if x.get("workplaceType")=="remote": loc=(loc or "")+" • Remote"
            desc=x.get("descriptionPlain","")+"\n"+"\n".join(m["content"] for m in x.get("lists",[]))
            band=x.get("salaryRange") or {}
            if band.get("currency")=="USD" and band.get("min") and band.get("interval") in ("per-hour","per-year"):
                desc+="\nSalary range: $"+str(band["min"])+"/"+band["interval"][4:]
        else:
            if not x.get("isListed",True): continue
            title,loc,url,desc=x["title"],x["location"],x["applyUrl"],x.get("descriptionPlain")
            if x.get("isRemote"): loc=(loc or "")+" • Remote"
        try: validate(url)
        except (ValueError,TypeError): continue
        rows.append(dict(title=title,location=loc or "",company=name,url=url,description=desc or "",source=key,
                         workplace=x.get("workplaceType") or "",is_remote=x.get("isRemote")))
    return rows

def connect():
    db=sqlite3.connect(DATA/"jobs.sqlite",timeout=15)
    db.row_factory=sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, slug TEXT, source TEXT, data TEXT, status TEXT, first TEXT, seen TEXT, note TEXT DEFAULT '', changed TEXT);
    CREATE TABLE IF NOT EXISTS scans(source TEXT PRIMARY KEY, stamp TEXT, count INTEGER, error TEXT);
    CREATE TABLE IF NOT EXISTS base_pay(job TEXT PRIMARY KEY REFERENCES jobs(id), fingerprint TEXT, hourly REAL);
    """)
    return db

def now(): return datetime.now().isoformat(timespec="minutes")

def put(db,j):
    ident=hashlib.sha256(identity(j["url"]).encode()).hexdigest()[:20]
    slug=key_module().make_key(j["company"],j["title"],j["url"])
    if j["source"]=="Manual" and db.execute("SELECT 1 FROM jobs WHERE id=?",(ident,)).fetchone():
        return ident
    t=now()
    db.execute("""INSERT INTO jobs(id,slug,source,data,status,first,seen,changed) VALUES(?,?,?,?,'Inbox',?,?,?)
    ON CONFLICT(id) DO UPDATE SET data=excluded.data,source=excluded.source,seen=excluded.seen,
    note=CASE WHEN status='Expired' THEN '' ELSE note END,
    status=CASE WHEN status='Expired' THEN 'Inbox' ELSE status END""",
               (ident,slug,j["source"],json.dumps(j),t,t,t))
    return ident

def pay_key(j):
    return hashlib.sha256(json.dumps([j[k] for k in ("company","title","location","description")]).encode()).hexdigest()

def verify_pay(db,j,rate):
    with db:
        db.execute("DELETE FROM base_pay WHERE job=?",(j["id"],))
        if rate is not None:
            if not 0<=rate<10000: raise ValueError("Invalid hourly pay")
            db.execute("INSERT INTO base_pay VALUES(?,?,?)",(j["id"],pay_key(j),rate))

def get_jobs(db,p):
    rates={(r[0],r[1]):r[2] for r in db.execute("SELECT job,fingerprint,hourly FROM base_pay")}
    rows=[]
    for row in db.execute("SELECT * FROM jobs ORDER BY first DESC"):
        j=dict(row)
        snapshot=j.pop("data")
        j.update(json.loads(snapshot))
        j["_snapshot"]=snapshot
        result=evaluate(j,p)
        if not result and not remote_only(j) and j["status"] not in ("Applied","Interview","Offer","Closed","Check receipt"): continue
        if not result and j["status"]=="Inbox" and j["source"]!="Manual": continue
        j.update(result or dict(track="Other",score=0,matches=[],warnings=["Outside filters"]))
        rows.append(pay.annotate(j,rates.get((j["id"],pay_key(j)))))
    return sorted(rows,key=lambda j:(j["pay_group"],-j["score"],j["company"],j["title"]))

def change(db,ident,status,note=None):
    if status not in STATES: raise ValueError(status)
    with db:
        db.execute("UPDATE jobs SET status=?,note=coalesce(?,note),changed=? WHERE id=?",(status,note,now(),ident))

def scan(p,progress=print,stop=lambda:False):
    keys=selected(p)
    db=connect()
    done=count=errors=0
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        it=iter(keys)
        pending={}
        def enqueue():
            k=next(it,None)
            if k and not stop(): pending[pool.submit(fetch,k)]=k
        for _ in range(4): enqueue()
        while pending:
            f=next(futures.as_completed(pending))
            k=pending.pop(f)
            if stop(): continue
            err=""
            try:
                items=f.result()
                for j in items:
                    j["description"]=clean(j["description"])
                relevant=[j for j in items if evaluate(j,p)]
                current={identity(j["url"]):j for j in items}
                with db:
                    for row in db.execute("SELECT id,data FROM jobs WHERE source=? AND status IN ('Inbox','Saved','Queued','Review')",(k,)).fetchall():
                        fresh=current.get(identity(json.loads(row["data"])["url"]))
                        if fresh is None:
                            db.execute("UPDATE jobs SET status='Expired',note=?,changed=? WHERE id=?",
                                       ("No longer in employer feed",now(),row["id"]))
                        elif not remote_only(fresh):
                            db.execute("UPDATE jobs SET data=?,seen=? WHERE id=?",(json.dumps(fresh),now(),row["id"]))
                    for j in relevant: put(db,j)
                count+=len(relevant)
            except Exception as exc:
                err=str(exc)[:200] or type(exc).__name__
                errors+=1
            with db:
                db.execute("INSERT OR REPLACE INTO scans VALUES(?,?,?,?)",(k,now(),0 if err else len(relevant),err))
            done+=1
            progress(f"{done} / {len(keys)} boards    ·    {count} matches    ·    {errors} unavailable")
            enqueue()
    db.close()
    return f"{'Stopped' if stop() else 'Finished'}    ·    {count} matches    ·    {errors} boards unavailable"

def exchange(path,rows):
    # Browserbase JobsData, AutoApply JobListResponse and AI Job Search state
    path.mkdir(parents=True,exist_ok=True)
    schema=ast.parse(TEMPLATE.read_text(encoding="utf8"))
    fields={x.target.id for n in schema.body if isinstance(n,ast.ClassDef) and n.name=="JobInfo"
            for x in n.body if isinstance(x,ast.AnnAssign)}
    if fields!={"url","title"}: raise ValueError("Template version changed")
    items=[]
    seen={}
    for j in rows:
        items.append(dict(id=j["id"],platform=j["source"].split("/")[0],platform_job_id=j["id"],
            title=j["title"],company=j["company"],location=j["location"],url=j["url"],
            description=j["description"],status=j["status"],match_score=j["score"],created_at=j["first"],updated_at=j["changed"]))
        seen[j["slug"]+"-"+j["id"]]=dict(company=j["company"],title=j["title"],url=j["url"],status=j["status"])
    for file,d in [("jobs.json",{"jobs":[{k:j[k] for k in fields} for j in rows]}),
                   ("listings.json",dict(items=items,total=len(items),page=1,page_size=len(items),has_next=False)),
                   ("seen_jobs.json",seen)]:
        (path/file).write_text(json.dumps(d,indent=2),encoding="utf8")



