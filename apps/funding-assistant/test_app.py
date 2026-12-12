"""Run inside the web container. All writes use a disposable schema."""

import os
import secrets
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

import main
from domain import clean, cutoff, match, packet, reminder
from sources import CA, SANTA_BARBARA, US, california, federal
from storage import daily, db, initialize

NOW = datetime(2028, 1, 1, tzinfo=UTC)


class Rules(unittest.TestCase):
    def test_zones(self):
        r = {"deadline": "2028-07-01 17:00", "zone": "America/Los_Angeles"}
        self.assertEqual(cutoff(r), datetime(2028, 7, 2, tzinfo=UTC))
        self.assertEqual(
            reminder(r, datetime(2028, 7, 1, tzinfo=UTC)), "Due within 24 hours"
        )
        self.assertIsNone(cutoff({**r, "zone": ""}))
        self.assertIsNone(cutoff({**r, "deadline": "2028-07-01"}))
        for gap in ("2028-03-12 02:30", "2028-11-05 01:30"):
            with self.assertRaises(ValueError):
                cutoff({**r, "deadline": gap})

    def test_missing(self):
        self.assertEqual(
            match(SANTA_BARBARA, {"location": "CA"}, NOW)[0], "Missing Information"
        )
        r = clean(
            dict(
                track="business",
                url="https://example.org",
                deadline="2030-01-01 14:30",
                zone="America/New_York",
                state="GA",
                decision="Meets",
                reason="Freelancer",
                evidence="Freelancer required",
                verified="2026-01-01",
            )
        )
        for location, status in [
            ("", "Missing Information"),
            ("CA", "Ineligible"),
            ("GA", "Eligible"),
        ]:
            self.assertEqual(match(r, {"location": location}, NOW)[0], status)
        for policy in ["Unknown", "Restricted", "Prohibited"]:
            self.assertNotIn(
                "Example Studio",
                packet({**r, "policy": policy}, {"background": "Example Studio"}),
            )

    def test_public_feeds(self):
        def respond(req):
            if str(req.url).startswith(CA):
                return httpx.Response(
                    200,
                    json={
                        "result": {
                            "records": [
                                dict(
                                    Status="active",
                                    ApplicantType="Individual",
                                    GrantURL="https://example.org/grant",
                                    Title="Music",
                                    EstAmounts="$50",
                                    ApplicationDeadline="02/01/2028",
                                )
                            ],
                            "total": 1,
                        }
                    },
                )
            self.assertEqual(str(req.url), US)
            self.assertIn(b"posted", req.content)
            return httpx.Response(
                200,
                json={
                    "data": {
                        "oppHits": [dict(title="Arts", id="32", closeDate="01/31/2028")]
                    }
                },
            )

        with httpx.Client(transport=httpx.MockTransport(respond)) as c:
            self.assertEqual(list(california(c))[0]["amount"], "$50")
            self.assertEqual(next(federal(c))["deadline"], "2028-01-31")


