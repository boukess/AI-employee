import json
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth
d=json.load(open("offer.json"))
c=canvas.Canvas("BOUKE-Services-and-Pricing.pdf",pagesize=letter)
c.setTitle("BOUKE Studio | Services and Pricing")
W,H=letter
cream=colors.HexColor("#F6F0E4"); paper=colors.HexColor("#FFFAF0"); ink=colors.HexColor("#29231A"); gold=colors.HexColor("#8D6B36"); border=colors.HexColor("#C8AE7F")
def text(t,x,y,font="Helvetica",size=11,color=ink):
 c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,t)
def para(t,x,y,width,size=11,lead=15,font="Helvetica",color=ink):
 for l in simpleSplit(t,font,size,width):
  text(l,x,y,font,size,color);y-=lead
 return y
def base(page, sub=""):
 c.setFillColor(cream);c.rect(0,0,W,H,fill=1,stroke=0)
 text("BOUKE Studio",46,738,"Times-Italic",28,gold)
 if sub:text(sub,46,715,"Helvetica-Bold",10,gold)
 c.setStrokeColor(border);c.line(46,704,W-46,704)
 c.line(46,49,W-46,49);text(d["contact"],46,31,"Helvetica",9,gold);text(f"{page} / 2",W-79,31,"Helvetica",9,gold)
def card(y,height,title,price,body,sub=""):
 c.setFillColor(paper);c.setStrokeColor(border);c.roundRect(46,y-height,W-92,height,9,fill=1,stroke=1)
 text(title,61,y-21,"Helvetica-Bold",13)
 if sub:text(sub,61,y-38,"Helvetica",10,gold)
 text(price,61,y-(61 if sub else 42),"Helvetica-Bold",19,gold)
 bottom=para(body,61,y-(80 if sub else 61),W-122,10.5,14)
 assert bottom>=y-height-2,(title,bottom,y-height)
 return y-height-11
base(1)
text("Build. Create. Deliver.",46,653,"Times-Roman",40)
para("UI/UX Development  |  Software Engineering  |  Photography  |  Videography",46,625,W-92,11,15,"Helvetica-Bold")
text("CHRISTMAS SPECIAL",46,586,"Helvetica-Bold",10,gold)
text("Free consultation (regularly $49)",46,565,"Helvetica-Bold",17)
text("Project tiers",46,529,"Times-Roman",23)
y=505
for i, x in enumerate(d["tiers"]):
 name=x["name"].split(" · ")[0]+(["","  /  Best fit for most","  /  Recommended for complex work"][i])
 y=card(y,104,name,x["price"],d["tech"][i])
para("USD project ranges. Fixed written quote before work begins. Extra work may be agreed at $125/hour in capped blocks.",46,y-4,W-92,10,14)
c.showPage()
base(2,"PRODUCT VIDEOGRAPHY")
text("From product to finished film.",46,657,"Times-Roman",32)
para("We plan, film, edit and deliver your video. Price is based on finished runtime and approved production scope.",46,629,W-92,11,14)
y=595
for x in d["tiers"]:
 y=card(y,122 if "Long" not in x["name"] else 150,x["name"],x["price"],x["scope"],x["duration"]+"  /  "+x["label"])
end=para(d["scope"],46,y-1,W-92,9.2,12)
end=para(d["delivery"],46,end-8,W-92,9.2,12)
assert end>51,end
c.showPage();c.save()

