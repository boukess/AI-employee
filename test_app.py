import unittest, tempfile,os,sys
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
import engine as e, materials as m, assistant_browser as a
import desktop as d
from playwright.sync_api import sync_playwright

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir=tempfile.TemporaryDirectory()
        cls.old=e.DATA
        cls.p=e.read_profile()
        cls.p["personal_information"].update(name="Taylor",surname="Demo",email="test@example.org",phone="555-555-0100",portfolio="",linkedin="")
        cls.p["custom_pdf"]=""
        cls.p["locations"]=["Atlanta"]
        cls.p["targets"]=[]
        cls.p["blocked"]=[]
        cls.p["remote"]=True
        cls.p["boards"]=["greenhouse/discord"]
        e.DATA=m.DATA=Path(cls.dir.name)
        e.PROFILE=e.DATA/"profile.yaml"
        e.write_profile(cls.p)
        cls.base=dict(company="Discord",title="Frontend Developer Intern",location="Remote, US",description="reactjs javascript css HTML",source="greenhouse/discord",url="https://job-boards.greenhouse.io/discord/jobs/1234567")
        cls.app=d.QApplication.instance() or d.QApplication([])
    @classmethod
    def tearDownClass(cls):
        e.DATA=m.DATA=cls.old
        e.PROFILE=e.DATA/"profile.yaml"
        cls.dir.cleanup()
    def setUp(self):
        self.db=e.connect()
        with self.db:
            self.db.execute("DELETE FROM base_pay")
            self.db.execute("DELETE FROM jobs")
            self.id=e.put(self.db,self.base)
        self.j=e.get_jobs(self.db,self.p)[0]
    def tearDown(self): self.db.close()
    def test_base_pay(self):
        import pay
        for text,group in [
            ("$20/hour plus medical coverage",3),("$20.01 per hour. No benefits.",1),
            ("$19 to $28 an hour plus commission",3),("$21-$25/hr, no perks",1),
            ("$41,600/year",3),("$41,601 per year",1),
            ("$50K-$65K base + variable",1),("Salary: $60,000 - $80,000",1),
            ("Up to $35/hour",2),("OTE $80,000/year",2),
            ("$18/hr base with $28/hr OTE",3),("CAD $29/hr",2),
            ("Stipend $25/hour",2),("Health, dental and 401k",2)]:
            with self.subTest(text=text):
                row=pay.annotate(dict(description=text))
                self.assertEqual(row['pay_group'],group)
                self.assertFalse(row['pay_verified'])
    def test_external_refresh_and_pay(self):
        w=d.Main()
        try:
            e.verify_pay(self.db,self.j,21.50)
            w.refresh_external()
            w.pay_filter.setCurrentIndex(4)
            self.assertTrue(w.current()["pay_verified"])
            with self.db:e.put(self.db,dict(self.base,description="$19/hour"))
            w.refresh_external()
            self.assertFalse(w.visible)
            w.pay_filter.setCurrentIndex(3)
            self.assertEqual(w.current()["hourly"],19)
            e.change(self.db,self.id,"Applied")
            w.refresh_external()
            w.navigate("Applications")
            self.assertEqual(w.current()["id"],self.id)
        finally:w.close()
    def test_scheduled_record(self):
        import job_sources as f
        job=dict(self.base,company="Sample",url="https://app.joinhandshake.com/jobs/123",source="Handshake")
        with self.assertRaises(ValueError): f.record_lead(self.db,job,"test",20)
        ident=f.record_lead(self.db,job,"No perks",21)
        row=next(x for x in e.get_jobs(self.db,self.p) if x["id"]==ident)
        self.assertTrue(row["pay_verified"])
        e.change(self.db,ident,"Applied","Employer confirmed")
        with self.assertRaises(ValueError):
            f.record_lead(self.db,dict(job,url="https://www.linkedin.com/jobs/view/123/"),"duplicate",22)
        self.assertEqual(f.find_existing(self.db,job)["status"],"Applied")
    def test_nationwide_boards(self):
        import job_sources as f
        self.assertIn("geoId=103644278",f.search_url("LinkedIn","sales"))
        self.assertIn("remoteWork=remote",f.search_url("Handshake","support"))
        self.assertEqual(f.canonical("https://app.joinhandshake.com/job-search/123?query=sales")[1],"https://app.joinhandshake.com/jobs/123")
        self.assertEqual(f.canonical("https://to.indeed.com/abc123")[0],"Indeed")

    def test_sources(self):
        self.assertGreater(len(e.registry()),1000)
        self.assertIn("React",self.j["matches"])
        self.assertIn("frontend",self.j["slug"])
        self.assertIn("experience_details",e.read_profile())
        e.exchange(e.DATA,[self.j])
        self.assertEqual(e.json.loads((e.DATA/"jobs.json").read_text())["jobs"][0]["title"],self.j["title"])
    def test_match(self):
        for k,v in [("location","Remote - France"),("title","Registered Nurse")]:
            self.assertIsNone(e.evaluate(dict(self.base,**{k:v}),self.p))
        self.assertLess(e.evaluate(dict(self.base,title="Senior Frontend Engineer"),self.p)["score"],self.j["score"])
        self.assertEqual(e.evaluate(dict(self.base,title="Operations Associate",description="Order picking"),self.p)["track"],"Retail & logistics")
    def test_job_sources(self):
        import job_sources as feeds
        self.assertEqual(feeds.canonical("https://sample.joinhandshake.com/stu/jobs/123?ref=mail")[0],"Handshake")
        self.assertFalse(feeds.canonical("https://indeed.com.invalid/viewjob?jk=0123456789abcdef"))
        data="Frontend Engineer\nExample\nRemote US\nView job: https://www.linkedin.com/comm/jobs/view/123456/?track=remove\nSales Representative\nExample - Remote\nhttps://www.indeed.com/jobs?jk=0123456789abcdef"
        jobs=list(feeds.alerts(data))
        self.assertEqual(feeds.insert(self.db,self.p,jobs),2)
        self.assertEqual(feeds.insert(self.db,self.p,jobs),0)
        self.assertNotIn("track",jobs[0]["url"])
    def test_remote_only(self):
        for loc in ("Atlanta, GA","Boston","Detroit","Remote US / Hybrid","USA, on-site","USA","Distributed, US","Remote - France"):
            self.assertIsNone(e.evaluate(dict(self.base,location=loc),self.p),loc)
        for loc in ("Remote","Remote, US","Atlanta, GA - Remote","Fully remote","Worldwide • Remote",
                    "Remote - Dallas, TX","Remote, New York","Remote - Michigan","Portland, OR • Remote","Remote - Washington, DC"):
            self.assertTrue(e.evaluate(dict(self.base,location=loc),self.p),loc)
        for desc in ("This role is hybrid.","Office attendance required","In the office 2 days per week","Not a remote role","In-person onboarding required","#LI-Hybrid","Travel to customer sites","The position requires travel up to 40%","In-person collaboration once a month"):
            self.assertFalse(e.remote_only(dict(self.base,description=desc)),desc)
        self.assertFalse(e.remote_only(dict(self.base,workplace="OnSite")))
        self.assertFalse(e.remote_only(dict(self.base,is_remote=False)))
    def test_remote_change(self):
        from unittest.mock import patch
        e.change(self.db,self.id,"Queued")
        with patch.object(e,"fetch",return_value=[dict(self.base,location="Atlanta, GA")]):
            e.scan(self.p,lambda x:None)
        self.assertFalse(e.get_jobs(self.db,self.p))
        e.change(self.db,self.id,"Applied")
        self.assertEqual(e.get_jobs(self.db,self.p)[0]["status"],"Applied")
    def test_preserve(self):
        e.change(self.db,self.id,"Applied")
        with self.db: e.put(self.db,dict(self.base,url=self.j["url"]+"?ref=test"))
        self.assertEqual([j["status"] for j in e.get_jobs(self.db,self.p)],["Applied"])
    def test_template(self):
        for track in e.TRACKS:
            j=dict(self.j,track=track)
            path=m.packet(j,self.p)
            reader=m.PdfReader(path)
            self.assertEqual(len(reader.pages),1)
            text=reader.pages[0].extract_text()
            self.assertIn("Taylor Demo",text)
            self.assertNotIn("5+ years",text)
            self.assertIn("Discord",m.letter(j,self.p))
        p=dict(self.p)
        self.assertGreater(m.import_pdf(path,p),0)
        self.assertEqual(m.packet(self.j,p).read_bytes(),(e.DATA/"original.pdf").read_bytes())
    def test_manual(self):
        self.assertFalse(a.supported(dict(self.j,source="Manual")))
        self.assertFalse(a.supported(dict(self.j,url=self.j["url"].replace("discord","other"))))
        with self.assertRaises(ValueError): e.validate("file:///personal")
    def test_scan(self):
        from unittest.mock import patch
        with patch.object(e,"fetch",return_value=[]):
            e.scan(self.p,lambda x:None)
        self.assertEqual(e.get_jobs(self.db,self.p)[0]["status"],"Expired")
        with patch.object(e,"fetch",return_value=[dict(self.base)]):
            e.scan(self.p,lambda x:None)
        self.assertEqual(e.get_jobs(self.db,self.p)[0]["status"],"Inbox")
    def test_night_home(self):
        from PySide6.QtTest import QTest
        d.theme(self.app)
        w=d.Main()
        try:
            w.show()
            for width,height in ((960,635),(2483,703)):
                w.resize(width,height)
                self.app.processEvents()
                self.assertTrue(w.landing.isVisible())
                self.assertTrue(w.landing.rect().contains(w.landing.cta.geometry()))
                self.assertFalse(w.grab().isNull())
            self.assertEqual(w.landing.count,1)
            w.landing.cta.click()
            self.assertTrue(w.desk.isVisible())
            w.brand.click()
            w.query.setFocus()
            QTest.keyClicks(w.query,"discord")
            self.assertTrue(w.desk.isVisible())
            self.assertEqual(len(w.visible),1)
            w.bookmark.click()
            self.assertEqual(w.view,"Saved")
            w.brand.click()
            self.assertEqual(w.query.text(),"")
            w.find.click()
            self.assertEqual(w.view,"Discover")
            self.assertIn("Remote only",w.meta.text())
        finally:
            w.close()
    def test_desktop(self):
        w=d.Main()
        w.show()
        self.app.processEvents()
        self.assertEqual(len(w.visible),1)
        w.move("Queued")
        w.navigate("Apply queue")
        self.assertEqual(w.current()["status"],"Queued")
        w.query.setText("zzzz")
        self.assertFalse(w.visible)
        w.reset()
        self.assertEqual(w.current()["title"],self.base["title"])
        prof=d.Profile(w)
        boards=d.BoardDialog(w)
        self.assertTrue(boards.list.count())
        prof.close()
        boards.close()
        w.close()
    def test_browser(self):
        # Every browser request is fulfilled in memory. No live posting is contacted.
        path=m.packet(self.j,self.p)
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel="chrome",headless=True)
            for provider,host,suffix,fields in [
                ("greenhouse","job-boards.greenhouse.io","jobs/1234567",'<input id="first_name"><input id="last_name"><input id="email"><input id="resume" type="file">'),
                ("lever","jobs.lever.co","a"*32+"/apply",'<input name="name"><input name="email" type="email"><input name="resume" type="file">'),
                ("ashby","jobs.ashbyhq.com","b"*32+"/application",'<input id="_systemfield_name"><input id="_systemfield_email"><input type="file" id="_systemfield_resume">')]:
                page=b.new_page()
                j=dict(self.j,url=f"https://{host}/discord/{suffix}",source=provider+"/discord")
                def fake(route):
                    route.fulfill(content_type="text/html",body="<h1>Frontend Developer Intern</h1>"+fields+
                    """<button onclick="document.body.innerHTML='<p>Thank you for applying</p>'">Submit Application</button>""")
                page.route("**/*",fake)
                page.goto(j["url"])
                a.fill(page,j,self.p,path)
                self.assertEqual(page.locator("input[type=file]").evaluate("x=>x.files.length"),1)
                self.assertTrue(a.auto_ready(page,j))
                page.evaluate("""document.body.insertAdjacentHTML('beforeend','<input required id="citizenship">')""")
                self.assertFalse(a.auto_ready(page,j))
                page.evaluate("document.querySelector('#citizenship').remove()")
                self.assertEqual(a.submit(page,j)[0],"Applied")
                page.close()
            b.close()

if __name__=="__main__": unittest.main(verbosity=2)