class Flow(unittest.TestCase):
    def setUp(self):
        schema = "test_" + secrets.token_hex(10)
        with db() as c:
            c.execute("CREATE SCHEMA " + schema)
        self.addCleanup(self.drop, schema)
        env = patch.dict(os.environ, PGOPTIONS="-c search_path=" + schema, FEEDS="off")
        env.start()
        self.addCleanup(env.stop)
        initialize()
        self.client = TestClient(main.app, base_url="http://localhost")
        self.assertEqual(self.client.get("/").status_code, 401)
        self.client.auth = ("owner", main.password)

    def drop(self, schema):
        with db() as c:
            c.execute("DROP SCHEMA " + schema + " CASCADE")

    def post(self, path, files=None, **data):
        result = self.client.post(path, data=dict(csrf=main.csrf, **data), files=files)
        self.assertEqual(result.status_code, 200, result.text[:160])
        return result.text

    def test_phone_shares_records_without_starting_a_job(self):
        self.post("/import", sample="1")
        with (
            patch.object(main, "phone_ip", "127.0.0.1"),
            patch.object(main, "schedule") as job,
        ):
            with TestClient(main.app, base_url="https://127.0.0.1:8732") as phone:
                self.assertEqual(phone.get("/").status_code, 401)
                phone.auth = ("owner", main.password)
                self.assertEqual(
                    phone.get("/", headers={"host": "untrusted.example"}).status_code,
                    400,
                )
                for view in ("today", "browse", "profile", "add", "packets"):
                    page = phone.get("/?view=" + view)
                    self.assertEqual(page.status_code, 200)
                    self.assertIn("Phone navigation", page.text)
                    self.assertEqual(page.headers["cache-control"], "no-store")
                self.assertIn(SANTA_BARBARA["title"], phone.get("/?view=browse").text)
                self.assertIn('name="csrf"', phone.get("/?view=add").text)
                response = phone.post(
                    "/item/1",
                    data=dict(csrf=main.csrf, revision="1", action="generate"),
                )
                self.assertIn("CHECKLIST", response.text)
                self.assertIn("/item/1#packet", phone.get("/?view=packets").text)
            job.assert_not_called()
        self.assertIn("CHECKLIST", self.client.get("/item/1").text)

    def test_packets_and_duplicates(self):
        self.post(
            "/profile",
            track="business",
            enabled="on",
            location="GA",
            background="Example Studio",
        )
        self.post(
            "/import", files={"file": ("sample.csv", Path("sample.csv").read_bytes())}
        )
        html = self.post(
            "/import",
            url="https://EXAMPLE.org/studio/?utm_medium=test",
            track="business",
        )
        self.assertIn("Added 0 skipped 1", html)
        self.post("/import", sample="1")
        with db() as c:
            items = c.execute("SELECT * FROM items ORDER BY id").fetchall()
        self.assertEqual(len(items), 2)
        self.assertEqual(items[1]["track"], "scholarship")
        for x in items:
            url = f"/item/{x['id']}"
            html = self.post(url, revision="1", action="generate")
            self.assertIn("CHECKLIST", html)
            self.assertIn(
                "Example Studio"
                if x["track"] == "business"
                else "Answer generation withheld",
                html,
            )
            self.post(url, revision="2", action="save", draft="Fake review")
            self.post(url, revision="3", action="approve", draft="Fake review")
            exported = self.client.get(url + "/export").text
            self.assertIn("APPROVED FOR MANUAL REVIEW", exported)
            self.assertIn("Fake review", exported)
        self.post("/profile", track="business", enabled="on", location="CA")
        self.assertIn("UNAPPROVED DRAFT", self.client.get("/item/1/export").text)
        daily()
        daily()
        with db() as c:
            self.assertEqual(
                c.execute("SELECT count(*) AS n FROM runs").fetchone()["n"], 1
            )
            self.assertEqual(
                c.execute(
                    "SELECT notice FROM items WHERE track='scholarship'"
                ).fetchone()["notice"],
                "Verify deadline",
            )

    def test_review_and_approval_stay_local(self):
        self.post(
            "/profile",
            track="creator",
            location="CA",
            enabled="on",
            background="Fictional photographer",
        )
        grant = dict(
            track="creator",
            url="https://example.org/grant",
            apply="https://example.org/apply",
            deadline="2099-01-01 12:00",
            zone="America/Los_Angeles",
            evidence="CA photographers",
            verified="2026-01-01",
            state="CA",
            decision="Meets",
            reason="CA photographer",
            policy="Allowed",
        )
        with patch("socket.create_connection", side_effect=AssertionError) as connect:
            self.post("/import", track="creator", url=grant["url"])
            page = self.post("/item/1", action="review", revision=1, **grant)
            self.assertIn("badge Eligible", page)
            self.post("/item/1", action="generate", revision=2)
            page = self.post(
                "/item/1", action="approve", revision=3, draft="Edited answer"
            )
            self.assertIn('href="https://example.org/apply"', page)
            self.assertNotIn('action="https:', page)
            self.assertEqual(
                self.client.post(
                    "/item/1",
                    data=dict(
                        csrf=main.csrf, action="approve", revision=3, draft="Stale"
                    ),
                ).status_code,
                409,
            )
            connect.assert_not_called()

    def test_no_submit(self):
        self.assertEqual(
            self.client.post("/import", data={"url": "x"}).status_code, 403
        )
        self.post("/import", sample="1")
        for path in ["/submit", "/item/1/submit", "/item/1"]:
            self.assertIn(
                self.client.post(
                    path, data=dict(csrf=main.csrf, action="submit", revision="1")
                ).status_code,
                (400, 404),
            )
        self.assertEqual(
            self.client.post(
                "/import",
                data=dict(csrf=main.csrf, track="creator", url="javascript:alert(1)"),
            ).status_code,
            400,
        )
