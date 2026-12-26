#!/usr/bin/env python3
"""Redesign the migrated ABC Research Alert site without changing published content."""
from pathlib import Path
from html import escape
from lxml import html, etree
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json, re, subprocess, datetime, base64, io, os
from PIL import Image
ROOT=Path('site')
AS=ROOT/'assets'/'journal'
AS.mkdir(parents=True,exist_ok=True)
BASE='https://abcresearchalert.com/'
DATA=ROOT/'data'
articles=json.loads((DATA/'articles.json').read_text())
issues=json.loads((DATA/'issues.json').read_text())
def h(s):return escape(str(s or ''),quote=True)
def fetch(u,tries=2):
 for _ in range(tries):
  p=subprocess.run(['curl','-fLsS','--max-time','45',u],capture_output=True)
  if p.returncode==0 and p.stdout:return p.stdout
 return b''
fallback_path=Path('tools/abc-assets.json')
fallback_assets=json.loads(fallback_path.read_text()) if fallback_path.exists() else {}
def asset(name,src):
 if not src:return None
 try:
  b=base64.b64decode(fallback_assets[name]) if name in fallback_assets else (base64.b64decode(src.split(',',1)[1]) if src.startswith('data:') else fetch(urljoin(BASE,src)))
  if not b:return None
  if re.search(rb'<svg\b',b[:2000]) and name=='crossref':
   # Official Crossref member badge supplied by the original site's sidebar.
   p=AS/(name+'.svg');p.write_bytes(b)
  else:
   im=Image.open(io.BytesIO(b))
   im.seek(0)
   im=im.convert('RGBA');im.thumbnail((800,800))
   p=AS/(name+'.png');im.save(p)
  return 'assets/journal/'+p.name
 except Exception as e:
  print('Asset unavailable',name,str(e),flush=True);return None
source=fetch(BASE+'about/editorialTeam') or (Path('tools/abc-editor-source.html').read_bytes() if Path('tools/abc-editor-source.html').exists() else b'')
editor_doc=html.fromstring(source) if source else None
if editor_doc is None:raise RuntimeError('Could not recover editorial and discovery source')
orig=editor_doc.xpath('//div[contains(@class,"page_editorial_team")]')[0]
portraits=orig.xpath('.//img/@src')
editors=[
('Dr. Sher Zaman Safi','University of Malaya, Malaysia','http://scholar.google.com.my/citations?user=1-NwrFMAAAAJ&hl=en'),
('Dr. Jimmy Tam Huy Pham','Midwestern University, Glendale, Arizona, USA','http://www.researcherid.com/rid/D-1537-2013'),
('Dr. N. Ramu','Annamalai University, India','http://annamalaiuniversity.ac.in/faculty_more.php?facultyid=04257&deptcode=0105'),
('Dr. Punit Kumar Dwivedi','Prestige Institute of Management and Research, India','http://scholar.google.co.in/citations?user=HDiLCwMAAAAJ&hl=en'),
('Dr. Md. Shelim Miah','Asian University of Bangladesh, Bangladesh','https://aub.edu.bd/faculty-details/167'),
('Dr. Ayman Batisha','Cairo University, Egypt','https://www.researchgate.net/profile/Ayman_Batisha3/publications'),
('Dr. Mojtaba Moradi','University of Guilan, Iran','http://staff.guilan.ac.ir/mjmoradi/?lg=1'),
('Dr. Mirza Barjees Baig','King Saud University, Saudi Arabia','https://abcreal.weebly.com/uploads/1/4/2/3/14237537/dr._mirza_barjees_baig.pdf'),
('Shah Md. Al-Emran Sarker','ASA University Bangladesh, Bangladesh','http://www.asaub.edu.bd/profile_details.php?id=bus_smaes'),
('Sai Sirisha Maddula','Front End Developer, Delta Airlines, USA','https://scholar.google.com/citations?user=NHVnyDEAAAAJ'),
('Vamsi Krishna Yarlagadda','Seattle School District, John Stanford Center for Educational Excellence, USA','https://scholar.google.com/citations?user=kl24IcEAAAAJ'),
('Ruhul Amin','Asian Business Consortium, Bangladesh','')]
if len(portraits)!=len(editors):raise RuntimeError('Editorial portrait order changed on source; review before mapping')
discovery=[
('Crossref','crossref','crossref.org','https://www.crossref.org/'),
('Portico','portico','/preservation','https://www.portico.org/publishers/abcresearch/'),
('Google Scholar','google-scholar','scholar.google','https://scholar.google.com/citations?user=jdcCTKcAAAAJ'),
('Dimensions','dimensions','dimensions.ai','https://app.dimensions.ai/discover/publication?and_facet_source_title=jour.1338015'),
('Scilit','scilit','scilit.net','https://www.scilit.net/sources/93087'),
('ScienceGate','sciencegate','sciencegate.app','https://www.sciencegate.app/app/source#/317244/latest-documents'),
('Scholar9','scholar9','scholar9.com','https://scholar9.com/journal/abc-research-alert-19041'),
('Like us on Facebook','facebook','facebook.com','https://www.facebook.com/abcresearchalert/')]
side=editor_doc.xpath('//div[contains(@class,"pkp_block")]//a[.//img]')
def find_img(pattern):
 for a in side:
  if pattern in a.get('href','').lower():return a.xpath('.//img/@src')[0]
 return ''
