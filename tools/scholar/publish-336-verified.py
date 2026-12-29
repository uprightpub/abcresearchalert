from pathlib import Path
from hashlib import sha256
from lxml import html,etree
import json,shutil
root=Path('site')
source='article/view/336/748.pdf'
path='article/view/336/748-optimized.pdf'
src=root/source; dst=root/path
cand=Path('verified-candidate/candidates/336.pdf')
op=json.loads(Path('verified-candidate/optimization.json').read_text())['336']
digest=lambda p:sha256(p.read_bytes()).hexdigest()
assert op['status']=='candidate_verified' and op['attempts'][-1]['pass']
assert op['attempts'][-1]['pages_rendered']==111
assert op['attempts'][-1]['min_color_ssim']>=0.985 and op['attempts'][-1]['min_page_ssim']>=0.985
assert digest(src)==op['source_sha256']=='fc808b16801cf35a83fbdfe7e72bfa064a472d1d0cec939563d3bc6667aab647'
assert digest(cand)==op['candidate_sha256']=='4d40838f8689081bc2fd7f45bac2d0ee7fd7a2c2caaa267f3a309247cc22714c'
assert cand.stat().st_size<=5_000_000
shutil.copy2(cand,dst)
mapping=root/'data/scholar-pdf-variants.json'
variant=json.loads(mapping.read_text())
variant['336']={'source':source,'source_sha256':digest(src),'path':path,'sha256':digest(dst),'bytes':dst.stat().st_size,'verification':op['attempts'][-1],'audit_run':52437462902}
assert '250' in variant
mapping.write_text(json.dumps(variant,indent=2)+'\n')
f=root/'2018/20/index.html';d=html.parse(str(f)).getroot()
base='https://abcresearchalert.com/'
m=d.xpath('//meta[@name="citation_pdf_url"]');assert len(m)==1 and m[0].get('content') in [base+source,base+path]
m[0].set('content',base+path)
button=d.xpath('//a[contains(@href,$p)]',p=source);assert len(button)==1
if not d.xpath('//a[contains(@href,$p)]',p=path):
    q=etree.Element('p',attrib={'class':'scholar-pdf-variant'})
    a=etree.SubElement(q,'a',href='../../'+path);a.text='Optimized PDF (3.91 MB)'
    button[0].addnext(q)
f.write_text('<!doctype html>\n'+html.tostring(d,encoding='unicode',method='html'),encoding='utf-8')
print('Verified candidate',digest(dst),dst.stat().st_size)
