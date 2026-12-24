import os
from datetime import UTC, datetime

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from domain import TRACKS, canonical, reminder
from sources import california, collect, federal


def db():
    return psycopg.connect(row_factory=dict_row)


def initialize():
    with db() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS profiles(track text PRIMARY KEY, facts jsonb NOT NULL DEFAULT '{}', enabled boolean);
        CREATE TABLE IF NOT EXISTS items(
          id serial PRIMARY KEY, track text REFERENCES profiles, link text, info jsonb NOT NULL,
          source text, manual boolean, draft text DEFAULT '', approved boolean DEFAULT false,
          revision int DEFAULT 1, notice text DEFAULT '', UNIQUE(track,link));
        CREATE TABLE IF NOT EXISTS runs(day date PRIMARY KEY, status text);
        """)
        for t in TRACKS:
            c.execute(
                "INSERT INTO profiles(track,enabled) VALUES(%s,%s) ON CONFLICT DO NOTHING",
                (t, t != "scholarship"),
            )


def add(c, r, source="Manual"):
    # Imported copies never replace user edits or reviewed facts.
    return c.execute(
        """INSERT INTO items(track,link,info,source,manual) VALUES(%s,%s,%s,%s,%s)
        ON CONFLICT(track,link) DO UPDATE SET info=excluded.info,approved=false,revision=items.revision+1
        WHERE NOT items.manual AND items.source=excluded.source AND items.source!='Manual'
          AND items.info-'verified' IS DISTINCT FROM excluded.info-'verified'
        RETURNING id""",
        (r["track"], canonical(r["url"]), Jsonb(r), source, source == "Manual"),
    ).fetchone()


def daily():
    day = datetime.now(UTC).date()
    with db() as c:
        if c.execute("SELECT day FROM runs WHERE day=%s", (day,)).fetchone():
            return
    messages = []
    if os.getenv("FEEDS", "on") == "on":
        for name, fetch in [("Grants.gov", federal), ("California", california)]:
            try:
                rows = collect(fetch)
                with db() as c:
                    count = sum(bool(add(c, r, name)) for r in rows)
                messages.append(f"{name} · {count} new or changed")
            except Exception:
                messages.append(f"{name} unavailable · previous listings retained")
    else:
        messages.append("Public feeds off")
    with db() as c:
        now = datetime.now(UTC)
        for row in c.execute("SELECT id,info FROM items").fetchall():
            c.execute(
                "UPDATE items SET notice=%s WHERE id=%s",
                (reminder(row["info"], now), row["id"]),
            )
        c.execute(
            "INSERT INTO runs VALUES(%s,%s) ON CONFLICT DO NOTHING",
            (day, " / ".join(messages)),
        )
