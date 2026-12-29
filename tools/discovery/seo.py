#!/usr/bin/env python3
"""Maintain machine-readable article metadata and Scholar crawl-readiness checks."""
from pathlib import Path
from lxml import html, etree
import json, re
root=Path("site")
base="https://abcresearchalert.com/"
articles=json.loads((root/"data/articles.json").read_text())
counts={"canonical_articles":0,"scholarly_article_jsonld":0,"citation_metadata_complete":0,"pdf_url":0}
warnings=[]
def meta(head,name,value,property=False):
    attr="property" if property else "name"
    for old in head.xpath('./meta[@'+attr+'=$n]',n=name):head.remove(old)
    etree.SubElement(head,"meta",attrib={attr:name,"content":value})
for a in articles:
    url=base+a["short_path"]
    f=root/a["short_path"]/"index.html"
    raw=f.read_text(encoding="utf-8")
    d=html.fromstring(raw); head=d.find("head")
    assert head.xpath('./link[@rel="canonical"]/@href')==[url]
    def values(n):return head.xpath('./meta[@name=$n]/@content',n=n)
    assert values("citation_title")==[a["title"]] and values("citation_author")==a["authors"]
    assert values("citation_publication_date")==[a["date"]]
    assert values("citation_abstract_html_url")==[url]
    counts["canonical_articles"]+=1
    counts["citation_metadata_complete"]+=1
    intro=" ".join(a["abstract"].split())
    desc=intro if len(intro)<=160 else intro[:157].rsplit(" ",1)[0]+"…"
    meta(head,"description",desc)
    meta(head,"og:title",a["title"],True)
    meta(head,"og:description",desc,True)
    meta(head,"og:url",url,True)
    meta(head,"og:type","article",True)
    for old in head.xpath('./script[@data-abcra-seo]'):head.remove(old)
    if not a.get("retracted"):
        obj={"@context":"https://schema.org","@type":"ScholarlyArticle","@id":url+"#article","url":url,"mainEntityOfPage":url,"headline":a["title"],"description":intro,"datePublished":a["date"].replace("/","-"),"author":[{"@type":"Person","name":n} for n in a["authors"]],"isPartOf":{"@type":"Periodical","name":"ABC Research Alert","issn":"2413-5224"}}
        if a["doi"]:obj["identifier"]={"@type":"PropertyValue","propertyID":"DOI","value":a["doi"]}
        if a["firstpage"]:obj["pageStart"]=a["firstpage"]
        if a["lastpage"]:obj["pageEnd"]=a["lastpage"]
        if a["keywords"]:obj["keywords"]=a["keywords"]
        if a["pdfs"]:obj["encoding"]=[{"@type":"MediaObject","contentUrl":base+p["path"],"encodingFormat":"application/pdf"} for p in a["pdfs"]]
        s=etree.SubElement(head,"script",type="application/ld+json",attrib={"data-abcra-seo":"scholarly-article"})
        s.text=json.dumps(obj,ensure_ascii=False).replace("<","\\u003c")
        counts["scholarly_article_jsonld"]+=1
    variants_path=root/"data/scholar-pdf-variants.json"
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
        if (root/preferred).stat().st_size>5_000_000:warnings.append({"article":a["id"],"pdf_bytes":(root/preferred).stat().st_size,"reason":"PDF exceeds Scholar recommended 5 MB"})
    if not a["pdfs"]:warnings.append({"article":a["id"],"reason":"No source PDF; no PDF URL fabricated"})
    changed='<!doctype html>\n'+html.tostring(d,encoding="unicode",method="html")
    if changed!=raw:f.write_text(changed,encoding="utf-8")
# A static archive browse path remains in place; no artificial links or indexing claims.
report={"status":"pass","counts":counts,"warnings":warnings,"note":"Technical metadata readiness only; actual Google Scholar inclusion is independent."}
(root/"data/seo-audit.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report))
