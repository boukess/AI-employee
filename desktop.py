"""CareerDesk • Windows desktop application"""
import copy
import json
import os
import sqlite3
import sys
import traceback
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
import engine as e
import materials as m
import assistant_browser as browser
import job_sources as feeds

from night import STYLE, Choice, Landing, Sky, glyph, theme

def label(text="",style="",wrap=False):
    x=QLabel()
    x.setTextFormat(Qt.PlainText)
    x.setText(text)
    x.setObjectName(style)
    x.setWordWrap(wrap)
    return x

def button(text,fn,style=""):
    x=QPushButton(text)
    x.setObjectName(style)
    x.setCursor(Qt.PointingHandCursor)
    x.clicked.connect(lambda:fn())
    x.setAutoDefault(False)
    return x

def combo(values):
    w=Choice()
    w.addItems(values)
    return w

def line(*items):
    h=QHBoxLayout()
    h.setSpacing(8)
    for i in items:
        if i is None: h.addStretch()
        elif isinstance(i,QLayout): h.addLayout(i)
        else: h.addWidget(i)
    return h

def stack(parent,margin=0,gap=10):
    v=QVBoxLayout(parent)
    v.setContentsMargins(margin,margin,margin,margin)
    v.setSpacing(gap)
    return v

def open_file(path):
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        raise ValueError(f"Cannot open {path}")

class Card(QStyledItemDelegate):
    def sizeHint(self,*args): return QSize(260,108)
    def paint(self,q,o,index):
        j=index.data(Qt.UserRole)
        q.save()
        q.setRenderHint(QPainter.Antialiasing)
        r=o.rect.adjusted(1,2,-6,-6)
        sel=bool(o.state & QStyle.State_Selected)
        q.setBrush(QColor("#1b2439" if sel else "#10131d"))
        q.setPen(QPen(QColor("#91abdb" if sel else "#2b3040"),1.6 if sel else 1))
        q.drawRoundedRect(r,11,11)
        def write(x,y,width,s,sz,color,bold=False):
            f=QFont("Segoe UI")
            f.setPixelSize(sz)
            if bold: f.setWeight(QFont.DemiBold)
            q.setFont(f)
            q.setPen(QColor(color))
            q.drawText(r.x()+x,r.y()+y,QFontMetrics(f).elidedText(s,Qt.ElideRight,width))
        w=r.width()
        write(16,25,w-90,j["company"],13,"#b5cafa",True)
        write(16,50,w-84,j["title"],16,"#f6f7fc",True)
        rate=j["pay_label"].split(" · ")[-1]
        write(16,73,w-82,rate+"   ·   "+j["location"].replace("\t"," "),13,"#b8c2d9")
        write(16,90,w-26,j["source"].split("/")[0].title()+"    ·    "+j["status"]+("    ·    Autofill" if browser.supported(j) else ""),11,"#939fbb")
        center=QPoint(r.right()-34,r.y()+36)
        q.setBrush(Qt.NoBrush)
        q.setPen(QPen(QColor("#323a4c"),3))
        q.drawEllipse(center,20,20)
        color="#c1d7ff" if j["score"]>=75 else "#93aada"
        q.setPen(QPen(QColor(color),3,Qt.SolidLine,Qt.RoundCap))
        q.drawArc(QRect(center.x()-20,center.y()-20,40,40),90*16,-int(57.6*j["score"]))
        write(w-44,41,30,str(j["score"]),14,color,True)
        q.restore()

class Work(QThread):
    progress=Signal(str)
    def __init__(self,fn):
        super().__init__()
        self.fn=fn
    def run(self):
        try: self.result=self.fn(self.progress.emit,self.isInterruptionRequested)
        except Exception as ex: self.result="Stopped • "+str(ex)[:240]

class BoardDialog(QDialog):
    def __init__(self,main):
        super().__init__(main)
        self.setWindowTitle("Employer directory")
        self.resize(680,600)
        v=stack(self,22)
        self.keys=set(e.selected(main.p))
        self.scans={r["source"]:r for r in main.db.execute("SELECT * FROM scans")}
        self.head=label("","job")
        v.addWidget(self.head)
        v.addWidget(label(f"{len(e.registry()):,} boards from Career Ops   ·   CC BY 4.0   ·   Click a checkbox to include a board.","sub",True))
        self.search=QLineEdit()
        self.search.setPlaceholderText("Look up a company or job platform")
        self.active=QCheckBox("Selected only")
        self.active.setChecked(True)
        v.addLayout(line(self.search,self.active))
        self.list=QListWidget()
        self.list.setObjectName("plain")
        v.addWidget(self.list)
        self.list.itemChanged.connect(self.toggle)
        self.search.textChanged.connect(self.refresh)
        self.active.clicked.connect(self.refresh)
        v.addLayout(line(button("Restore defaults",self.reset),None,button("Cancel",self.reject),button("Save boards",self.accept,"primary")))
        self.refresh()
    def reset(self):
        self.keys=set(e.defaults())
        self.refresh()
    def toggle(self,item):
        k=item.data(Qt.UserRole)
        (self.keys.add if item.checkState()==Qt.Checked else self.keys.discard)(k)
        self.head.setText(f"{len(self.keys)} boards selected")
    def refresh(self):
        self.list.blockSignals(True)
        self.list.clear()
        q=self.search.text().lower()
        for k,(ats,slug,name) in e.registry().items():
            if self.active.isChecked() and k not in self.keys: continue
            if q not in (name+" "+k).lower(): continue
            r=self.scans.get(k)
            info="" if not r else "    ·    "+(r["error"] or str(r["count"])+" matches")+"   "+r["stamp"].replace("T"," ")
            item=QListWidgetItem(name+"    /    "+ats.title()+info)
            item.setData(Qt.UserRole,k)
            item.setCheckState(Qt.Checked if k in self.keys else Qt.Unchecked)
            self.list.addItem(item)
            if self.list.count()>=600: break
        self.list.blockSignals(False)
        self.head.setText(f"{len(self.keys)} boards selected")

