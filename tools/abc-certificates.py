"""Generate article-linked ABC Research Alert publication certificates."""
from pathlib import Path
from io import BytesIO
from hashlib import sha256
import base64, json, re, subprocess, sys
from xml.sax.saxutils import escape
from PIL import Image
try:
 from reportlab.pdfgen import canvas
except ImportError:
 subprocess.run([sys.executable,'-m','pip','install','reportlab'],check=True)
 from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
SIGNATURE_BASE64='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'
W,H=landscape(A4)
WINE=colors.HexColor('#58243b'); INK=colors.HexColor('#162938'); GOLD=colors.HexColor('#ac8541')
TEAL=colors.HexColor('#2e6a70'); CREAM=colors.HexColor('#faf7ef'); MUTED=colors.HexColor('#5b6269')
WHITE=colors.white
FONTS=Path('/usr/share/fonts/truetype/dejavu')
for name,file in [('ABCSerif','DejaVuSerif.ttf'),('ABCSerifBold','DejaVuSerif-Bold.ttf'),('ABCSans','DejaVuSans.ttf'),('ABCSansBold','DejaVuSans-Bold.ttf')]:
 path=FONTS/file
 if path.exists():pdfmetrics.registerFont(TTFont(name,str(path)))
 else:raise RuntimeError('Certificate font unavailable: '+str(path))
def txt(c,text,x,y,size=11,font='ABCSans',color=INK):
 c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,str(text))
def align(c,text,x,y,size=11,font='ABCSans',color=INK):
 c.setFillColor(color);c.setFont(font,size);c.drawRightString(x,y,str(text))
def fit_para(c,text,x,top,width,maxheight,start,minimum,font,color):
 for size_half in range(int(start*2),int(minimum*2)-1,-1):
  size=size_half/2
  style=ParagraphStyle('fit',fontName=font,fontSize=size,leading=size*1.22,textColor=color,spaceBefore=0,spaceAfter=0,splitLongWords=1)
  p=Paragraph(escape(str(text)),style);w,h=p.wrap(width,maxheight)
  if h<=maxheight:
   p.drawOn(c,x,top-h);return h
 raise RuntimeError('Certificate dynamic text overflow: '+str(text)[:100])
def img(c,reader,x,y,w,h):
 iw,ih=reader.getSize();scale=min(w/iw,h/ih)
 c.drawImage(reader,x+(w-iw*scale)/2,y+(h-ih*scale)/2,iw*scale,ih*scale,mask='auto')
def qr(c,url,x,y,size):
 q=QrCodeWidget(url);q.barFillColor=INK
 lowx,lowy,upx,upy=q.getBounds()
 d=Drawing(size,size,transform=[size/(upx-lowx),0,0,size/(upy-lowy),0,0]);d.add(q)
 c.setFillColor(WHITE);c.roundRect(x-3,y-3,size+6,size+6,4,fill=1,stroke=0);renderPDF.draw(d,c,x,y)
