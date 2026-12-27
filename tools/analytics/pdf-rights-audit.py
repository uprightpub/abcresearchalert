from pathlib import Path
import sys,json,subprocess,tempfile,hashlib,re
root=Path('site')
sys.path.insert(0,'tools/preservation')
from zenodo_batch import prepare
from lxml import html
articles=json.loads((root/'data/articles.json').read_text())
results=[];rights=[]
for a in articles:
  aid=str(a['id'])
  f=root/a['short_path']/'index.html'
  d=html.parse(str(f))
  if not d.xpath('//a[contains(@href,"zenodo.org/records/")]'):
    status='excluded' if a.get('retracted') or not a.get('pdfs') else 'review'
    try:
      if status!='excluded':
        _,_,_,e=prepare(a)
        status='eligible';reason=e
      else:reason='Retracted or missing original PDF'
    except Exception as e:reason=str(e)
    rights.append({'article':aid,'doi':a.get('doi'),'status':status,'reason':reason})
  for p in a['pdfs']:
    path=root/p['path']
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==p['sha256']
    r=subprocess.run(['pdftotext',str(path),'-'],capture_output=True,timeout=90)
    chars=len(re.sub(r'\s+','',r.stdout.decode('utf-8','replace')))
    row={'article':aid,'bytes':len(data),'text_characters':chars,'extractable':r.returncode==0 and chars>100,'checksum_verified':True}
    if len(data)>5_000_000:
      with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'candidate.pdf'
        q=subprocess.run(['qpdf','--object-streams=generate','--recompress-flate','--compression-level=9',str(path),str(out)],capture_output=True,timeout=180)
        if q.returncode in (0,3) and out.is_file():
          t=subprocess.run(['pdftotext',str(out),'-'],capture_output=True,timeout=90)
          row.update(candidate_bytes=out.stat().st_size,text_unchanged=t.returncode==0 and t.stdout==r.stdout,original_retained=True)
    results.append(row)
report={'pdfs':results,'license_review':rights,'missing':[{'article':a['id'],'doi':a['doi'],'retracted':a.get('retracted',False)} for a in articles if not a['pdfs']]}
Path('scholar-pdf-rights-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print('PDFs:',len(results),'extractable:',sum(x['extractable'] for x in results),'rights review:',len(rights))
