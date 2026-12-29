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
opt={}
for a in articles:
    aid=str(a['id'])
    if aid not in ('250','336'): continue
    p=a['pdfs'][0]; src=root/p['path']
    assert sha(src)==p['sha256']
    dst=candidate_dir/f'{aid}.pdf'; attempts=[]
    for dpi,quality in [(200,95),(180,90),(150,85),(120,80)]:
        cmd=['gs','-q','-dSAFER','-dBATCH','-dNOPAUSE','-sDEVICE=pdfwrite','-dCompatibilityLevel=1.7','-dDetectDuplicateImages=true','-dCompressFonts=true','-dSubsetFonts=true','-dEmbedAllFonts=true','-dDownsampleColorImages=true','-dColorImageDownsampleType=/Bicubic',f'-dColorImageResolution={dpi}','-dDownsampleGrayImages=true','-dGrayImageDownsampleType=/Bicubic',f'-dGrayImageResolution={dpi}','-dAutoFilterColorImages=false','-dColorImageFilter=/DCTEncode','-dAutoFilterGrayImages=false','-dGrayImageFilter=/DCTEncode',f'-dJPEGQ={quality}',f'-sOutputFile={dst}',str(src)]
        try:
            rc,txt,err=run(*cmd)
            if rc or not dst.exists(): raise RuntimeError(err[-300:])
            rec={'dpi':dpi,'quality':quality,'bytes':dst.stat().st_size}
            if dst.stat().st_size<=5_000_000:
                rec.update(compare(src,dst))
                if rec.get('pass'):
                    with fitz.open(src) as aa,fitz.open(dst) as bb:
                        for i in sorted({0,len(aa)//2,len(aa)-1}):
                            for tag,doc in [('original',aa),('candidate',bb)]:
                                doc[i].get_pixmap(matrix=fitz.Matrix(1.3,1.3),alpha=False).save(out/f'{aid}-{tag}-page-{i+1}.png')
                    opt[aid]={'status':'candidate_verified','source_sha256':sha(src),'candidate_sha256':sha(dst),'attempts':attempts+[rec]}
                    break
            attempts.append(rec)
        except Exception as e: attempts.append({'dpi':dpi,'quality':quality,'error':str(e)})
        dst.unlink(missing_ok=True)
    if aid not in opt: opt[aid]={'status':'held','attempts':attempts}
(out/'optimization.json').write_text(json.dumps(opt,indent=2))
print(json.dumps(opt,indent=2))