tasks=[('editor-'+str(i+1),u) for i,u in enumerate(portraits)]
tasks += [(key,find_img(pat)) for title,key,pat,link in discovery]
tasks += [('submit-original',find_img('jotform')),('journal-icon',(editor_doc.xpath('//link[contains(@rel,"icon")]/@href') or [''])[0]),('video-preview','https://i.ytimg.com/vi/BFhmxedfDJ8/hqdefault.jpg')]
imgs={}
with ThreadPoolExecutor(max_workers=8) as ex:
 for f in as_completed({ex.submit(asset,n,u):n for n,u in tasks}):
  # Associate stable names using file stem on successful returns.
  r=f.result()
  if r:imgs[Path(r).stem]=r
if 'journal-icon' in imgs:
 im=Image.open(ROOT/imgs['journal-icon']).convert('RGBA')
 im.save(ROOT/'favicon.ico',sizes=[(16,16),(32,32),(48,48)])
else:
 # Retain the journal identity using its already archived issue cover.
 p=ROOT/issues[0]['cover']
 if p.exists():
  im=Image.open(p).convert('RGBA');im.thumbnail((96,96));im.save(ROOT/'favicon.ico',sizes=[(16,16),(32,32),(48,48)])
# Use historical OJS full-text download totals, not fabricated page view counts.
metrics_path=DATA/'engagement.json'
snapshot={}
if not metrics_path.exists() and Path('tools/abc-engagement.json').exists():
 snapshot=json.loads(Path('tools/abc-engagement.json').read_text())
if metrics_path.exists():
 try:snapshot=json.loads(metrics_path.read_text())
 except Exception:pass
def ojs_total(a):
 b=fetch(a['source'],1)
 m=re.search(rb'pkpUsageStats\.data\.Submission\[\d+\]\s*=\s*(\{.*?\});',b)
 try:return a['id'],int(json.loads(m.group(1))['total']) if m else None
 except Exception:return a['id'],None
download=snapshot.get('downloads',{})
if len(download)<len(articles):
 with ThreadPoolExecutor(max_workers=8) as ex:
  fs={ex.submit(ojs_total,a):a for a in articles if a['id'] not in download}
  for f in as_completed(fs):
   i,v=f.result();download[i]=v
citations=snapshot.get('citations',{})
if not citations:
 b=fetch('https://api.crossref.org/journals/2413-5224/works?rows=1000&select=DOI,is-referenced-by-count')
 if b:
  c=json.loads(b)['message']['items'];citations={x['DOI'].lower():x['is-referenced-by-count'] for x in c}
