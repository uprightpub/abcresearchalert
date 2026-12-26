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
# Editor photographs supplied by the journal administrator, 2026-12-26.
fallback_assets.update({"editor-9":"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","editor-6":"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","editor-2":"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"})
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
source=Path('tools/abc-editor-source.html').read_bytes() if Path('tools/abc-editor-source.html').exists() else fetch(BASE+'about/editorialTeam')
editor_doc=html.fromstring(source) if source else None
if editor_doc is None:raise RuntimeError('Could not recover editorial and discovery source')
orig=editor_doc.xpath('//div[contains(@class,"page_editorial_team")]')[0]
portraits=orig.xpath('.//img/@src')
editors=[
('Dr. Sher Zaman Safi','University of Malaya, Malaysia','http://scholar.google.com.my/citations?user=1-NwrFMAAAAJ&hl=en'),
('Dr. Jimmy Tam Huy Pham','Midwestern University, Glendale, Arizona, USA','https://www.webofscience.com/wos/author/record/D-1537-2013'),
('Dr. N. Ramu','Annamalai University, India','http://annamalaiuniversity.ac.in/faculty_more.php?facultyid=04257&deptcode=0105'),
('Dr. Punit Kumar Dwivedi','Prestige Institute of Management and Research, India','http://scholar.google.co.in/citations?user=HDiLCwMAAAAJ&hl=en'),
('Dr. Md. Shelim Miah','Asian University of Bangladesh, Bangladesh','https://aub.edu.bd/faculty-details/167'),
('Dr. Ayman Batisha','Cairo University, Egypt','https://www.researchgate.net/profile/Ayman-Batisha/'),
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
  b=f'<h1>Editorial Team</h1><h2>Consulting Editors</h2><div class="editor-grid">'+''.join(portrait_card(i,e) for i,e in enumerate(editors[:-1]))+'</div><h2>Managing Editor</h2><div class="editor-grid">'+portrait_card(len(editors)-1,editors[-1])+'</div>'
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
