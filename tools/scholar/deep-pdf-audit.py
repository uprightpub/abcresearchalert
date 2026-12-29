from pathlib import Path
from hashlib import sha256
from lxml import html
import csv, json, re, unicodedata, subprocess, math
import pymupdf as fitz
import numpy as np
from skimage.metrics import structural_similarity

root=Path('site')
out=Path('scholar-audit-output'); out.mkdir(exist_ok=True)
candidate_dir=out/'candidates'; candidate_dir.mkdir(exist_ok=True)
articles=json.loads((root/'data/articles.json').read_text())
base='https://abcresearchalert.com/'
def norm(s):
    return ''.join(ch for ch in unicodedata.normalize('NFKD',s or '').casefold() if ch.isalnum())
def sha(p): return sha256(p.read_bytes()).hexdigest()
def words(s): return set(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',s or '').casefold(),re.UNICODE))
def run(*args):
    p=subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=180)
    return p.returncode,p.stdout,p.stderr
def span_check(page,title):
    spans=[s for b in page.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans'] if s['text'].strip()]
    head=page.get_text()
    t=norm(title); h=norm(head)
    present=bool(t and t in h)
    title_words=words(title)
    overlap=len(title_words & words(head))/max(1,len(title_words))
    candidate=[s for s in spans if len(words(s['text']) & title_words)>=2]
    return present,round(overlap,3),round(max([s['size'] for s in candidate],default=0),2),round(max([s['size'] for s in spans],default=0),2)
def compare(src,dst):
    with fitz.open(src) as a, fitz.open(dst) as b:
        if len(a)!=len(b):return {'pass':False,'reason':'page count changed'}
        match=True; geometry=True; links=True; scores=[]
        for pa,pb in zip(a,b):
            match &= pa.get_text()==pb.get_text()
            geometry &= pa.rect==pb.rect and pa.rotation==pb.rotation
            la,lb=pa.get_links(),pb.get_links()
            links &= [(x.get('kind'),x.get('uri'),x.get('page'),str(x.get('from'))) for x in la]==[(x.get('kind'),x.get('uri'),x.get('page'),str(x.get('from'))) for x in lb]
            aa=pa.get_pixmap(matrix=fitz.Matrix(1.25,1.25),colorspace=fitz.csGRAY,alpha=False)
            bb=pb.get_pixmap(matrix=fitz.Matrix(1.25,1.25),colorspace=fitz.csGRAY,alpha=False)
            if (aa.width,aa.height)!=(bb.width,bb.height): return {'pass':False,'reason':'render geometry changed'}
            scores.append(float(structural_similarity(np.frombuffer(aa.samples,dtype=np.uint8).reshape(aa.height,aa.width),np.frombuffer(bb.samples,dtype=np.uint8).reshape(bb.height,bb.width),data_range=255)))
        rc,ta,_=run('pdftotext',str(src),'-'); rd,tb,_=run('pdftotext',str(dst),'-')
        return {'pass':bool(match and geometry and links and rc==rd==0 and ta==tb and min(scores)>=0.985),'page_text_exact':bool(match),'poppler_text_exact':bool(rc==rd==0 and ta==tb),'geometry_equal':bool(geometry),'links_equal':bool(links),'min_page_ssim':round(min(scores),6),'mean_page_ssim':round(sum(scores)/len(scores),6),'pages_rendered':len(scores)}
def optimize(src,aid):
    dst=candidate_dir/f'{aid}.pdf'; attempts=[]
    for dpi,quality in [(0,0),(240,94),(210,92),(180,90),(160,88)]:
        try:
            with fitz.open(src) as d:
                if d.is_encrypted or d.get_sigflags()>0: return {'status':'held','reason':'encrypted or signed document'}
                if dpi: d.rewrite_images(dpi_threshold=dpi+30,dpi_target=dpi,quality=quality,lossy=True,lossless=True,bitonal=False)
                d.save(dst,garbage=4,deflate=True,deflate_images=True,deflate_fonts=True,use_objstms=1)
            size=dst.stat().st_size
            rec={'dpi':dpi,'quality':quality,'bytes':size}
            if size<=5_000_000:
                rec.update(compare(src,dst))
                if rec.get('pass'):
                    with fitz.open(src) as a,fitz.open(dst) as b:
                        for i in sorted({0,len(a)//2,len(a)-1}):
                            for tag,doc in [('original',a),('candidate',b)]:
                                doc[i].get_pixmap(matrix=fitz.Matrix(1.3,1.3),alpha=False).save(out/f'{aid}-{tag}-page-{i+1}.png')
                    return {'status':'candidate_verified','source_sha256':sha(src),'candidate_sha256':sha(dst),'attempts':attempts+[rec]}
            attempts.append(rec)
        except Exception as e: attempts.append({'dpi':dpi,'quality':quality,'error':str(e)})
        dst.unlink(missing_ok=True)
    return {'status':'held','attempts':attempts}
rows=[]; missing=[]; opt={}
for a in articles:
    aid=str(a['id']); pagepath=root/a['short_path']/'index.html'; h=html.parse(str(pagepath))
    meta=lambda n: h.xpath('//meta[@name=$n]/@content',n=n)
    canonical=h.xpath('//link[@rel="canonical"]/@href')
    if not a['pdfs']:
        missing.append({'id':aid,'title':a['title'],'doi':a.get('doi'),'retracted':a.get('retracted',False)});continue
    for p in a['pdfs']:
        file=root/p['path']
        row={'id':aid,'title':a['title'],'doi':a.get('doi'),'url':base+a['short_path'],'path':p['path'],'bytes':file.stat().st_size,'checksum_ok':sha(file)==p['sha256'],'html_title_match':meta('citation_title')==[a['title']],'html_author_match':meta('citation_author')==a['authors'],'html_doi_match':meta('citation_doi')==[a['doi']],'html_pdf_match':base+p['path'] in meta('citation_pdf_url'),'html_indexable':not any('noindex' in x.lower() for x in meta('robots')),'canonical_match':canonical==[base+a['short_path']],'scholar_search_url':'https://scholar.google.com/scholar?q='+__import__('urllib.parse',fromlist=['quote']).quote('"'+a['title']+'"')}
        try:
            with fitz.open(file) as doc:
                row.update(pages=len(doc),encrypted=doc.is_encrypted,needs_password=doc.needs_pass,copy_allowed=bool(doc.permissions & fitz.PDF_PERM_COPY),pdf_title=doc.metadata.get('title','') if doc.metadata else '',pdf_author=doc.metadata.get('author','') if doc.metadata else '')
                texts=[pg.get_text() for pg in doc]
                first=texts[0]; alltext='\n'.join(texts)
                title_match,overlap,tsize,maxsize=span_check(doc[0],a['title'])
                row.update(first_page_title_exact=title_match,first_page_title_word_coverage=overlap,title_candidate_font_pt=tsize,largest_first_page_font_pt=maxsize,first_page_author_count=sum(bool(norm(x) and norm(x) in norm(first)) for x in a['authors']),author_count=len(a['authors']),text_chars=len(norm(alltext)),empty_text_pages=sum(not norm(t) for t in texts),replacement_characters=alltext.count('\ufffd'),reference_heading=bool(re.search(r'(?im)^\s*(references|bibliography|works cited|literature cited|reference)\s*[:.]?\s*$',alltext)),embedded_title_match=bool(row['pdf_title'] and norm(row['pdf_title'])==norm(a['title'])),embedded_author_contains_first=bool(a['authors'] and norm(a['authors'][0]) in norm(row['pdf_author'])))
            rc,txt,err=run('pdftotext',str(file),'-');row['poppler_text_ok']=rc==0 and len(norm(txt))>100
            rc,fonts,err=run('pdffonts',str(file)); fr=[x.split() for x in fonts.splitlines()[2:] if x.strip()]
            row['font_count']=len(fr);row['fonts_without_unicode_map']=sum(len(x)>=5 and x[-3]=='no' for x in fr);row['fonts_not_embedded']=sum(len(x)>=5 and x[-5]=='no' for x in fr)
            row['flags']=[label for condition,label in [(not row['checksum_ok'],'checksum mismatch'),(row['bytes']>5_000_000,'over 5 MB'),(not row['poppler_text_ok'],'text extraction failure'),(row['encrypted'] or not row['copy_allowed'],'encryption/copy restriction'),(not title_match and overlap<0.8,'first-page title not reliably matched'),(row['first_page_author_count']<row['author_count'],'first-page author match incomplete'),(row['replacement_characters']>0,'replacement characters'),(row['fonts_without_unicode_map']>0,'font Unicode mapping warning'),(not row['reference_heading'],'reference heading not recognized'),(not row['embedded_title_match'],'embedded title missing or differs'),(not row['embedded_author_contains_first'],'embedded author missing or differs'),(not all(row[k] for k in ('html_title_match','html_author_match','html_doi_match','html_pdf_match','html_indexable','canonical_match')),'HTML metadata mismatch')] if condition]
        except Exception as e: row['error']=str(e);row['flags']=['PDF inspection error']
        rows.append(row)
        if aid in ('250','336') and row['checksum_ok'] and row['bytes']>5_000_000: opt[aid]=optimize(file,aid)
summary={'records':len(articles),'pdfs':len(rows),'missing':missing,'flag_counts':{},'optimizations':opt,'scholar_indexing_status':'not verified; title query URLs only','audit_notes':'Embedded metadata and title/reference matching are heuristic; do not infer non-indexation from flags.'}
for r in rows:
    for f in r['flags']:summary['flag_counts'][f]=summary['flag_counts'].get(f,0)+1
report={'summary':summary,'articles':rows}
(out/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
fields=sorted({k for r in rows for k in r})
with (out/'audit.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
print(json.dumps(summary,ensure_ascii=False,indent=2))