stamp=snapshot.get('as_of') or datetime.date.today().isoformat()
if not citations:raise RuntimeError('Crossref citation snapshot not available')
valid=[a for a in articles if not a.get('retracted')]
latest=valid[:8]
viewed=sorted([a for a in valid if download.get(a['id']) is not None],key=lambda a:(download[a['id']],a['year'],int(a['id'])),reverse=True)[:8]
cited=sorted([a for a in valid if a.get('doi','').lower() in citations],key=lambda a:(citations[a['doi'].lower()],a['year'],int(a['id'])),reverse=True)[:8]
if len(viewed)<8 or len(cited)<8:raise RuntimeError('Insufficient verified rankings')
metrics={'as_of':stamp,'downloads':download,'citations':citations,'download_source':'Original OJS public All Downloads counters, used as a full-text readership proxy, not abstract views','citation_source':'Crossref is-referenced-by-count by DOI','most_viewed':[a['id'] for a in viewed],'most_cited':[a['id'] for a in cited]}
metrics_path.write_text(json.dumps(metrics,indent=2),encoding='utf-8')
print('ASSETS',sorted(imgs),'view-count coverage',sum(v is not None for v in download.values()),'articles',len(articles),'rankings',metrics['most_viewed'],metrics['most_cited'],flush=True)
policies=[('About the Journal','about/'),('Article Processing Charges','apc/'),('FAQs','faq/'),('Digital Preservation','preservation/'),('Publication Ethics','ethics/'),('Retraction Policy','retractions/'),('Copyright Notice','copyright/'),('Privacy Statement','privacy/'),('Contact','contact/')]
def header(r):
 links=''.join(f'<a href="{r}{p}">{h(t)}</a>' for t,p in policies)
 return f'''<header><div class="masthead"><div class="wrap mast-inner"><div class="brand"><a href="{r}">ABC <span>Research Alert</span></a><small>International multidisciplinary journal</small></div><div class="mast-meta"><b>e-ISSN 2413-5224</b><span>Open Access &nbsp;·&nbsp; Editorial Review</span></div></div></div><div class="navigation"><nav class="wrap" aria-label="Main navigation"><a href="{r}">Home</a><a href="{r}archives/">Archives</a><div class="nav-drop"><a href="{r}about/">About</a><button type="button" aria-label="Show About pages" aria-expanded="false" class="drop-toggle">▾</button><div class="drop-menu">{links}</div></div><a href="{r}editors/">Editorial Team</a><a href="{r}submissions/">Submissions</a><a href="{r}thesis/">Thesis Publication</a></nav></div></header>'''
def footer(r):
 return '<footer><div class="wrap footer-grid"><div><h2>ABC Research Alert</h2><p>Patronized by Asian Business Consortium</p><p>e-ISSN 2413-5224 · Open Access</p></div><div class="footer-links">'+''.join(f'<a href="{r}{p}">{h(t)}</a>' for t,p in policies)+'</div></div></footer>'
def article(a,rank=None):
 value=''
 if rank=='viewed':value=f'<span class="metric">{download[a["id"]]:,} downloads</span>'
 if rank=='cited':value=f'<span class="metric">{citations[a["doi"].lower()]:,} citations</span>'
 pdf=''.join(f'<a class="pdf-link" href="{h(p["path"])}">PDF ↓</a>' for p in a['pdfs'])
 doi=f'<a href="https://doi.org/{h(a["doi"])}" target="_blank" rel="noopener">DOI ↗</a>' if a['doi'] else ''
 return f'<article class="result"><div class="result-kicker">Vol. {a["volume"]}, No. {a["issue"]} · {a["year"]} {value}</div><h3><a href="article/view/{a["id"]}/">{h(a["title"])}</a></h3><p class="byline">{h(", ".join(a["authors"]))}</p><div class="result-foot">{doi}{pdf}</div></article>'
def cards():
 out=[]
 for title,key,pat,link in discovery:
  im=imgs.get(key)
  icon=f'<img src="{h(im)}" alt="{h(title)}">' if im else f'<span class="text-logo">{h(title)}</span>'
  out.append(f'<a class="discovery-card" href="{h(link)}" target="_blank" rel="noopener noreferrer">{icon}<span>{h(title)} <small>↗</small></span></a>')
 return ''.join(out)