def generate(root,articles,imgs):
 root=Path(root);out=root/'certificates';out.mkdir(parents=True,exist_ok=True)
 logo=ImageReader(str(root/imgs['archive-journal-logo']));doi_icon=ImageReader(str(root/imgs['doi-logo']))
 signature=ImageReader(BytesIO(base64.b64decode(SIGNATURE_BASE64)))
 records={}
 for a in articles:
  aid=str(a['id']);cid=f"ABCRA-{a['year']}-{aid}";url=f"https://abcresearchalert.com/article/view/{aid}/";doi=a.get('doi','');retracted=bool(a.get('retracted'));doi_url='https://doi.org/'+doi if doi else ''
  path=out/(aid+'.pdf');c=canvas.Canvas(str(path),pagesize=(W,H),pageCompression=1,invariant=1)
  c.setTitle(f'ABC Research Alert | {cid}');c.setAuthor('ABC Research Alert editorial office');c.setSubject('Verified publication record; retracted' if retracted else 'Certificate of publication')
  # Asymmetric academic certificate, rich wine panel, fine gold and teal details.
  c.setFillColor(CREAM);c.rect(0,0,W,H,fill=1,stroke=0)
  c.setFillColor(WINE);c.rect(0,0,168,H,fill=1,stroke=0)
  c.setFillColor(GOLD);c.rect(168,0,6,H,fill=1,stroke=0)
  c.setStrokeColor(GOLD);c.setLineWidth(.8);c.rect(186,18,W-204,H-36,fill=0,stroke=1)
  # Graphic accents on the left spine, distinct from conventional bordered certificates.
  c.setStrokeColor(colors.HexColor('#91546f'));c.setLineWidth(.6)
  for k in range(5):
   c.line(0,48+k*12,168,154+k*12)
  c.setFillColor(WHITE);c.roundRect(18,H-116,132,88,6,fill=1,stroke=0);img(c,logo,24,H-109,120,74)
  txt(c,'ABC RESEARCH ALERT',20,H-144,9,'ABCSansBold',WHITE)
  txt(c,'OPEN ACCESS JOURNAL',20,H-164,8,'ABCSans',colors.HexColor('#ead8be'))
  c.setStrokeColor(GOLD);c.line(20,H-178,148,H-178)
  txt(c,'ISSN (ONLINE)',20,H-202,8,'ABCSansBold',colors.HexColor('#ead8be'));txt(c,'2413-5224',20,H-222,17,'ABCSansBold',WHITE)
  txt(c,'CERTIFICATE ID',20,H-256,8,'ABCSansBold',colors.HexColor('#ead8be'));fit_para(c,cid,20,H-270,128,34,11,8,'ABCSansBold',WHITE)
  txt(c,'RECORD STATUS',20,H-318,8,'ABCSansBold',colors.HexColor('#ead8be'));fit_para(c,'RETRACTED' if retracted else 'PUBLISHED',20,H-330,128,24,12,9,'ABCSansBold',WHITE)
  # Main content
  x=208; right=W-42; width=right-x
  txt(c,'CERTIFICATE OF PUBLICATION' if not retracted else 'RETRACTED PUBLICATION RECORD',x,H-55,22,'ABCSerifBold',WINE)
  c.setStrokeColor(GOLD);c.setLineWidth(1.3);c.line(x,H-70,right,H-70)
  txt(c,'This certifies the published article record of' if not retracted else 'Historical record of a retracted article; not an endorsement.',x,H-94,11,'ABCSans',MUTED)
  authors='; '.join(a['authors'])
  h=fit_para(c,authors,x,H-112,width,78,19,10,'ABCSansBold',TEAL)
  anchor=H-120-h
  txt(c,'ARTICLE TITLE',x,anchor-12,8,'ABCSansBold',MUTED)
  th=fit_para(c,a['title'],x,anchor-22,width,104,18,10,'ABCSerifBold',INK)
  y=anchor-22-th-18
  # Ensure metadata always starts below long authors and titles.
  if y<216:raise RuntimeError('Overflow near metadata '+aid)
  c.setFillColor(colors.HexColor('#efe8d9'));c.roundRect(x,y-61,width,61,7,fill=1,stroke=0)
  txt(c,'VOLUME / ISSUE',x+12,y-15,8,'ABCSansBold',MUTED);txt(c,f"{a['volume']} / {a['issue']} · {a['year']}",x+12,y-33,12,'ABCSansBold',INK)
  txt(c,'PUBLICATION DATE',x+178,y-15,8,'ABCSansBold',MUTED);txt(c,str(a['date']).replace('/','-'),x+178,y-33,11,'ABCSansBold',INK)
  txt(c,'ARTICLE IDENTIFIER',x+350,y-15,8,'ABCSansBold',MUTED);txt(c,aid,x+350,y-33,12,'ABCSansBold',INK)
  txt(c,'Pages: '+str(a['firstpage'])+'–'+str(a['lastpage']),x+12,y-49,9,'ABCSans',MUTED)
  if doi:
   img(c,doi_icon,x,y-93,19,19);txt(c,doi,x+24,y-88,11,'ABCSansBold',TEAL)
   c.linkURL(doi_url,(x,y-96,right,y-73),relative=0,thickness=0)
  else:txt(c,'DOI: not assigned',x,y-88,10,'ABCSans',MUTED)
  # Verification and provided signature. White pixels in the supplied image
  # are masked at render time; original signature strokes are never redrawn.
  c.setStrokeColor(GOLD);c.setLineWidth(.6);c.line(x,126,right,126)
  txt(c,'AUTHORIZED EDITORIAL SIGNATURE' if not retracted else 'EDITORIAL RECORD',x,112,8,'ABCSansBold',MUTED)
  if not retracted:
   c.saveState();clip=c.beginPath();clip.rect(x,62,200,46);c.clipPath(clip,stroke=0,fill=0)
   c.drawImage(signature,x-84,16,374,131,mask=[235,255,235,255,235,255]);c.restoreState()
   c.setStrokeColor(GOLD);c.line(x,61,x+198,61)
   txt(c,'Ruhul Amin',x,47,11,'ABCSansBold',INK);txt(c,'Managing Editor',x,34,9,'ABCSans',MUTED)
  else:
   txt(c,'Retraction status must be checked on the article page.',x,78,10,'ABCSansBold',WINE)
   txt(c,'Managing Editor · Editorial office',x,42,9,'ABCSans',MUTED)
  qsize=77;qx=right-qsize;qy=35
  qr(c,url,qx,qy,qsize)
  txt(c,'VERIFY PUBLICATION',x+238,105,9,'ABCSansBold',TEAL)
  fit_para(c,url,x+238,93,width-238-qsize-14,44,8.5,7,'ABCSans',INK)
  c.linkURL(url,(x+236,45,right,115),relative=0,thickness=0)
  txt(c,'Scan QR or open the journal record.',x+238,36,8,'ABCSans',MUTED)
  c.showPage();c.save()
  records[aid]={'certificate_id':cid,'file':f'certificates/{aid}.pdf','verify_url':url,'doi':doi,'status':'retracted' if retracted else 'published','sha256':sha256(path.read_bytes()).hexdigest()}
 (root/'data'/'certificates.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
 return records
