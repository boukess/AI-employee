"""Local application materials. Only profile evidence goes into the PDFs."""
import re
import shutil
import os
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from pypdf import PdfReader
from engine import DATA,TRACKS,skills,terms

def import_pdf(path,p):
    source=Path(path)
    if source.stat().st_size>12_000_000: raise ValueError("Use a PDF under 12 MB")
    pdf=PdfReader(source)
    if pdf.is_encrypted or not 1<=len(pdf.pages)<=10: raise ValueError("Select a résumé with 1 to 10 unlocked pages")
    text="\n".join(pg.extract_text() or "" for pg in pdf.pages)
    if len(text.strip())<40: raise ValueError("Use a PDF with selectable text")
    target=DATA/"original.pdf"
    if source.resolve()!=target.resolve():
        shutil.copyfile(source,DATA/"original.tmp")
        (DATA/"original.tmp").replace(target)
    p["custom_pdf"]=source.name
    p["pdf_skills"]=[s for s in skills(p) if terms(s).search(text)]
    return len(p["pdf_skills"])

def name(p):
    c=p["personal_information"]
    return f"{c['name']} {c['surname']}"

def relevant(j,p):
    index=TRACKS.get(j.get("track"),("",0))[1]
    group=p["experience_details"][index]
    return group

def ordered(j,job):
    def value(line):
        return sum(terms(s).search(line) is not None for s in j["matches"])
    return sorted((r["responsibility"] for r in job["key_responsibilities"]),key=value,reverse=True)

def letter(j,p):
    role=relevant(j,p)
    lines=ordered(j,role)
    first=lines[0][0].lower()+lines[0][1:]
    second=lines[1][0].lower()+lines[1][1:]
    ending={
        "Web & software":"I like working with the people who use a site, tracing where they get stuck and turning those observations into changes I can test.",
        "Sales":"I like the daily work behind a sale, from understanding the first question a prospect asks to making sure the invoice is right.",
        "Customer support":"I enjoy explaining a product in terms that help someone make a decision and following through on the details.",
        "Retail & logistics":"Working both sides of the sales floor taught me how much a good customer experience depends on accurate inventory.",
        "Gaming & esports":"Running an esports team taught me to think about what players need on competition day and what brings fans back for the next event.",
        "Business operations":"I enjoy coordinating people with different priorities and making sure everyone knows what needs to happen next.",
        "Creative & marketing":"My interest in brand strategy, graphic design and video production grew alongside my work with esports audiences.",
        "Data & reporting":"I enjoy turning operational questions into concrete decisions about where to spend time and resources."
    }.get(j["track"],"I enjoy working across teams and solving practical problems.")
    return (f"Dear {j['company']} hiring team,\n\nI’m applying for the {j['title']} position. {ending}\n\n"
            f"At {role['company']}, I {first} I also {second}\n\n"
            f"I’m studying computer science at {p['education_details'][0]['institution']}. "
            f"I’d welcome the chance to discuss how my experience could help your team at {j['company']}. "
            f"Thank you for considering my application.\n\nBest regards,\n{name(p)}")

def resume(path,j,p):
    c=p["personal_information"]
    ink="#162D3E"
    teal="#066B65"
    for size in (10.5,10,9.5,9):
        doc=Canvas(str(path),pagesize=(612,792))
        doc.setTitle(name(p)+" | Resume")
        doc.setAuthor(name(p))
        y=747
        def line(s,pt=size,bold=False,color=ink,indent=0,right="",space=3):
            nonlocal y
            font="Helvetica-Bold" if bold else "Helvetica"
            width=526-indent
            if right:
                doc.setFillColor(ink)
                doc.setFont("Helvetica",9.5)
                doc.drawRightString(569,y,right)
                width-=doc.stringWidth(right,"Helvetica",9.5)+10
            doc.setFillColor(color)
            doc.setFont(font,pt)
            for part in simpleSplit(s,font,pt,width):
                doc.drawString(43+indent,y,part)
                y-=pt*1.26
            y-=space
        def heading(s):
            nonlocal y
            y-=7
            line(s.upper(),10,True,teal,space=0)
            doc.setStrokeColor("#B6CFCA")
            doc.line(43,y+7,569,y+7)
            y-=10
        line(name(p),24,True)
        line(f"{c['city']}, {c['state']}    |    {c['phone']}    |    {c['email']}",10)
        line("    |    ".join(v.replace("https://","") for v in (c['portfolio'],c['linkedin']) if v),10,color=teal)
        heading("Skills")
        picks=list(dict.fromkeys(j["matches"]+relevant(j,p)["skills_acquired"]+skills(p)))
        line("  •  ".join(picks[:16]))
        heading("Experience")
        for role in p["experience_details"]:
            line(role["position"]+"   |   "+role["company"],11,True,right=role["employment_period"],space=1)
            line(role["location"],9.5,color=teal)
            for bullet in ordered(j,role):
                doc.setFillColor(teal)
                doc.drawString(44,y,"•")
                line(bullet,indent=12,space=2)
            y-=6
        heading("Education")
        for ed in p["education_details"]:
            line(ed["institution"]+"   |   "+ed["location"],10.5,True,right=ed["employment_period"])
            line(ed["education_level"]+"   |   "+ed["detail"],10,space=6)
        if y>=18:
            doc.save()
            return
    raise ValueError("Résumé is too long for one page. Shorten profile entries or supply a PDF.")

def folder_for(j):
    return DATA/"applications"/(j["slug"][:72]+"_"+j["id"][:10])

def packet(j,p):
    folder=folder_for(j)
    folder.mkdir(exist_ok=True,parents=True)
    target=folder/(re.sub("[^A-Za-z0-9_-]","_",name(p))+"_Resume.pdf")
    if p.get("custom_pdf"):
        shutil.copyfile(DATA/"original.pdf",target)
    else: resume(target,j,p)
    (folder/"Cover letter.txt").write_text(letter(j,p),encoding="utf8")
    return target