def portrait_card(i,e,r='../'):
 name,aff,link=e;im=imgs.get('editor-'+str(i+1))
 visual=f'<img src="{r}{im}" alt="{h(name)}" loading="lazy">' if im else f'<div class="initials" aria-label="Photo not available">{h("".join(x[0] for x in name.replace("Dr. ","").split()[:2]))}</div>'
 title=f'<a href="{h(link)}" target="_blank" rel="noopener noreferrer">{h(name)} ↗</a>' if link else h(name)
 return f'<article class="editor-card">{visual}<div><h3>{title}</h3><p>{h(aff)}</p></div></article>'
def inner(node):return (node.text or '')+''.join(html.tostring(x,encoding='unicode') for x in node)
def wrap_page(body,section,r='../'):
 links=''.join(f'<a href="{r}{p}"'+(' aria-current="page"' if p==section else '')+f'>{h(t)}</a>' for t,p in policies)
 return f'<div class="info-layout"><aside class="info-nav"><h3>About the journal</h3>{links}</aside><div class="info-content">{body}</div></div>'
def write_doc(p,d):p.write_text('<!doctype html>\n'+html.tostring(d,encoding='unicode',method='html'),encoding='utf-8')
def replace_node(old,markup):
 old.getparent().replace(old,html.fragment_fromstring(markup))