class Profile(QDialog):
    def __init__(self,main):
        super().__init__(main)
        self.setWindowTitle("Profile and search")
        self.resize(740,650)
        self.p=copy.deepcopy(main.p)
        self.newfile=None
        v=stack(self,22,14)
        v.addWidget(label("Profile & search","job"))
        tabs=QTabWidget()
        v.addWidget(tabs)
        basics=QWidget()
        f=QFormLayout(basics)
        f.setVerticalSpacing(10)
        self.fields={}
        for key,val in self.p["personal_information"].items():
            self.fields[key]=QLineEdit(val)
            f.addRow(key.title(),self.fields[key])
        self.file=label(self.p.get("custom_pdf") or "Tailored PDF from your work history","sub",True)
        f.addRow("Résumé",self.file)
        f.addRow(line(button("Use my PDF",self.choose),button("Use tailored PDF",self.restore),None))
        f.addRow(label("An imported PDF is attached unchanged. Matching uses recognized skills from the file. Keep contact details and work history current for form filling and letters.","sub",True))
        tabs.addTab(basics,"Application")
        screening=QWidget()
        sf=QFormLayout(screening)
        prefs=self.p.get("preferences",{})
        self.answers={}
        for key,title in [("pronouns","Pronouns"),("gender","Gender"),("veteran","US veteran"),("authorized_us","US work authorization"),("requires_sponsorship","Visa sponsorship needed")]:
            val=prefs.get(key)
            if key in ("pronouns","gender"):
                widget=QLineEdit(val or "")
            else:
                widget=combo(["Leave blank","Yes","No"])
                widget.setCurrentIndex(1 if val is True else 2 if val is False else 0)
            self.answers[key]=widget
            sf.addRow(title,widget)
        sf.addRow(label("Required demographic questions only. Optional disclosures stay blank. Review screening answers before submitting.","sub",True))
        sf.addRow(label("Teach CareerDesk additional questions. Enter one question = answer per line. Use only answers that apply to every employer. Never enter passwords or identification numbers.","sub",True))
        self.examples=QPlainTextEdit("\n".join(f"{q} = {a}" for q,a in prefs.get("screening_examples",{}).items()))
        sf.addRow(self.examples)
        tabs.addTab(screening,"Screening")
        filters=QWidget()
        f=QFormLayout(filters)
        f.setVerticalSpacing(18)
        f.addRow(label("Remote only   •   US, global or unspecified location","tag",True))
        f.addRow(label("Hybrid and onsite jobs are excluded. Check state restrictions before applying. Separate items below with commas.","sub",True))
        for k,title in [("targets","Extra job titles"),("blocked","Exclude companies or titles"),("skills","Additional skills")]:
            self.fields[k]=QPlainTextEdit(", ".join(self.p[k]))
            self.fields[k].setFixedHeight(74)
            f.addRow(title,self.fields[k])
        tabs.addTab(filters,"Search filters")
        history=QWidget()
        h=stack(history,10)
        self.role=combo([i["company"] for i in self.p["experience_details"]])
        self.editor=QStackedWidget()
        self.role.currentIndexChanged.connect(self.editor.setCurrentIndex)
        h.addWidget(self.role)
        h.addWidget(self.editor)
        self.jobs=[]
        for job in self.p["experience_details"]:
            panel=QWidget()
            form=QFormLayout(panel)
            boxes={}
            for k in ("position","company","location","employment_period"):
                boxes[k]=QLineEdit(job[k])
                form.addRow(k.replace("_"," ").title(),boxes[k])
            boxes["skills_acquired"]=QPlainTextEdit(", ".join(job["skills_acquired"]))
            boxes["skills_acquired"].setFixedHeight(68)
            form.addRow("Skills",boxes["skills_acquired"])
            boxes["bullets"]=QPlainTextEdit("\n".join(b["responsibility"] for b in job["key_responsibilities"]))
            form.addRow("One bullet per line",boxes["bullets"])
            self.jobs.append(boxes)
            self.editor.addWidget(panel)
        tabs.addTab(history,"Work history")
        v.addLayout(line(button("Open local data",lambda:open_file(e.DATA)),None,button("Cancel",self.reject),button("Save changes",self.save,"primary")))
    def choose(self):
        file,_=QFileDialog.getOpenFileName(self,"Select résumé","","PDF (*.pdf)")
        if file:
            self.newfile=file
            self.file.setText(Path(file).name)
    def restore(self):
        self.newfile=None
        self.p["custom_pdf"]=""
        self.file.setText("Tailored PDF from your work history")
    def save(self):
        def csv(field): return [x.strip() for x in field.toPlainText().split(",") if x.strip()]
        try:
            p=self.p
            prefs=p.setdefault("preferences",{})
            for key,widget in self.answers.items():
                prefs[key]=widget.text().strip() if isinstance(widget,QLineEdit) else [None,True,False][widget.currentIndex()]
            examples={}
            for row in self.examples.toPlainText().splitlines():
                if not row.strip(): continue
                q,sep,a=row.partition("=")
                if not q.strip() or not a.strip(): raise ValueError("Use question = answer on each screening line.")
                examples[q.strip()]=a.strip()
            prefs["screening_examples"]=examples
            for k,field in self.fields.items():
                if k in p["personal_information"]: p["personal_information"][k]=field.text().strip()
                else: p[k]=csv(field)
            c=p["personal_information"]
            if not c["name"] or not c["surname"] or "@" not in c["email"]: raise ValueError("Check name and email.")
            for job,boxes in zip(p["experience_details"],self.jobs):
                for k in ("position","company","location","employment_period"): job[k]=boxes[k].text().strip()
                job["skills_acquired"]=csv(boxes["skills_acquired"])
                bullets=[{"responsibility":x.strip()} for x in boxes["bullets"].toPlainText().splitlines() if x.strip()]
                if len(bullets)<2: raise ValueError("Each position needs at least two accomplishments.")
                job["key_responsibilities"]=bullets
            if self.newfile: m.import_pdf(self.newfile,p)
            elif p.get("custom_pdf"):
                old=p["custom_pdf"]
                m.import_pdf(e.DATA/"original.pdf",p)
                p["custom_pdf"]=old
            e.write_profile(p)
            self.accept()
        except Exception as ex: QMessageBox.warning(self,"Profile",str(ex))


