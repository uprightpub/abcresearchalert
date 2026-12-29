from pathlib import Path
from hashlib import sha256
from lxml import html,etree
import json,shutil
root=Path('site')
src=root/'article/view/250/627.pdf'
cand=Path('verified-candidate/candidates/250.pdf')
op=json.loads(Path('verified-candidate/optimization.json').read_text())['250']
digest=lambda p:sha256(p.read_bytes()).hexdigest()
assert op['status']=='candidate_verified' and op['attempts'][-1]['pass']
assert digest(src)==op['source_sha256']=='1c1f30dd5430a67067af2fa032c86ec8286b11b51c1d9ef556068fe54408bcb0'
assert digest(cand)==op['candidate_sha256']=='a7c810f50acfc252e12b419de626ec592ffe3d19fff87de5e6e1679255a16648'
assert cand.stat().st_size<=5_000_000
path='article/view/250/627-optimized.pdf'
dst=root/path
shutil.copy2(cand,dst)
variant={'250':{'source':'article/view/250/627.pdf','source_sha256':digest(src),'path':path,'sha256':digest(dst),'bytes':dst.stat().st_size,'verification':op['attempts'][-1],'audit_run':52434653979}}
(root/'data/scholar-pdf-variants.json').write_text(json.dumps(variant,indent=2)+'\n')
# Keep canonical URL, existing full-text button, and source DOI/PDF intact.
f=root/'2019/11/index.html';d=html.parse(str(f)).getroot()
original='https://abcresearchalert.com/article/view/250/627.pdf'
preferred='https://abcresearchalert.com/'+path
m=d.xpath('//meta[@name="citation_pdf_url"]');assert len(m)==1 and m[0].get('content')==original
m[0].set('content',preferred)
button=d.xpath('//a[@href="../../article/view/250/627.pdf"]');assert len(button)==1
p=etree.Element('p',attrib={'class':'scholar-pdf-variant'})
a=etree.SubElement(p,'a',href='../../'+path);a.text='Optimized PDF (3.52 MB)'
button[0].addnext(p)
f.write_text('<!doctype html>\n'+html.tostring(d,encoding='unicode',method='html'),encoding='utf-8')
# Maintain future audits: verify approved variant against original and checksum.
f=Path('tools/final-audit.py');s=f.read_text()
old="  check(base+p['path'] in meta(d,'citation_pdf_url'),f'{i} citation PDF mismatch')"
new="""  variants_path=root/'data/scholar-pdf-variants.json'
  variant=(json.loads(variants_path.read_text()).get(str(i),{}) if variants_path.is_file() else {})
  preferred=p['path']
  if variant.get('source')==p['path']:
   candidate=root/variant['path']
   valid=(candidate.is_file() and candidate.stat().st_size<=5_000_000 and sha256(candidate.read_bytes()).hexdigest()==variant['sha256'] and variant['source_sha256']==p['sha256'])
   check(valid,f'{i} optimized PDF validation failed')
   if valid:preferred=variant['path']
  check(base+preferred in meta(d,'citation_pdf_url'),f'{i} citation PDF mismatch')"""
assert s.count(old)==1
f.write_text(s.replace(old,new))
f=Path('tools/discovery/seo.py');s=f.read_text()
old='    for p in a["pdfs"]:\n        assert base+p["path"] in values("citation_pdf_url")\n        assert (root/p["path"]).is_file()\n        counts["pdf_url"]+=1\n        if p["size"]>5*1024*1024:warnings.append({"article":a["id"],"pdf_bytes":p["size"],"reason":"PDF exceeds Scholar recommended 5 MB"})'
new='''    variants_path=root/"data/scholar-pdf-variants.json"
    variant=json.loads(variants_path.read_text()).get(str(a["id"]),{}) if variants_path.is_file() else {}
    for p in a["pdfs"]:
        preferred=p["path"]
        if variant.get("source")==p["path"]:
            from hashlib import sha256
            cf=root/variant["path"]
            assert cf.is_file() and cf.stat().st_size<=5_000_000 and sha256(cf.read_bytes()).hexdigest()==variant["sha256"] and variant["source_sha256"]==p["sha256"]
            preferred=variant["path"]
            meta(head,"citation_pdf_url",base+preferred)
            if not d.xpath('//a[contains(@href,$p)]',p=preferred):
                import os
                original=d.xpath('//a[contains(@href,$p)]',p=p["path"])
                assert original
                q=etree.Element("p",attrib={"class":"scholar-pdf-variant"})
                link=etree.SubElement(q,"a",href=os.path.relpath(cf,f.parent));link.text="Optimized PDF"
                original[0].addnext(q)
        assert base+preferred in values("citation_pdf_url")
        assert (root/p["path"]).is_file()
        counts["pdf_url"]+=1
        if (root/preferred).stat().st_size>5_000_000:warnings.append({"article":a["id"],"pdf_bytes":(root/preferred).stat().st_size,"reason":"PDF exceeds Scholar recommended 5 MB"})'''
assert s.count(old)==1
f.write_text(s.replace(old,new))
print('Verified candidate',digest(dst),dst.stat().st_size)