for p in ROOT.rglob('*.html'):
 d=html.parse(str(p)).getroot();depth=len(p.relative_to(ROOT).parent.parts);r='../'*depth or './'
 head=d.find('head')
 for l in head.xpath('./link[contains(@rel,"icon")]'):l.drop_tree()
 etree.SubElement(head,'link',rel='icon',href=r+'favicon.ico',type='image/x-icon')
 for s in head.xpath('./script[@src]'):
  if s.get('src','').endswith('journal.js'):s.drop_tree()
 sc=etree.SubElement(head,'script',src=r+'assets/journal.js',defer='defer');sc.text=' '
 header_old=d.xpath('//header')
 if header_old:replace_node(header_old[0],header(r))
 footer_old=d.xpath('//footer')
 if footer_old:replace_node(footer_old[0],footer(r))
 m=d.xpath('//main')
 if not m:continue
 m=m[0]
 path=str(p.relative_to(ROOT).parent).strip('.')+'/'
 if p==ROOT/'index.html':
  for hero in d.xpath('//section[contains(@class,"hero")]'):hero.drop_tree()
  li=issues[0]
  cover=h(li.get('cover',''))
  years=sorted({i['year'] for i in issues},reverse=True)
  yeargrid='<div class="yeargrid">'+''.join(f'<a href="archives/{y}/">{y}<span>{sum(i["year"]==y for i in issues)} issue'+('s' if sum(i['year']==y for i in issues)!=1 else '')+'</span></a>' for y in years)+'</div>'
  submit_img=imgs.get('submit-original')
  video_img=imgs.get('video-preview')
  submitvisual=f'<img src="{h(submit_img)}" alt="Submit Articles">' if submit_img else ''
  videovisual=f'<img src="{h(video_img)}" alt="ABC Research Alert video">' if video_img else '<span class="video-fallback">ABC Research Alert</span>'
  sidebar=f'''<aside class="journal-rail"><a class="submit-card" href="https://form.jotform.me/abcralert/submission" target="_blank" rel="noopener noreferrer">{submitvisual}<strong>Submit Article Online <span>↗</span></strong></a><section class="rail-section"><h2>ABC Research Alert</h2><a class="video-card" href="https://www.youtube.com/watch?v=BFhmxedfDJ8" target="_blank" rel="noopener noreferrer">{videovisual}<span class="play-icon">▶</span><span class="video-label">Play video ↗</span></a></section><section class="rail-section"><h2>Journal discovery<br>and metadata</h2><div class="discovery-grid">{cards()}</div></section></aside>'''
  note=f'Historical OJS full-text downloads · snapshot {stamp}. Download counts are used as a readership proxy, not abstract views.'
  note2=f'Crossref cited-by counts · snapshot {stamp}.'
  if sum(v is not None for v in download.values())<len(valid):note+=' Coverage: '+str(sum(v is not None for v in download.values()))+' of '+str(len(articles))+' records.'
  tabs=f'''<section class="research-section"><div class="section-heading"><h2>Research articles</h2><a href="archives/">All articles ↗</a></div><div class="tabs" role="tablist" aria-label="Article listings"><button role="tab" id="tab-latest" aria-controls="latest" aria-selected="true">Latest</button><button role="tab" id="tab-viewed" aria-controls="viewed" aria-selected="false">Most Viewed</button><button role="tab" id="tab-cited" aria-controls="cited" aria-selected="false">Most Cited</button></div><div id="latest" role="tabpanel" aria-labelledby="tab-latest">{''.join(article(a) for a in latest)}</div><div id="viewed" role="tabpanel" aria-labelledby="tab-viewed"><p class="metric-note">{h(note)}</p>{''.join(article(a,'viewed') for a in viewed)}</div><div id="cited" role="tabpanel" aria-labelledby="tab-cited"><p class="metric-note">{h(note2)}</p>{''.join(article(a,'cited') for a in cited)}</div></section>'''
  process=[('Submit','Send your manuscript through our online submission form.'),('Technical check','The editorial office checks completeness and suitability.'),('Editorial review','A consulting editor evaluates the submission and may request revisions.'),('Acceptance & proofs','After acceptance, applicable APC is confirmed and publication proofs are prepared.'),('Open access publication','Accepted work is published online with free access and citation details.')]
  processbody=''.join(f'<div class="process-step"><span>{i+1:02d}</span><h3>{h(t)}</h3><p>{h(desc)}</p></div>' for i,(t,desc) in enumerate(process))
  contents=f'''<div class="home-layout"><div class="home-main"><section class="intro"><div class="intro-copy"><p class="eyebrow">Multidisciplinary research since 2013</p><h1>Research without<br>boundaries.</h1><p>ABC Research Alert makes scholarly research, theses and working papers freely accessible to readers around the world.</p><a class="button" href="about/">About the journal ↗</a></div><div class="current-issue"><img src="{cover}" alt="Current issue"><small>Current issue</small><a href="issue/view/{li["id"]}/">{h(li["title"])} ↗</a></div></section>{tabs}<section class="section archive-home"><div class="section-heading"><h2>Browse by year</h2><a href="archives/">All archives ↗</a></div>{yeargrid}</section><section class="section"><div class="section-heading"><h2>Straightforward Publication Process</h2></div><div class="process-grid">{processbody}</div><a href="submissions/" class="button secondary">Author guidelines ↗</a></section></div>{sidebar}</div>'''
  for child in list(m):m.remove(child)
  m.text=None
  m.append(html.fragment_fromstring(contents))
 elif path=='editors/':
  b=f'<h1>Editorial Team</h1><h2>Consulting Editors</h2><div class="editor-grid">'+''.join(portrait_card(i,e) for i,e in enumerate(editors[:-1]))+'</div><h2>Journal Administration</h2><div class="editor-grid">'+portrait_card(len(editors)-1,editors[-1])+'</div>'
  for child in list(m):m.remove(child)
  m.text=None;m.append(html.fragment_fromstring('<div>'+b+'</div>'))
 elif path in [p for t,p in policies]:
  old=inner(m)
  # Avoid wrapping on repeat runs.
  if not m.xpath('.//div[@class="info-layout"]'):
   for child in list(m):m.remove(child)
   m.text=None;m.append(html.fragment_fromstring(wrap_page(old,path,r)))
 write_doc(p,d)
report={'date':stamp,'articles':len(articles),'latest':len(latest),'most_viewed':len(viewed),'most_cited':len(cited),'download_coverage':sum(v is not None for v in download.values()),'citation_coverage':sum(a.get('doi','').lower() in citations for a in articles),'editorial_members':len(editors),'editor_photos_recovered':sum('editor-'+str(i+1) in imgs for i in range(len(editors))),'missing_editor_photos':[e[0] for i,e in enumerate(editors) if 'editor-'+str(i+1) not in imgs],'discovery_logos':sum(k in imgs for _,k,_,_ in discovery),'favicon':(ROOT/'favicon.ico').exists(),'submit_image':'submit-original' in imgs,'video_thumbnail':'video-preview' in imgs,'pages':len(list(ROOT.rglob('*.html')))}
(DATA/'redesign-report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
