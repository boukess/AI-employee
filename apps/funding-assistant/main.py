import asyncio
import csv
import io
import os
import secrets
from base64 import b64encode
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from domain import (
    DECISIONS,
    FIELDS,
    LOCATIONS,
    POLICIES,
    PROFILE,
    TRACKS,
    canonical,
    clean,
    match,
    packet,
    reminder,
    state,
)
from sources import SANTA_BARBARA
from storage import add, daily, db, initialize

phone_ip = os.environ.get("PHONE_IP")
password = os.environ["APP_PASSWORD"]
if len(password) < 16:
    raise RuntimeError("Set a longer APP_PASSWORD")
auth = b"Basic " + b64encode(("owner:" + password).encode())
csrf = secrets.token_hex(32)
templates = Environment(loader=FileSystemLoader("."), autoescape=True)
templates.globals.update(
    tracks=TRACKS,
    locations=LOCATIONS,
    fields=FIELDS,
    profile=PROFILE,
    decisions=DECISIONS,
    policies=POLICIES,
    csrf=csrf,
)


async def schedule():
    while True:
        try:
            await run_in_threadpool(daily)
        except Exception:
            print("Daily update failed. Retrying.", flush=True)
        await asyncio.sleep(300)


@asynccontextmanager
async def lifespan(app):
    initialize()
    if phone_ip:
        yield
        return
    task = asyncio.create_task(schedule())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[phone_ip] if phone_ip else ["localhost", "127.0.0.1"],
)


@app.middleware("http")
async def private(request, call_next):
    if not secrets.compare_digest(
        request.headers.get("authorization", "").encode(), auth
    ):
        return PlainTextResponse(
            "Owner login required",
            401,
            headers={"WWW-Authenticate": 'Basic realm="Funding"'},
        )
    try:
        if request.method == "POST":
            if not 0 < int(request.headers.get("content-length", "0")) <= 1_000_000:
                return PlainTextResponse("Limit imports to 1 MB.", 413)
            async with request.form(max_part_size=1_000_000) as form:
                if form.get("csrf") != csrf:
                    return PlainTextResponse("Reload and retry.", 403)
                request.state.form = form
                response = await call_next(request)
        else:
            response = await call_next(request)
    except Exception:
        return PlainTextResponse(
            "Request failed. Check data and service availability.", 500
        )
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
        }
    )
    return response


def previews():
    with open("sample.csv", encoding="utf-8") as f:
        grant = clean(next(csv.DictReader(f)))
    example = {
        "background": "I run a freelance photography studio in Georgia.",
        "goal": "I plan to produce a portrait series about local musicians.",
        "impact": "I will give each participant a print and a digital portrait.",
        "budget": "I would use the grant for printing and equipment rental.",
    }
    return [packet(grant, example), packet(SANTA_BARBARA, {})]


def render(**context):
    name = "phone.html" if phone_ip else "dashboard.html"
    return HTMLResponse(
        templates.get_template(name).render(mobile=bool(phone_ip), **context)
    )


def item(c, ident):
    row = c.execute(
        "SELECT * FROM items JOIN profiles USING(track) WHERE id=%s AND enabled",
        (ident,),
    ).fetchone()
    if not row:
        raise HTTPException(404)
    row["status"], row["reasons"] = match(row["info"], row["facts"], datetime.now(UTC))
    return row


@app.get("/")
def home(track: str = "", message: str = "", view: str = "today"):
    with db() as c:
        profiles = c.execute("SELECT * FROM profiles ORDER BY track").fetchall()
        rows = c.execute(
            """SELECT * FROM items JOIN profiles USING(track) WHERE enabled
            AND (%s='' OR track=%s) ORDER BY nullif(info->>'deadline','') NULLS LAST,id DESC""",
            (track, track),
        ).fetchall()
        run = c.execute("SELECT * FROM runs ORDER BY day DESC LIMIT 1").fetchone()
    now = datetime.now(UTC)
    for row in rows:
        row["status"], row["reasons"] = match(row["info"], row["facts"], now)
        live = reminder(row["info"], now)
        row["daily"] = bool(
            live and row["notice"] == live and run and run["day"] == now.date()
        )
        row["notice"] = live
    return render(
        view=view
        if view in {"today", "browse", "packets", "add", "profile"}
        else "today",
        previews=previews(),
        rows=rows,
        profiles=profiles,
        track=track,
        run=run,
        message=message,
    )


