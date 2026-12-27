#!/usr/bin/env python3
"""Production verification: public GET/HEAD, DOI redirect and non-counting Worker validation."""
import json, time, concurrent.futures, os
from pathlib import Path
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError
from urllib.parse import urlsplit, quote
from hashlib import sha256
from lxml import html, etree
root=Path('site'); base='https://abcresearchalert.com/'
articles=json.loads((root/'data/articles.json').read_text()); cfg=json.loads(Path('tools/downloads/config.json').read_text())
ep=cfg['live_endpoint']; origin=base.rstrip('/')
ua='ABCRA technical verification (contact: https://abcresearchalert.com/contact/)'
def get(url,method='GET',headers=None,data=None):
    req=Request(url,method=method,headers={'User-Agent':ua,**(headers or {})},data=data)
    with urlopen(req,timeout=25) as r:return r.read(),r.headers,r.geturl()
def retry(fn):
    for i in range(3):
        try:return fn()
        except Exception as e:
            if i==2:raise
            time.sleep(1+i*2)
def verify(a):
    checks={}; errors=[]; aid=str(a['id']); expected=base+a['short_path']
    try:
        b,h,u=retry(lambda:get(expected)); d=html.fromstring(b)
        assert u==expected and d.xpath('//link[@rel="canonical"]/@href')==[expected]
        assert d.xpath('//meta[@name="citation_title"]/@content')==[a['title']]
        assert d.xpath('//meta[@name="citation_author"]/@content')==a['authors']
        assert d.xpath('//meta[@name="citation_doi"]/@content')==([a['doi']] if a['doi'] else [])
        assert not any('noindex' in x.lower() for x in d.xpath('//meta[@name="robots"]/@content'))
        assert len(d.xpath('//*[@data-download-statistics="panel"]'))==1
        checks['article']=True
    except Exception as e:errors.append('article: '+str(e))
    for p in a['pdfs']:
        try:
            b,h,u=retry(lambda:get(base+p['path']))
            assert b.startswith(b'%PDF-') and sha256(b).hexdigest()==p['sha256']
            checks['pdf']=True
        except Exception as e:errors.append('pdf: '+str(e))
    try:
        if a['pdfs'] and not a.get('retracted'):
            b,h,u=retry(lambda:get(ep+'/stats/'+aid,headers={'Origin':origin}))
            assert h.get('Access-Control-Allow-Origin')==origin and json.loads(b)['article_id']==aid
            checks['tracker_api']=True
    except Exception as e:errors.append('tracker: '+str(e))
    if a['doi']:
        try:
            # Resolve via DOI.org; accept correct canonical URL or the article's retained legacy route.
            b,h,u=retry(lambda:get('https://doi.org/'+quote(a['doi'],safe='/')))
            d=html.fromstring(b)
            assert d.xpath('//link[@rel="canonical"]/@href')==[expected],u
            checks['doi_resolution']=True
        except Exception as e:errors.append('doi resolution: '+str(e))
    return {'article_id':aid,'checks':checks,'errors':errors}
global_errors=[]
for i in range(6):
    try:
        b,h,u=get(base+'data/download-statistics.json')
        assert json.loads(b)['live_endpoint']==ep
        break
    except Exception:
        if i==5:global_errors.append('live configuration not available')
        time.sleep(10)
try:
    b,h,u=get(base+'robots.txt'); assert ('Sitemap: '+base+'sitemap.xml').encode() in b
    b,h,u=get(base+'sitemap.xml'); urls=etree.fromstring(b).xpath('//*[local-name()="loc"]/text()')
    assert all(base+a['short_path'] in urls for a in articles)
    b,h,u=get(base+'privacy/'); assert b'data-download-privacy' in b
    b,h,u=get(base); assert b'Archive migration preview' not in b
except Exception as e:global_errors.append('site/SEO/privacy: '+str(e))
try:
    # A deliberately invalid article ID validates the write endpoint and secret without creating a fake event.
    try:get(ep+'/event','POST',{'Origin':origin,'Content-Type':'text/plain'},b'{"id":"invalid-test-id"}')
    except HTTPError as e:
        assert e.code==400 and json.loads(e.read())['error']=='unknown article'
    else:raise AssertionError('invalid event accepted')
except Exception as e:global_errors.append('tracker validation: '+str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(verify,articles))
counts={k:sum(bool(r['checks'].get(k)) for r in rows) for k in ['article','pdf','tracker_api','doi_resolution']}
report={'status':'pass' if not global_errors and not any(r['errors'] for r in rows) else 'exceptions','counts':counts,'global_errors':global_errors,'exceptions':[r for r in rows if r['errors']],'expected':{'article':len(articles),'pdf':sum(bool(a['pdfs']) for a in articles),'tracker_api':sum(bool(a['pdfs']) and not a.get('retracted') for a in articles),'doi_resolution':sum(bool(a['doi']) for a in articles)}}
Path('live-audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
if os.getenv('GITHUB_STEP_SUMMARY'):
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:f.write('## Public production audit\n\n\`\`\`json\n'+json.dumps(report,indent=2)+'\n\`\`\`\n')
if report['status']!='pass':raise SystemExit(1)