VIEWS={
    "Discover":["Inbox"],
    "Saved":["Saved"],
    "Apply queue":["Queued"],
    "Needs review":["Review","Check receipt"],
    "Applications":["Applied","Interview","Offer","Closed"],
    "Archive":["Hidden","Expired"]
}

class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CareerDesk")
        self.setWindowIcon(QIcon(glyph("brand",64)))
        self.resize(1380,850)
        self.setMinimumSize(960,630)
        self.db=e.connect()
        self.p=e.read_profile()
        self.view="Discover"
        self.worker=None
        self.mode=""
        host=QWidget()
        self.setCentralWidget(host)
        outer=stack(host,0,0)
        header=QFrame()
        header.setObjectName("header")
        header.setFixedHeight(62)
        headerLayout=QHBoxLayout(header)
        headerLayout.setContentsMargins(28,0,28,0)
        top=QWidget()
        top.setMaximumWidth(1210)
        top.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
        headerLayout.addWidget(top)
        bar=QHBoxLayout(top)
        bar.setContentsMargins(0,0,0,0)
        bar.setSpacing(9)
        self.brand=button("CAREERDESK",self.home,"brand")
        self.brand.setIcon(self.windowIcon())
        self.brand.setIconSize(QSize(34,34))
        self.brand.setToolTip("Home")
        bar.addWidget(self.brand)
        self.query=QLineEdit()
        self.query.setObjectName("query")
        self.query.setFixedHeight(40)
        self.query.setPlaceholderText("Search remote jobs, companies or skills")
        self.query.setAccessibleName("Search jobs")
        self.query.setClearButtonEnabled(True)
        def tool(icon,tip,command):
            b=button("",command,"searchButton" if icon=="search" else "tool")
            b.setFixedSize(50 if icon=="search" else 40,40)
            b.setIcon(QIcon(glyph(icon)))
            b.setIconSize(QSize(20,20))
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            return b
        self.find=tool("search","Show results",self.show_results)
        searchline=line(self.query,self.find)
        searchline.setSpacing(0)
        bar.addLayout(searchline,1)
        bar.addSpacing(1)
        self.bookmark=tool("saved","Saved jobs",lambda:self.navigate("Saved"))
        bar.addWidget(self.bookmark)
        self.options=tool("menu","Menu",self.open_menu)
        bar.addWidget(self.options)
        self.menu=QMenu(self)
        self.person=self.menu.addAction("")
        self.person.setEnabled(False)
        self.menu.addSeparator()
        self.menu.addAction("Home",self.home)
        for k in VIEWS:
            self.menu.addAction(k,lambda checked=False,key=k:self.navigate(key))
        self.menu.addSeparator()
        self.config=self.menu.addAction("Profile && search",self.profile)
        self.sources=self.menu.addAction("Employer boards",self.boards)
        self.platforms=self.menu.addAction("Job platforms and alerts",self.platform_dialog)
        self.integrate=self.menu.addAction("Local integrations",self.integrations)
        outer.addWidget(header)
        self.pages=QStackedWidget()
        outer.addWidget(self.pages,1)
        self.landing=Landing()
        self.landing.explore.connect(self.show_results)
        self.pages.addWidget(self.landing)
        self.desk=Sky()
        self.pages.addWidget(self.desk)
        frame=QHBoxLayout(self.desk)
        frame.setContentsMargins(24,0,24,8)
        body=QWidget()
        body.setMaximumWidth(1440)
        body.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        frame.addWidget(body)
        v=stack(body,0,10)
        self.nav={}
        tabs=line()
        tabs.setSpacing(6)
        for key in VIEWS:
            b=button(key,lambda k=key:self.navigate(k),"nav")
            b.setCheckable(True)
            self.nav[key]=b
            tabs.addWidget(b)
        tabs.addStretch()
        v.addLayout(tabs)
        self.query.returnPressed.connect(self.show_results)
        self.query.textEdited.connect(self.enter_search)
        QShortcut(QKeySequence.Find,self,activated=self.focus_search)
        QShortcut(QKeySequence("Alt+Home"),self,activated=self.home)
        self.title=label("Discover","title")
        self.meta=label("","sub")
        self.scan=button("Scan jobs",self.search,"primary")
        self.add=button("+ Add job",self.add_job)
        self.batch=button("Start queue",self.start_queue,"primary")
        v.addLayout(line(self.title,None,self.meta,self.add,self.batch,self.scan))
        self.track=combo(["All fields",*e.TRACKS,"Custom","Other"])
        self.score=combo(["All scores","75+ score","60+ score","45+ score"])
        self.kind=combo(["All forms","Autofill","Manual"])
        self.sort=combo(["Best match","Recently found","Company"])
        self.pay_filter=combo(["All pay","Above $20/hr","Check pay","$20/hr or less","Verified above $20/hr"])
        self.board_filter=combo(["All sources","LinkedIn","Indeed","Handshake","Employer feeds","Manual"])
        self.pay_filter.setToolTip("Minimum posted pay, annualized at 2,080 hours. Confirm base pay before applying.")
        v.addLayout(line(self.pay_filter,self.board_filter,label("Benefits optional   ·   Base pay above $20/hr","sub"),None))
        self.multi=button("Queue results",self.queue_results)
        self.prepare=button("Prepare all files",self.prepare_files)
        self.count=label("","sub")
        self.refresh=button("Reset filters",self.reset)
        v.addLayout(line(self.track,self.score,self.kind,self.sort,None,self.refresh,self.multi,self.prepare))
        split=QSplitter()
        split.setHandleWidth(10)
        v.addWidget(split,1)
        self.list=QListWidget()
        self.list.setMinimumWidth(300)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setItemDelegate(Card(self.list))
        self.list.setUniformItemSizes(True)
        split.addWidget(self.list)
        self.right=QStackedWidget()
        self.right.setMinimumWidth(508)
        split.addWidget(self.right)
        split.setSizes([430,650])
        panel=QFrame()
        panel.setObjectName("sheet")
        self.right.addWidget(panel)
        empty=label("No jobs in this view.\nTry resetting the filters or scanning more employers.","sub",True)
        empty.setAlignment(Qt.AlignCenter)
        self.right.addWidget(empty)
        detail=stack(panel,17,7)
        self.source=label("","cap")
        self.state=combo(e.STATES)
        self.hidejob=button("Hide",lambda:self.move("Hidden"))
        detail.addLayout(line(self.source,None,self.hidejob,self.state))
        self.pay_info=label("","company")
        self.pay_edit=button("Verify pay",self.set_pay)
        detail.addLayout(line(self.pay_info,None,self.pay_edit))
        self.jobtitle=label("","job",True)
        self.employer=label("","company",True)
        self.match=label("","tag",True)
        self.warn=label("","warn",True)
        for item in (self.jobtitle,self.employer,self.match,self.warn):
            detail.addWidget(item)
        tabs=QTabWidget()
        self.content=[]
        for key in ("Posting","Cover letter","Details"):
            item=QTextEdit()
            item.setReadOnly(True)
            item.setObjectName("read")
            item.setAcceptRichText(False)
            tabs.addTab(item,key)
            self.content.append(item)
        detail.addWidget(tabs,1)
        self.savejob=button("Save",lambda:self.move("Saved"))
        self.queue=button("Queue",lambda:self.move("Queued"))
        self.pdf=button("Résumé",self.preview)
        self.pdf.setToolTip("Preview résumé PDF")
        self.link=button("Open posting",self.open_url)
        self.apply=button("Autofill",lambda:self.start([self.current()]),"primary")
        detail.addLayout(line(self.pdf,self.link,None,self.savejob,self.queue,self.apply))
        self.status=label("","sub",True)
        self.status.setMinimumHeight(26)
        self.status.setMaximumHeight(64)
        self.stop=button("Stop",self.abort)
        self.stop.hide()
        self.status.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        footer=line(self.count,self.status,self.stop)
        footer.setStretch(1,1)
        v.addLayout(footer)
        self.list.currentRowChanged.connect(self.detail)
        self.state.activated.connect(lambda _:self.move(self.state.currentText()))
        self.query.textChanged.connect(self.render)
        self.filters=(self.track,self.score,self.kind,self.sort,self.pay_filter,self.board_filter)
        for w in self.filters: w.currentIndexChanged.connect(self.render)
        self.reload()
        self.status.setText("Check the employer’s location requirements before applying.")
        self.sync_timer=QTimer(self)
        self.sync_timer.timeout.connect(self.refresh_external)
        self.sync_timer.start(15000)
    def refresh_external(self):
        if self.worker or QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return
        try:
            if self.db.execute("PRAGMA data_version").fetchone()[0] != self.data_version:
                self.reload()
        except sqlite3.OperationalError:
            self.data_version=None
            self.status.setText("Could not refresh jobs. Retrying in 15 seconds.")
    def reload(self):
        self.data_version=self.db.execute("PRAGMA data_version").fetchone()[0]
        self.rows=e.get_jobs(self.db,self.p)
        self.person.setText(m.name(self.p))
        self.landing.set_count(sum(j["status"]=="Inbox" for j in self.rows))
        self.render()
    def home(self):
        if self.worker: return
        self.view="Discover"
        self.reset()
        self.pages.setCurrentWidget(self.landing)
        self.query.clearFocus()
    def open_menu(self):
        self.menu.popup(self.options.mapToGlobal(QPoint(self.options.width()-self.menu.sizeHint().width(),self.options.height()+6)))
    def show_results(self):
        self.pages.setCurrentWidget(self.desk)
        self.render()
    def enter_search(self,*_):
        if self.pages.currentWidget()==self.landing:
            self.pages.setCurrentWidget(self.desk)
    def focus_search(self):
        self.query.setFocus()
        self.query.selectAll()
    def navigate(self,k):
        self.pages.setCurrentWidget(self.desk)
        self.view=k
        self.reset()
        self.render()
    def reset(self):
        self.query.clear()
        for w in self.filters: w.setCurrentIndex(0)
    def render(self,*_):
        previous=self.current() if hasattr(self,"visible") else None
        self.title.setText(self.view.upper())
        self.batch.setVisible(self.view=="Apply queue")
        self.prepare.setVisible(self.view=="Apply queue")
        self.multi.setVisible(self.view in ("Discover","Saved"))
        self.meta.setText(f"Remote only   ·   {len(e.selected(self.p))} boards")
        for k,b in self.nav.items():
            b.setChecked(k==self.view)
            n=sum(j["status"] in VIEWS[k] for j in self.rows)
            b.setText(k+"   "+str(n))
        query=self.query.text().casefold().split()
        threshold=[0,75,60,45][self.score.currentIndex()]
        rows=[]
        for j in self.rows:
            if j["status"] not in VIEWS[self.view] or j["score"]<threshold: continue
            band=self.pay_filter.currentIndex()
            if band==4 and not j["pay_verified"]: continue
            if 0<band<4 and band!=j["pay_group"]: continue
            source=j["source"]
            if source.split("/")[0].lower() in ("lever","greenhouse","ashby"): source="Employer feeds"
            if self.board_filter.currentIndex() and source!=self.board_filter.currentText(): continue
            if self.track.currentIndex() and j["track"]!=self.track.currentText(): continue
            if self.kind.currentIndex() and browser.supported(j)!=(self.kind.currentIndex()==1): continue
            if query:
                haystack=" ".join([j["title"],j["company"],j["location"],j["status"],*j["matches"]]).casefold()
                if not all(s in haystack for s in query): continue
            rows.append(j)
        if self.sort.currentIndex()==1: rows.sort(key=lambda j:j["first"],reverse=True)
        if self.sort.currentIndex()==2: rows.sort(key=lambda j:j["company"].lower())
        self.visible=rows
        self.count.setText(f"{len(rows)} results     /     {sum(browser.supported(j) for j in rows)} with autofill")
        self.list.blockSignals(True)
        self.list.clear()
        for j in rows:
            item=QListWidgetItem()
            item.setData(Qt.UserRole,j)
            item.setToolTip(j["title"]+"\n"+j["company"]+"\n"+j["pay_label"])
            self.list.addItem(item)
        self.list.blockSignals(False)
        self.list.setCurrentRow(next((i for i,j in enumerate(rows) if previous and j["id"]==previous["id"]),0))
        if not rows: self.detail(-1)
    def current(self):
        n=self.list.currentRow()
        return self.visible[n] if 0<=n<len(self.visible) else None
    def set_pay(self):
        j=self.current()
        if self.worker or not j:return
        value,ok=QInputDialog.getText(self,"Verify base pay",
            "Enter the lowest guaranteed USD hourly rate from the employer.\n"
            "Exclude bonuses, commissions and benefits. For a full-time salary,\n"
            "enter the annual amount followed by /yr. Leave blank to reset.")
        if not ok:return
        import re
        s=value.strip().lower().replace("$","").replace(",","")
        if s and not re.fullmatch(r"\d+(?:\.\d{1,2})?(?:/yr|/hr)?",s):
            QMessageBox.warning(self,"Pay","Use 21.50 or 52000/yr.")
            return
        rate=float(s.split("/")[0])/(2080 if s.endswith("/yr") else 1) if s else None
        if rate is not None and rate>=10000:
            QMessageBox.warning(self,"Pay","Use /yr for annual salaries.")
            return
        e.verify_pay(self.db,j,rate)
        self.reload()
    def detail(self,_):
        j=self.current()
        self.right.setCurrentIndex(0 if j else 1)
        if not j: return
        self.pay_info.setText(j["pay_label"]+("   ·   Below target" if j["pay_group"]==3 else ""))
        self.state.setCurrentText(j["status"])
        self.source.setText(j["source"].split("/")[0].upper()+"   /   "+str(j["score"])+" FIT")
        self.jobtitle.setText(j["title"][:115])
        place=j["location"]
        if place.endswith(" • Remote") and "remote" in place[:-9].lower():
            place=place[:-9]
        self.employer.setText(j["company"]+"   /   "+place[:60]+("…" if len(place)>60 else ""))
        self.employer.setToolTip(j["location"])
        self.match.setText("  •  ".join(j["matches"][:6]) or j["track"])
        self.warn.setText("   ·   ".join(j["warnings"]+([j["note"][:105]] if j["note"] else [])))
        self.warn.setVisible(bool(self.warn.text()))
        self.content[0].setPlainText(j["description"] or "Open the employer’s posting for the full description.")
        self.content[1].setPlainText(m.letter(j,self.p))
        self.content[2].setPlainText(f"{j['title']}\n{j['location']}\n\n{j['url']}\n\n{j['track']}   •   {j['source']}\nFirst found   {j['first']}\nLast seen   {j['seen']}\nStatus updated   {j['changed']}\n\n{j['note']}\n\nMatch score uses job title, skills, location and experience signals. It is not a hiring probability.")
        valid=j["status"] in ("Inbox","Saved","Queued","Review") and e.remote_only(j) and j["pay_group"]!=3
        self.apply.setEnabled(valid and not self.worker)
        self.apply.setText(("Autofill form" if browser.supported(j) else "Prepare files") if j["pay_verified"] else "Check pay")
        self.savejob.setVisible(j["status"]=="Inbox")
        self.queue.setVisible(valid and j["status"]!="Queued")
        self.hidejob.setVisible(j["status"] in ("Inbox","Saved","Queued"))
    def move(self,state):
        j=self.current()
        if not j: return
        if self.worker:
            self.state.setCurrentText(j["status"])
            return
        if j["status"] in ("Check receipt","Applied","Interview","Offer","Closed","Expired") and state in ("Inbox","Saved","Queued","Review"):
            if QMessageBox.question(self,"Check submission","This might reopen a submitted or expired application. Have you verified it should be reopened?")!=QMessageBox.Yes:
                self.state.setCurrentText(j["status"])
                return
        e.change(self.db,j["id"],state,"")
        j.update(status=state,note="",changed=e.now())
        idx=self.list.currentRow()
        self.render()
        self.list.setCurrentRow(min(idx,len(self.visible)-1))
    def queue_results(self):
        rows=[j for j in self.visible if j["pay_group"]==1 and e.remote_only(j)]
        if not rows:
            self.status.setText("No posted or verified base pay above $20/hr. Use Verify pay to add missing rates.")
            return
        if QMessageBox.question(self,"Queue results",f"Add all {len(rows)} filtered roles to your local queue? No information will be sent.")==QMessageBox.Yes:
            with self.db:
                for j in rows:
                    self.db.execute("UPDATE jobs SET status='Queued',changed=? WHERE id=?",(e.now(),j["id"]))
                    j["status"]="Queued"
            self.navigate("Apply queue")
    def open_url(self):
        QDesktopServices.openUrl(QUrl(e.validate(self.current()["url"])))
    def preview(self): open_file(m.packet(self.current(),self.p))
    def prepare_files(self):
        if not self.visible: return
        rows=list(self.visible)
        def work(progress,stop):
            count=0
            for j in rows:
                if stop(): break
                m.packet(j,self.p)
                count+=1
                progress(f"Preparing files   ·   {count} of {len(rows)}")
            return f"Prepared résumés and letters for {count} jobs."
        self.background("files",work)
    def profile(self):
        dlg=Profile(self)
        if dlg.exec():
            self.p=dlg.p
            self.reload()
            self.status.setText("Profile updated. Scan again to discover any newly eligible roles.")
    def boards(self):
        dlg=BoardDialog(self)
        if dlg.exec():
            if not dlg.keys: return QMessageBox.information(self,"Employers","Choose at least one board.")
            self.p["boards"]=sorted(dlg.keys)
            e.write_profile(self.p)
            self.render()
            self.status.setText("Employer list saved. Scan jobs to update your inbox. Existing jobs are retained.")
    def platform_dialog(self):
        dlg=QDialog(self)
        dlg.setWindowTitle("Job platforms and alerts")
        dlg.resize(630,400)
        v=stack(dlg,22,12)
        v.addWidget(label("Job platforms","job"))
        term=QLineEdit(self.query.text())
        term.setPlaceholderText("Role or skill")
        v.addWidget(term)
        def launch(name):
            QDesktopServices.openUrl(QUrl(feeds.search_url(name,term.text())))
        v.addLayout(line(*(button(k,lambda name=k:launch(name)) for k in feeds.SEARCH)))
        v.addWidget(label("Open a remote search in your browser. Sign in there if prompted. Benefits are optional. Verify the lowest guaranteed rate before applying.","sub",True))
        v.addWidget(label("Scheduled checks run separately through Codex on this PC. New records refresh every 15 seconds. Applications shows confirmed submissions. Needs review includes pending forms and missing receipts.","sub",True))
        v.addWidget(label("Import remote matches","company"))
        v.addWidget(label("Read plain text alerts from saved .eml files or refresh Gmail over read-only IMAP. Gmail uses an app password for this refresh only. Never enter your regular password. Unrecognized alerts are skipped.","sub",True))
        feedback=label("","tag",True)
        def files():
            paths,_=QFileDialog.getOpenFileNames(dlg,"Job alerts","","Email (*.eml)")
            if paths: complete([j for f in paths for j in feeds.parse_message(Path(f).read_bytes())])
        def complete(jobs):
            count=feeds.insert(self.db,self.p,jobs)
            self.reload()
            self.navigate("Discover")
            feedback.setText(f"Added {count} new remote matches from {len(jobs)} recognized listings.")
        def sync():
            password,ok=QInputDialog.getText(dlg,"Read Gmail alerts",self.p["personal_information"]["email"]+"  /  Gmail app password",QLineEdit.Password)
            if not ok or not password:return
            dlg.accept()
            def run(progress,stop):
                progress("Reading job alerts…")
                jobs=[]
                for j in feeds.gmail(self.p["personal_information"]["email"],password):
                    if stop():break
                    jobs.append(j)
                db=e.connect()
                try:return f"Imported {feeds.insert(db,self.p,jobs)} new remote matches."
                finally:db.close()
            self.navigate("Discover")
            self.background("alerts",run)
        v.addLayout(line(button("Import .eml",files),button("Refresh Gmail",sync,"primary"),None,button("Close",dlg.accept)))
        v.addWidget(feedback)
        dlg.exec()
    def integrations(self):
        dlg=QDialog(self)
        dlg.setWindowTitle("Local integrations")
        v=stack(dlg,23,14)
        v.addWidget(label("Connected projects","job"))
        for path,title,desc in [(e.BOARDS,"Career Ops",f"{len(e.registry()):,} employer boards • CC BY 4.0"),
            (e.AUTO,"AutoApply AI",f"{len(e.aliases())} skill groups and listing exchange"),
            (e.HAWK,"AIHawk","Profile fields and résumé YAML"),
            (e.KEYFILE.parent,"AI Job Search","Canonical job keys and tracker export"),
            (e.TEMPLATE.parent,"Browserbase","JobsData export • local browser workflow")]:
            v.addLayout(line(label(title,"company"),None,button("Open source",lambda p=path:open_file(p))))
            v.addWidget(label(desc,"sub"))
        v.addWidget(label("Tsenta and FastApply are hosted services. No account, API key or cloud connection is used.","sub",True))
        v.addLayout(line(button("Import listings",self.import_jobs),button("Export current results",self.export_jobs,"primary")))
        dlg.setMinimumWidth(510)
        dlg.exec()
    def export_jobs(self):
        path=e.DATA/"exchange"
        e.exchange(path,self.visible)
        open_file(path)
    def import_jobs(self):
        path,_=QFileDialog.getOpenFileName(self,"AutoApply or Browserbase listings","","Listings (*.json)")
        if not path:return
        d=json.loads(Path(path).read_text(encoding="utf8"))
        entries=d.get("items",d.get("jobs",[]))
        with self.db:
            for x in entries:
                j={k:str(x.get(k) or "") for k in ("url","title","description","company","location")}
                j["company"]=j["company"] or e.urlsplit(j["url"]).hostname
                j["source"]="Manual"
                if not j["title"]: raise ValueError("Missing job title")
                if e.remote_only(j): e.put(self.db,j)
        self.reload()
        self.navigate("Discover")
    def add_job(self):
        d=QDialog(self)
        d.setWindowTitle("Add a posting")
        d.resize(560,460)
        f=QFormLayout(d)
        fields={}
        for k in ("company","title","location","url","description"):
            fields[k]=QPlainTextEdit() if k=="description" else QLineEdit()
            f.addRow(k.title(),fields[k])
        fields["url"].setPlaceholderText("https://…")
        f.addRow(button("Add to inbox",d.accept,"primary"))
        if d.exec():
            j={k:w.text().strip() if k!="description" else w.toPlainText() for k,w in fields.items()}
            if not j["company"] or not j["title"]: raise ValueError("Enter company and job title.")
            j["source"]="Manual"
            platform=feeds.canonical(j["url"])
            if platform:
                j["source"],j["url"]=platform
                if not e.evaluate(j,self.p): raise ValueError("Posting does not match the remote job profile.")
            if not e.remote_only(j): raise ValueError("Only remote jobs are accepted. Check the location and work requirements.")
            with self.db: e.put(self.db,j)
            self.reload()
            self.navigate("Discover")
            self.query.setText(j["company"])
    def start_queue(self):
        if self.visible: self.start(self.visible)
        else: self.status.setText("Queue jobs from Discover or Saved first.")
    def start(self,rows):
        if self.worker:return
        if len(rows)==1 and rows[0] and not rows[0]["pay_verified"] and self.current()==rows[0]:
            self.set_pay()
            return
        fresh={j["id"]:j for j in e.get_jobs(self.db,self.p)}
        rows=[fresh[j["id"]] for j in rows if j and j["id"] in fresh]
        rows=[j for j in rows if e.remote_only(j) and j["pay_verified"] and j["status"] in ("Inbox","Saved","Queued","Review")]
        if not rows:
            self.status.setText("Use Verify pay to confirm a base rate above $20/hr first.")
            return
        supported=[j for j in rows if browser.supported(j)]
        if not supported:
            for j in rows: m.packet(j,self.p)
            open_file(m.folder_for(rows[0]) if len(rows)==1 else e.DATA/"applications")
            self.status.setText("Prepared files for manual applications. Use Open posting to finish each one.")
            return
        d=QDialog(self)
        d.setWindowTitle("Review application session")
        d.resize(650,560)
        v=stack(d,20,12)
        v.addWidget(label(f"Apply to {len(supported)} roles with verified pay above $20/hr","job"))
        c=self.p["personal_information"]
        v.addWidget(label(m.name(self.p)+"   •   "+c["email"]+"   •   "+c["phone"],"sub",True))
        v.addWidget(label("Chrome will enter contact details and upload your résumé to each employer listed below. Sites may save details immediately. Finish remaining questions and close the tab to continue.","",True))
        listing=QListWidget()
        listing.setObjectName("plain")
        for j in supported: listing.addItem(j["company"]+"   /   "+j["title"]+"\n"+j["url"])
        v.addWidget(listing)
        if len(supported)!=len(rows):
            v.addWidget(label(f"{len(rows)-len(supported)} manual postings will stay in the queue.","warn",True))
        auto=QCheckBox("Also submit complete, supported forms automatically")
        v.addWidget(auto)
        v.addWidget(label("Leave unchecked to review each form. Automatic submission pauses for questions, consent, verification and unfamiliar fields. Check employer requirements and site rules first.","sub",True))
        v.addLayout(line(button("Cancel",d.reject),None,button("Start application session",d.accept,"primary")))
        if d.exec():
            batch=[(j,self.p,m.packet(j,self.p)) for j in supported]
            send=auto.isChecked()
            self.background("apply",lambda progress,stop:browser.run(batch,send,progress,stop))
    def search(self):
        self.background("search",lambda progress,stop:e.scan(self.p,progress,stop))
    def lock(self,busy):
        self.platforms.setEnabled(not busy)
        for w in (self.sources,self.integrate,self.pdf,self.prepare,self.scan,self.config,self.add,self.batch,self.multi,self.state,self.queue,self.savejob,self.hidejob):
            w.setEnabled(not busy)
        self.stop.setVisible(busy)
        self.apply.setEnabled(not busy)
    def background(self,mode,fn):
        if self.worker: return
        self.mode=mode
        self.lock(True)
        self.status.setText({"alerts":"Reading alerts…","search":"Scanning employer boards…","apply":"Starting a private browser session…","files":"Preparing files…"}[mode])
        self.worker=Work(fn)
        self.worker.progress.connect(self.status.setText)
        self.worker.finished.connect(self.finish)
        self.worker.start()
    def finish(self):
        self.status.setText(self.worker.result)
        self.worker.deleteLater()
        self.worker=None
        self.lock(False)
        self.reload()
        if self.mode=="files" and (e.DATA/"applications").exists(): open_file(e.DATA/"applications")
    def abort(self):
        if self.worker:
            self.worker.requestInterruption()
            self.status.setText("Stopping after the current operation…")
    def closeEvent(self,event):
        if self.worker:
            self.abort()
            event.ignore()
        else: self.db.close()

def report_error(t,v,tb):
    with (e.DATA/"errors.log").open("a",encoding="utf8") as f: traceback.print_exception(t,v,tb,file=f)
    QMessageBox.warning(None,"CareerDesk",str(v)[:450])

if __name__=="__main__":
    app=QApplication(sys.argv)
    theme(app)
    lock=QLockFile(str(e.DATA/"session.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None,"CareerDesk","CareerDesk is already open.")
        sys.exit()
    sys.excepthook=report_error
    window=Main()
    screen=app.primaryScreen().availableGeometry()
    window.resize(min(1380,screen.width()-40),min(850,screen.height()-60))
    window.show()
    sys.exit(app.exec())