@app.get("/item/{ident}")
def detail(ident: int):
    with db() as c:
        return render(row=item(c, ident))


@app.get("/item/{ident}/export")
def export(ident: int):
    with db() as c:
        row = item(c, ident)
    if not row["draft"]:
        raise HTTPException(404)
    lines = [
        "APPROVED FOR MANUAL REVIEW" if row["approved"] else "UNAPPROVED DRAFT",
        TRACKS[row["track"]],
        row["status"],
        *row["reasons"],
    ]
    lines.extend(f"{v}: {row['info'][k] or 'Unknown'}" for k, v in FIELDS.items())
    return PlainTextResponse(
        "\n".join([*lines, "", row["draft"]]),
        headers={"Content-Disposition": f'attachment; filename="packet-{ident}.txt"'},
    )


@app.exception_handler(ValueError)
@app.exception_handler(csv.Error)
@app.exception_handler(UniqueViolation)
async def invalid(request, exc):
    return PlainTextResponse(
        "No changes saved. Check duplicates, HTTPS URLs, state, date, time zone and CSV columns. Go back to correct the form.",
        400,
    )


@app.post("/profile")
def save_profile(request: Request):
    f = request.state.form
    t = f["track"]
    if t not in TRACKS:
        raise ValueError
    facts = {k: f.get(k, "").strip() for k in PROFILE}
    facts["location"] = state(facts["location"].upper())
    with db() as c:
        old = c.execute(
            "SELECT facts FROM profiles WHERE track=%s FOR UPDATE", (t,)
        ).fetchone()
        if old["facts"] != facts:
            c.execute(
                """UPDATE items SET approved=false, revision=revision+1,
                info=info || '{"decision":"Unknown","reason":""}'::jsonb WHERE track=%s""",
                (t,),
            )
        c.execute(
            "UPDATE profiles SET facts=%s,enabled=%s WHERE track=%s",
            (Jsonb(facts), "enabled" in f, t),
        )
    return RedirectResponse("/?message=saved", 303)


@app.post("/import")
def ingest(request: Request):
    f = request.state.form
    if "sample" in f:
        rows = [SANTA_BARBARA]
    elif "file" in f:
        reader = csv.DictReader(
            io.StringIO(f["file"].file.read().decode("utf-8-sig")), strict=True
        )
        if (
            not reader.fieldnames
            or not {"track", "url"} <= set(reader.fieldnames)
            or set(reader.fieldnames) - {"track", *FIELDS}
        ):
            raise ValueError
        rows = []
        for raw in reader:
            if None in raw or None in raw.values():
                raise ValueError
            rows.append(clean(raw))
    else:
        rows = [clean(f)]
    if not rows:
        raise ValueError
    with db() as c:
        if "sample" in f:
            c.execute("UPDATE profiles SET enabled=true WHERE track='scholarship'")
        count = sum(bool(add(c, r)) for r in rows)
    return RedirectResponse(f"/?message=added-{count}-skipped-{len(rows) - count}", 303)


@app.post("/item/{ident}")
def edit(ident: int, request: Request):
    f = request.state.form
    action = f.get("action")
    with db() as c:
        row = item(c, ident)
        rev = int(f["revision"])
        r = row["info"]
        draft = row["draft"]
        approved = False
        manual = row["manual"]
        if action == "review":
            r = clean({**f, "track": row["track"]})
            manual = True
        elif (action == "generate" and not draft) or action == "replace":
            draft = packet(r, row["facts"])
        elif action in ("save", "approve") and draft:
            draft = f["draft"].strip()
            if not draft:
                raise ValueError
            approved = action == "approve"
        else:
            raise HTTPException(400)
        if not c.execute(
            """UPDATE items SET info=%s,link=%s,draft=%s,approved=%s,manual=%s,revision=revision+1
            WHERE id=%s AND revision=%s""",
            (Jsonb(r), canonical(r["url"]), draft, approved, manual, ident, rev),
        ).rowcount:
            raise HTTPException(409, "Listing changed. Reload before editing.")
    return RedirectResponse(f"/item/{ident}", 303)
