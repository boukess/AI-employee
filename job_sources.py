"""Local board links, canonical posting IDs, and read-only alert ingestion."""
import email
import email.policy
import imaplib
import re
import ssl
from urllib.parse import urlsplit, parse_qs, quote_plus
import engine as e

SEARCH={
 "LinkedIn":"https://www.linkedin.com/jobs/search/?geoId=103644278&f_WT=2&keywords={}",
 "Indeed":"https://www.indeed.com/jobs?l=Remote&q={}",
 "Handshake":"https://app.joinhandshake.com/job-search?remoteWork=remote&query={}",
 "ZipRecruiter":"https://www.ziprecruiter.com/jobs-search?location=Remote&search={}",
 "Wellfound":"https://wellfound.com/jobs?keywords={}"
}
DOMAINS={"linkedin.com":"LinkedIn","indeed.com":"Indeed","joinhandshake.com":"Handshake",
         "ziprecruiter.com":"ZipRecruiter","wellfound.com":"Wellfound"}

def search_url(name,term):
    return SEARCH[name].format(quote_plus("remote "+term.strip()))

def canonical(url):
    u=urlsplit(e.validate(url))
    site=next((v for k,v in DOMAINS.items() if u.hostname==k or u.hostname.endswith("."+k)),None)
    params=parse_qs(u.query)
    if site=="LinkedIn":
        match=re.search(r"/jobs/view/(?:[^/]*-)?(\d+)/?$",u.path)
        key=match[1] if match else params.get("currentJobId",[""])[0]
        if key.isdigit():return site,"https://www.linkedin.com/jobs/view/"+key+"/"
    if site=="Indeed":
        if u.hostname=="to.indeed.com" and re.fullmatch(r"/[A-Za-z0-9]+",u.path):
            return site,"https://to.indeed.com"+u.path
        for k in ("jk","vjk"):
            key=params.get(k,[""])[0]
            if re.fullmatch("[a-fA-F0-9]{16}",key):return site,"https://www.indeed.com/viewjob?jk="+key
    if site=="Handshake":
        match=re.search(r"/(?:stu/)?(?:jobs|job-search)/(\d+)(?:/|$)",u.path)
        if match:return site,"https://app.joinhandshake.com/jobs/"+match[1]
    if site=="Wellfound" and re.match(r"/jobs/\d+",u.path):
        return site,"https://wellfound.com"+u.path
    if site=="ZipRecruiter" and "/job/" in u.path.lower():
        return site,"https://www.ziprecruiter.com"+u.path
    return None

def alerts(text):
    lines=[]
    for line in text.splitlines():
        line=line.strip()
        link=re.search(r'https://[^\s<>"]+',line)
        if link:
            try: result=canonical(link[0].rstrip(').,'))
            except ValueError: result=None
            if result and len(lines)>=2:
                site,url=result
                if site=="Indeed" and " - " in lines[1]:
                    company,location=lines[1].rsplit(" - ",1)
                elif len(lines)>=3:
                    company,location=lines[1:3]
                else:
                    lines=[]
                    continue
                yield dict(title=lines[0][:180],company=company[:140],location=location[:180],
                           description="\n".join(lines[2:])[:3000],url=url,source=site)
            lines=[]
        elif line.startswith("----") or len(lines)>25:
            lines=[]
        elif line:
            lines.append(line)

def parse_message(raw):
    message=email.message_from_bytes(raw,policy=email.policy.default)
    body=message.get_body(preferencelist=("plain",))
    if body: yield from alerts(body.get_content())

def gmail(address,password):
    """One explicit refresh. No password, cookies or raw messages are persisted."""
    with imaplib.IMAP4_SSL("imap.gmail.com",ssl_context=ssl.create_default_context(),timeout=18) as im:
        im.login(address,password.replace(" ",""))
        im.select("INBOX",readonly=True)
        for domain in DOMAINS:
            ok,ids=im.uid('search',None,'FROM','"@'+domain+'"')
            if ok!="OK":continue
            for uid in ids[0].split()[-15:]:
                ok,parts=im.uid("fetch",uid,"(BODY.PEEK[])")
                if ok=="OK":
                    for item in parts:
                        if isinstance(item,tuple):yield from parse_message(item[1])

def insert(db,p,jobs):
    count=0
    with db:
        for j in jobs:
            valid=canonical(j["url"])
            if not valid:continue
            j["source"],j["url"]=valid
            if not e.evaluate(j,p):continue
            if find_existing(db,j):continue
            e.put(db,j)
            count+=1
    return count

def find_existing(db,j):
    """Return the most advanced matching application across job boards."""
    return db.execute("""SELECT id,status FROM jobs WHERE json_extract(data,'$.url')=?
        OR (lower(trim(json_extract(data,'$.company')))=lower(trim(?))
        AND lower(trim(json_extract(data,'$.title')))=lower(trim(?)))
        ORDER BY CASE WHEN status IN ('Applied','Interview','Offer','Closed') THEN 0
                      WHEN status IN ('Inbox','Saved','Queued') THEN 2 ELSE 1 END LIMIT 1""",
        (j["url"],j["company"],j["title"])).fetchone()

def record_lead(db,j,note,base_hourly=None):
    """Log a reviewed lead before applying. Only pass an employer-confirmed base rate."""
    import json
    job={k:j[k] for k in ("company","title","location","source","description","url")}
    board=canonical(job["url"])
    if board: job["source"],job["url"]=board
    if not e.remote_only(job): raise ValueError("Remote jobs only")
    with db:
        db.execute("BEGIN IMMEDIATE")
        old=find_existing(db,job)
        if old and old["status"] not in ("Inbox","Saved","Queued"):
            raise ValueError("Existing application or review. Check the tracker first.")
        ident=old["id"] if old else e.put(db,job)
        if base_hourly is not None:
            if not e.pay.FLOOR<base_hourly<10000: raise ValueError("Base must exceed $20/hour")
            stored=json.loads(db.execute("SELECT data FROM jobs WHERE id=?",(ident,)).fetchone()[0])
            if e.identity(stored["url"])!=e.identity(job["url"]):
                raise ValueError("Check the existing posting before verifying a different URL.")
            db.execute("INSERT OR REPLACE INTO base_pay VALUES(?,?,?)",(ident,e.pay_key(stored),base_hourly))
        db.execute("UPDATE jobs SET status='Review',note=?,changed=? WHERE id=?",(note,e.now(),ident))
    return ident

