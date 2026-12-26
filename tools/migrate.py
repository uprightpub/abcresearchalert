#!/usr/bin/env python3
"""Migrate the public ABC Research Alert archive, preserving identifiers and OA."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin,urlparse
from collections import defaultdict
from html import escape
import subprocess, re, json, hashlib, time, shutil, os
from lxml import html
BASE='https://abcresearchalert.com'
PREVIEW='https://uprightpub.github.io/abcresearchalert'
CANON=os.environ.get('SITE_URL',BASE).rstrip('/')
OUT=Path(os.environ.get('OUTPUT','site'))
CACHE=Path(os.environ.get('CACHE','migration/raw'))
CACHE.mkdir(parents=True,exist_ok=True)
OUT.mkdir(parents=True,exist_ok=True)
errors=[]
def fetch(url,p,check=None):
 p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists() and p.stat().st_size and (not check or check(p)): return p
 for attempt in range(3):
  temp=p.with_suffix(p.suffix+'.part')
  z=subprocess.run(['curl','-fLsS','--max-time','90','--retry','1','--retry-delay','2',url,'-o',str(temp)],capture_output=True)
  if z.returncode==0 and temp.exists() and temp.stat().st_size and (not check or check(temp)):
   temp.replace(p); return p
  temp.unlink(missing_ok=True);time.sleep(2)
 errors.append(url); print('FAILED',url,flush=True); return None
def doc(url,name):
 p=fetch(url,CACHE/name)
 return html.parse(str(p)).getroot() if p else None
def txt(el): return ' '.join(el.text_content().split())
def gettext(d,x,default=''):
 a=d.xpath(x);return txt(a[0]) if a else default
def parallel(seq,fn,n=6):
 with ThreadPoolExecutor(max_workers=n) as x:
  futures={x.submit(fn,i):i for i in seq}
  for f in as_completed(futures):
   try:yield f.result()
   except Exception as err:errors.append(str(futures[f])+': '+str(err));print('ERROR',err,flush=True)
def pdfcheck(p):
 with p.open('rb') as f:return b'%PDF-' in f.read(1024)
def h(x):return escape(str(x or ''),quote=True)
def write(path,content):
 p=OUT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf-8')
def source_id(u):return urlparse(u).path.rstrip('/').split('/')[-1]
issues={}
for n,route in enumerate(['/issue/archive','/issue/archive/2']):
 d=doc(BASE+route,'archive.html' if n==0 else 'archive2.html')
 if d is None:continue
 for a in d.xpath('//a[contains(@href,"/issue/view/")]'):
  u=urljoin(BASE,a.get('href'));i=source_id(u)
  if i.isdigit():issues[i]={'id':i,'url':u}
print('Found issues',len(issues),flush=True)
def issue(item):
 i=item['id'];d=doc(item['url'],f'issue{i}.html')
 if d is None:return None
 title=gettext(d,'//h1',get_text_title(d))
 m=re.search(r'Vol\.?\s*(\d+)\s*No\.?\s*(\d+)\s*\((\d{4})\)',title,re.I)
 if not m:
  title=get_text_title(d);m=re.search(r'Vol\.?\s*(\d+)\s*No\.?\s*(\d+)\s*\((\d{4})\)',title,re.I)
 if not m:raise ValueError('Cannot parse issue '+i+' '+title)
 v,no,year=map(int,m.groups())
 ars=[]
 for a in d.xpath('//a[contains(@href,"/article/view/")]'):
  u=urljoin(BASE,a.get('href'))
  if re.fullmatch(BASE+r'/article/view/\d+/?',u) and txt(a) and 'obj_galley_link' not in a.get('class',''):
   # Only issue table-of-contents article links, not sidebar recommendations
   if not (a.get('id','').startswith('article-') or a.xpath('ancestor::*[contains(@class,"obj_article_summary")]')):continue
   aid=source_id(u)
   if aid not in ars:ars.append(aid)
 cover=d.xpath('//div[contains(@class,"cover")]/img/@src')
 coverpath=''
 if cover:
  url=urljoin(BASE,cover[0]);ext=Path(urlparse(url).path).suffix.lower()
  if ext in ('.png','.jpg','.jpeg','.webp'):
   dest=OUT/f'assets/covers/{i}{ext}'
   if fetch(url,dest):coverpath=f'assets/covers/{i}{ext}'
 doi=d.xpath('//div[contains(@class,"pub_id") and contains(@class,"doi")]//a/@href')
 return dict(item,title=title,volume=v,number=no,year=year,articles=ars,cover=coverpath,doi=doi[0] if doi else '',published=gettext(d,'//div[@class="published"]//span[@class="value"]'))
def get_text_title(d):return gettext(d,'//title').split('|')[0].strip()
issue_list=[x for x in parallel(issues.values(),issue) if x and 2013<=x['year']<=2025]
issue_list.sort(key=lambda x:(x['year'],x['number']),reverse=True)
index={aid:i for i in issue_list for aid in i['articles']}
print('Found articles',len(index),flush=True)
def article(aid):
 i=index[aid];url=BASE+'/article/view/'+aid
 d=doc(url,f'article{aid}.html')
 if d is None:return None
 meta=defaultdict(list)
 for a in d.xpath('//meta[starts-with(@name,"citation_")]'):
  meta[a.get('name')].append(a.get('content',''))
 def one(k,default=''):return (meta.get('citation_'+k) or [default])[0]
 title=one('title',gettext(d,'//h1'))
 if not title:raise ValueError('Missing article title '+aid)
 abstract=one('abstract')
 if not abstract:
  abstract=gettext(d,'//section[contains(@class,"item abstract")]')
  abstract=re.sub(r'^Abstract\s*','',abstract)
 license_text=gettext(d,'//div[contains(@class,"item copyright")]')
 license_urls=d.xpath('//div[contains(@class,"item copyright")]//a[contains(@href,"creativecommons.org")]/@href')
 retracted='retract' in title.lower()
 pdfs=[]
 for u in dict.fromkeys(meta.get('citation_pdf_url',[])):
  if not u.startswith('https://abcresearchalert.com/'):errors.append('Unexpected PDF source '+u);continue
  gid=source_id(u)
  if not gid.isdigit():errors.append('Unknown galley '+u);continue
  path=f'article/view/{aid}/{gid}.pdf'
  p=OUT/path
  if not p.exists():
   localcache=Path('migration/pdfs')/aid/(gid+'.pdf')
   if localcache.exists() and pdfcheck(localcache):
    p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(localcache,p)
  if fetch(u,p,pdfcheck):
   pdfs.append({'path':path,'source':u,'galley':gid,'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 if not meta.get('citation_pdf_url') and not retracted:errors.append('No PDF link: '+url)
 if not meta.get('citation_author') and not retracted:errors.append('No authors: '+url)
 citation=gettext(d,'//*[@id="citationOutput"]')
 record={'id':aid,'source':url,'issue_id':i['id'],'year':i['year'],'volume':i['volume'],'issue':i['number'],'title':title,'authors':meta.get('citation_author',[]),'affiliations':meta.get('citation_author_institution',[]),'abstract':abstract,'keywords':meta.get('citation_keywords',[]),'date':one('date',i['published']),'firstpage':one('firstpage'),'lastpage':one('lastpage'),'doi':one('doi'),'references':meta.get('citation_reference',[]),'license':license_text,'license_urls':license_urls,'citation':citation,'pdfs':pdfs,'source_pdf_count':len(meta.get('citation_pdf_url',[])),'retracted':retracted}
 print('Article',aid,'PDFs',len(pdfs),flush=True)
 return record
articles=[a for a in parallel(index,article,7) if a]
articles.sort(key=lambda a:(a['year'],a['issue'],int(a['id'])),reverse=True)
records={a['id']:a for a in articles}
nav=[('Home',''),('Archives','archives/'),('About','about/'),('Editorial Team','editors/'),('Submissions','submissions/'),('Thesis Publication','thesis/')]
policies=[('APC','apc/'),('FAQs','faq/'),('Digital Preservation','preservation/'),('Publication Ethics','ethics/'),('Retraction Policy','retractions/'),('Copyright','copyright/'),('Privacy','privacy/'),('Contact','contact/')]
css='''*{box-sizing:border-box}body{margin:0;background:#f7f8f9;color:#17272d;font:16px/1.65 system-ui,Arial,sans-serif}a{color:#17687a;text-decoration:none}a:hover{text-decoration:underline}header{background:#143a48;color:white}.wrap{max-width:1160px;margin:auto;padding:0 24px}.brand{padding:30px 0 22px}.brand a{font-family:Georgia,serif;font-size:clamp(28px,5vw,46px);font-weight:700;color:white}.brand small{display:block;color:#dbe8eb;letter-spacing:.04em}nav{display:flex;flex-wrap:wrap;gap:6px;border-top:1px solid #ffffff30}nav a{padding:12px 14px;color:#fff;font-weight:550;font-size:14px}nav a:hover{background:#ffffff19}.hero{background:#e9f1f1;border-bottom:1px solid #d5e3e5;padding:42px 0}.hero-grid{display:grid;grid-template-columns:1fr 200px;gap:32px;align-items:center}h1,h2,h3{font-family:Georgia,serif;line-height:1.22;color:#163e4d}h1{font-size:clamp(29px,4vw,47px);margin:0 0 16px}h2{font-size:27px;margin:0 0 16px}h3{font-size:20px;margin:0 0 8px}p{margin:0 0 14px}.button{display:inline-block;padding:10px 18px;background:#145669;color:white;border-radius:4px;margin:8px 8px 8px 0;font-weight:650}.button.secondary{background:white;color:#145669;border:1px solid #145669}.cover{max-width:100%;max-height:270px;object-fit:contain;box-shadow:0 3px 12px #143a4825}.body{padding:32px 0 56px}.panel{background:#fff;border:1px solid #dce4e7;border-radius:6px;padding:22px;margin:0 0 18px}.article{padding:18px 0;border-bottom:1px solid #dce4e7}.article:last-child{border-bottom:0}.meta{color:#566d75;font-size:.92rem}.yeargrid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}.yeargrid a,.policygrid a{display:block;background:#fff;border:1px solid #d3e0e3;border-radius:5px;padding:18px;text-align:center;font-weight:bold}.policygrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.section{margin:32px 0}.issue{display:flex;gap:22px;align-items:flex-start}.issue img{width:90px}.crumb{font-size:13px;color:#61737a;margin-bottom:25px}.article-layout{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:26px}.tag{display:inline-block;padding:3px 9px;margin:2px;background:#e1eef0;color:#195364;border-radius:3px;font-size:13px}footer{background:#102e38;color:#d3e1e4;padding:30px 0}footer a{color:#dcebed}footer p{margin:6px 0}input[type=search]{width:100%;padding:12px;border:1px solid #b9ccce;border-radius:4px;font-size:16px}img{max-width:100%}.notice{background:#fff4de;color:#774c08;padding:13px;border-left:4px solid #bb8120}.preview{background:#fff1ca;color:#614a10;padding:8px 24px;font-size:13px;text-align:center}@media(max-width:720px){.wrap{padding:0 16px}.hero-grid,.article-layout{grid-template-columns:1fr}.hero-grid img{max-height:200px}.yeargrid{grid-template-columns:repeat(3,1fr)}.policygrid{grid-template-columns:repeat(2,1fr)}nav a{padding:8px}.panel{padding:16px}}'''
write('assets/style.css',css)
def page(path,title,body,metas='',hero='',canonical=None):
 depth=len(Path(path).parent.parts);r='../'*depth or './'
 # All internal resource URLs are relative to the site root, including project-site previews.
 def link(p):return r+p
 n=''.join(f'<a href="{link(p)}">{h(t)}</a>' for t,p in nav)
 f=' · '.join(f'<a href="{link(p)}">{h(t)}</a>' for t,p in policies)
 c=canonical or CANON+'/'+str(Path(path).parent).replace('.','').strip('/')+('/' if Path(path).parent.parts else '')
 preview=CANON==BASE and os.environ.get('PREVIEW','1')=='1'
 robots='<meta name="robots" content="noindex,follow">' if preview else ''
 banner='<div class="preview">Archive migration preview · The existing journal remains the official site until cutover.</div>' if preview else ''
 body=body.replace('@@ROOT@@',r);hero=hero.replace('@@ROOT@@',r)
 write(path,f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{h(title)} | ABC Research Alert</title><link rel="canonical" href="{h(c)}">{robots}{metas}<link rel="stylesheet" href="{link("assets/style.css")}"></head><body>{banner}<header><div class="wrap"><div class="brand"><a href="{link("")}">ABC Research Alert</a><small>International multidisciplinary journal · e-ISSN 2413-5224 · Open access</small></div><nav aria-label="Main navigation">{n}</nav></div></header>{hero}<main class="wrap body">{body}</main><footer><div class="wrap"><strong>ABC Research Alert</strong><p>Patronized by Asian Business Consortium</p><p>e-ISSN 2413-5224</p><p>{f}</p></div></footer></body></html>')
def arlink(a):
 return f'<div class="article"><h3><a href="@@ROOT@@article/view/{a["id"]}/">{h(a["title"])}</a></h3><p>{h(", ".join(a["authors"]))}</p><div class="meta">{a["year"]} · Vol. {a["volume"]}, No. {a["issue"]} · {h(a["firstpage"])}–{h(a["lastpage"])}'+(f' · DOI: <a href="https://doi.org/{h(a["doi"])}">{h(a["doi"])}</a>' if a['doi'] else '')+'</div>'+(''.join(f'<a class="button secondary" href="@@ROOT@@{h(p["path"])}">PDF · Free download</a>' for p in a['pdfs']))+'</div>'
for a in articles:
 i=index[a['id']];aid=a['id'];meta=[]
 vals={'journal_title':['ABC Research Alert'],'journal_abbrev':['ABC res. alert'],'issn':['2413-5224'],'title':[a['title']],'author':a['authors'],'author_institution':a['affiliations'],'publication_date':[a['date']],'volume':[a['volume']],'issue':[a['issue']],'firstpage':[a['firstpage']],'lastpage':[a['lastpage']],'doi':[a['doi']],'abstract':[a['abstract']],'keywords':a['keywords'],'reference':a['references'],'abstract_html_url':[CANON+'/article/view/'+aid+'/'],'pdf_url':[CANON+'/'+p['path'] for p in a['pdfs']]}
 for key,vs in vals.items():
  for v in vs:
   if v:meta.append(f'<meta name="citation_{key}" content="{h(v)}">')
 pdfbuttons=''.join(f'<a class="button" href="@@ROOT@@{p["path"]}">Download PDF · Free</a>' for p in a['pdfs'])
 doi=f'<a href="https://doi.org/{h(a["doi"])}">{h(a["doi"])}</a>' if a['doi'] else 'Not assigned in source'
 refs=''.join(f'<li>{h(x)}</li>' for x in a['references'])
 lic='<p>'+h(a['license'])+'</p>'+''.join(f'<a href="{h(x)}">License details</a> ' for x in a['license_urls'])
 note='<p class="notice">This item is marked as retracted in the source archive.</p>' if a['retracted'] else ''
 cite=a['citation'] or f'{", ".join(a["authors"])} ({a["year"]}). {a["title"]}. ABC Research Alert, {a["volume"]}({a["issue"]}), {a["firstpage"]}–{a["lastpage"]}. '+('https://doi.org/'+a['doi'] if a['doi'] else '')
 content=f'<div class="crumb"><a href="@@ROOT@@archives/">Archives</a> / <a href="@@ROOT@@issue/view/{i["id"]}/">{h(i["title"])}</a></div><div class="article-layout"><article><h1>{h(a["title"])}</h1>{note}<p><strong>{h(", ".join(a["authors"]))}</strong></p><p class="meta">{h("; ".join(a["affiliations"]))}</p><p>DOI: {doi}</p><h2>Abstract</h2><p>{h(a["abstract"]) or "No abstract supplied in source."}</p><p>{" ".join("<span class=tag>"+h(k)+"</span>" for k in a["keywords"])}</p><div class="section"><h2>References</h2><ol>{refs}</ol></div><div class="panel"><h2>How to cite</h2><p>{h(cite)}</p></div></article><aside><div class="panel"><h3>Full text</h3>{pdfbuttons or "<p>PDF not available in the migrated source.</p>"}<p>Open access · No registration required</p><hr><p>Published: {h(a["date"])}</p><p>Volume {a["volume"]}, Issue {a["issue"]}</p><p>Pages: {h(a["firstpage"])}–{h(a["lastpage"])}</p></div><div class="panel"><h3>Copyright &amp; license</h3>{lic}</div></aside></div>'
 page(f'article/view/{aid}/index.html',a['title'],content,''.join(meta))
 for p in a['pdfs']:
  for path in (f'article/view/{aid}/{p["galley"]}/index.html',f'article/download/{aid}/{p["galley"]}/index.html'):
   page(path,a['title']+' – PDF',f'<h1>{h(a["title"])}</h1><a class="button" href="@@ROOT@@{p["path"]}">Open PDF</a>')
for i in issue_list:
 cover=f'<img class="cover" src="@@ROOT@@{i["cover"]}" alt="Issue cover">' if i['cover'] else ''
 toc=''.join(arlink(records[x]) for x in i['articles'] if x in records)
 page(f'issue/view/{i["id"]}/index.html',i['title'],f'<div class="crumb"><a href="@@ROOT@@archives/">Archives</a> / {i["year"]}</div><div class="panel issue">{cover}<div><h1>{h(i["title"])}</h1><p>Published: {h(i["published"])}</p><p>{h(i["doi"])}</p></div></div><h2>Table of contents</h2><div class="panel">{toc}</div>')
years=sorted(set(i['year'] for i in issue_list),reverse=True)
yeargrid='<div class="yeargrid">'+''.join(f'<a href="@@ROOT@@archives/{y}/">{y}<br><small>{sum(i["year"]==y for i in issue_list)} issues</small></a>' for y in years)+'</div>'
for y in years:
 items=''.join(f'<div class="panel issue">'+(f'<img class="cover" src="@@ROOT@@{i["cover"]}" alt="Issue cover">' if i['cover'] else '')+f'<div><h3><a href="@@ROOT@@issue/view/{i["id"]}/">{h(i["title"])}</a></h3><p>{len(i["articles"])} articles</p></div></div>' for i in issue_list if i['year']==y)
 page(f'archives/{y}/index.html',f'Archives {y}',f'<h1>Archives · {y}</h1>'+items)
page('archives/index.html','Archives',f'<h1>Browse research</h1><p>{len(issue_list)} issues · {len(articles)} articles · 2013–2025</p>{yeargrid}<div class="section"><h2>Search articles</h2><input type="search" id="search" placeholder="Search titles, authors, keywords or DOI" aria-label="Search articles"><div id="results"></div></div><script src="@@ROOT@@assets/search.js"></script>')
write('assets/search.js',"""const q=document.querySelector('#search'),out=document.querySelector('#results');fetch('../data/search.json').then(r=>r.json()).then(data=>{q.addEventListener('input',()=>{out.replaceChildren();const s=q.value.trim().toLowerCase();if(s.length<2)return;const hits=data.filter(a=>[a.title,a.authors,a.doi,a.keywords].flat().join(' ').toLowerCase().includes(s));const count=document.createElement('p');count.textContent=hits.length+' results';out.append(count);for(const a of hits){const d=document.createElement('div');d.className='article';const l=document.createElement('a');l.href='../article/view/'+a.id+'/';l.textContent=a.title;const p=document.createElement('p');p.textContent=a.authors.join(', ')+' · '+a.year;d.append(l,p);out.append(d)}})}).catch(()=>{out.textContent='Search unavailable; browse by year above.'});""")
write('data/search.json',json.dumps([{k:a[k] for k in ['id','title','authors','doi','keywords','year']} for a in articles],ensure_ascii=False))
write('data/articles.json',json.dumps(articles,ensure_ascii=False,indent=2))
write('data/issues.json',json.dumps(issue_list,ensure_ascii=False,indent=2))
# Preserve public informational content, excluding OJS navigation, forms, scripts and payment controls.
homepage=doc(BASE,'home.html')
labels={}
if homepage is not None:
 for a in homepage.xpath('//a[@href]'):
  t=txt(a).strip().lower()
  if t and t not in labels:labels[t]=urljoin(BASE,a.get('href'))
routes=[('About the Journal','about/','/about'),('Editorial Team','editors/','/about/editorialTeam'),('Submissions','submissions/','/about/submissions'),('Thesis Publication','thesis/','/thesis'),('APC','apc/','/apc'),('FAQs','faq/','/faq'),('Digital Preservation','preservation/','/preservation'),('Publication Ethics and Malpractice Statement','ethics/',None),('Policy for Retractions and Expressions','retractions/',None),('Copyright Notice','copyright/',None),('Privacy Statement','privacy/',None),('Contact','contact/','/contactus')]
def info(item):
 t,p,fallback=item;u=labels.get(t.lower()) or (BASE+fallback if fallback else None)
 if not u or not u.startswith(BASE):errors.append('Missing policy URL '+t);return
 d=doc(u,'info-'+p.strip('/')+'.html')
 if d is None:return
 candidates=d.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," page ")]')
 if not candidates:candidates=d.xpath('//main')
 if not candidates:errors.append('Missing policy content '+u);return
 block=candidates[0]
 for el in block.xpath('.//script|.//style|.//form|.//iframe|.//input|.//button|.//img|.//h1|.//nav'):el.drop_tree()
 for a in block.xpath('.//a[@href]'):
  link=urljoin(u,a.get('href'))
  if p=='submissions/' and urlparse(link).path in ('/login','/user/register'):
   a.drop_tag();continue
  if link.startswith(BASE+'/'):
   local={'/issue/archive':'archives/','/about/submissions':'submissions/','/apc':'apc/','/about/privacy':'privacy/','/retract':'retractions/'}.get(urlparse(link).path)
   if local:
    a.set('href','@@ROOT@@'+local);continue
  if link.startswith(('http://','https://','mailto:')):a.set('href',link)
  else:a.attrib.pop('href',None)
 for e in block.iter():
  for k in list(e.attrib):
   if k not in ('href','colspan','rowspan','lang'):del e.attrib[k]
 content=html.tostring(block,encoding='unicode',method='html')
 cta=''
 if p in ('submissions/','thesis/'):
  cta='<p><a class="button" href="https://form.jotform.me/abcralert/submission" target="_blank" rel="noopener">Submit through Jotform</a></p>'
 page(p+'index.html',t,'<h1>'+h(t)+'</h1>'+cta+'<div class="panel">'+content+'</div>')
for item in routes:info(item)
latest=issue_list[0] if issue_list else None
cover=f'<img class="cover" src="@@ROOT@@{latest["cover"]}" alt="Latest journal issue cover">' if latest and latest['cover'] else ''
hero=f'<section class="hero"><div class="wrap hero-grid"><div><p class="meta">OPEN ACCESS · EDITORIAL REVIEW</p><h1>Research across disciplines</h1><p>ABC Research Alert publishes multidisciplinary scholarly research, theses and working papers. All published full texts remain openly available without subscriptions or pay-per-view charges.</p><a class="button" href="@@ROOT@@submissions/">Submit manuscript</a><a class="button secondary" href="@@ROOT@@archives/">Browse archives</a></div>{cover}</div></section>'
pg='<div class="policygrid">'+''.join(f'<a href="@@ROOT@@{p}">{h(t)}</a>' for t,p in policies)+'</div>'
page('index.html','Home','<h2>Latest research</h2><div class="panel">'+''.join(arlink(a) for a in articles[:6])+'</div><div class="section"><h2>Browse research</h2>'+yeargrid+'</div><div class="section"><h2>Publishing policies</h2>'+pg+'</div>',hero=hero)
# Preserve common legacy navigational routes, without relying on the former PHP application.
for old,new in [('issue/archive','archives/'),('issue/archive/2','archives/'),('issue/current',f'issue/view/{latest["id"]}/' if latest else 'archives/'),('about/editorialTeam','editors/'),('about/submissions','submissions/'),('contactus','contact/'),('retract','retractions/'),('about/privacy','privacy/')]:
 depth=len(Path(old).parts);dest='../'*depth+new
 page(old+'/index.html','Archive',f'<h1>Continue to the journal</h1><a class="button" href="@@ROOT@@{new}">Open page</a>',metas=f'<meta http-equiv="refresh" content="0; url={h(dest)}">',canonical=CANON+'/'+new)
write('.nojekyll','')
report={'expected_issues':37,'issues_found':len(issue_list),'articles_listed':len(index),'articles_imported':len(articles),'pdf_links_found':sum(a['source_pdf_count'] for a in articles),'pdfs_downloaded':sum(len(a['pdfs']) for a in articles),'pdf_bytes':sum(p['size'] for a in articles for p in a['pdfs']),'articles_without_pdf':[a['id'] for a in articles if not a['pdfs']],'retracted':[a['id'] for a in articles if a['retracted']],'errors':errors}
write('data/migration-report.json',json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,indent=2),flush=True)
if len(issue_list)!=37 or len(index)!=len(articles) or report['pdf_links_found']!=report['pdfs_downloaded'] or not articles or report['pdf_bytes']>=900_000_000:
 raise SystemExit('Archive completeness or size check failed; do not deploy.')
if errors:print('Review migration report for source gaps before cutover.')

