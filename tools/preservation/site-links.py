#!/usr/bin/env python3
"""Publish only verified preservation links, keeping article metadata and local PDFs intact."""
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html, etree
from collections import Counter
import json, os, re

ROOT=Path("site")
INV=Path("tools/preservation/zenodo-inventory.json")
CSS="assets/preservation-links.css"
BASE="https://abcresearchalert.com/"
LABEL="View on Zenodo"
def has_class(token):
    return 'contains(concat(" ",normalize-space(@class)," ")," '+token+' ")'
def write_doc(p,doc):
    result='<!doctype html>\n'+html.tostring(doc,encoding="unicode",method="html")
    if p.read_text(encoding="utf-8")!=result:
        p.write_text(result,encoding="utf-8")
def load():
    inventory=json.loads(INV.read_text())
    articles=json.loads((ROOT/"data/articles.json").read_text())
    routes=json.loads((ROOT/"data/article-routes.json").read_text())
    byid={str(a["id"]):a for a in articles}
    assert len(byid)==len(articles) and set(byid)==set(routes)
    rows=inventory["records"]
    assert len({str(r["article_id"]) for r in rows})==len(rows)
    approved={}
    for row in rows:
        if row.get("deposit_status")!="published_verified" or row.get("publication_status")!="published_verified":
            continue
        aid=str(row["article_id"])
        assert aid in byid, ("unknown article",aid)
        a=byid[aid];url=row["zenodo_record_url"];record_id=row["zenodo_record_id"]
        assert row["doi"]==a["doi"] and a["doi"], ("DOI mismatch",aid)
        assert row["article_url"]==BASE+routes[aid] and len(a["pdfs"])==1 and not a.get("retracted"), ("source mismatch",aid)
        assert isinstance(record_id,int) and url==f"https://zenodo.org/records/{record_id}", ("unexpected Zenodo URL",aid)
        assert row["pdfs"][0]["sha256"]==a["pdfs"][0]["sha256"], ("PDF checksum manifest mismatch",aid)
        approved[aid]=row
    assert len({r["doi"].lower() for r in approved.values()})==len(approved)
    assert len({r["zenodo_record_id"] for r in approved.values()})==len(approved)
    return inventory,articles,routes,approved

def patch_page(path,a,route,row):
    aid=str(a["id"])
    doc=html.parse(str(path)).getroot()
    head=doc.find("head")
    assert head.xpath('./link[@rel="canonical"]/@href')==[BASE+route], ("canonical changed",str(path))
    expected=[a["doi"]] if a["doi"] else []
    assert head.xpath('./meta[@name="citation_doi"]/@content')==expected, ("DOI changed",str(path))
    panels=[p for p in doc.xpath('//aside/div['+has_class("panel")+']') if p.xpath('./h3[normalize-space(.)="Full text"]')]
    assert len(panels)==1, ("Full text panel missing",str(path))
    panel=panels[0]
    h=panel.xpath('./h3')[0]; h.set("class","full-text-title")
    for link in head.xpath('./link[@data-preservation-style]'): link.drop_tree()
    style=os.path.relpath(ROOT/CSS,path.parent).replace(os.sep,"/")
    etree.SubElement(head,"link",rel="stylesheet",href=style,attrib={"data-preservation-style":"true"})
    for existing in panel.xpath('./p['+has_class("zenodo-preservation")+']'): existing.drop_tree()
    cert=panel.xpath('./p['+has_class("certificate-download")+']')
    assert len(cert)==1 and len(cert[0].xpath('./a[normalize-space(.)="Download Certificate"]'))==1, ("certificate missing",str(path))
    assert cert[0][0].get("target")=="_blank"
    pdf=panel.xpath('./a['+has_class("button")+']')
    assert len(pdf)==(1 if a["pdfs"] else 0), ("unexpected PDF button",str(path))
    if row:
        assert pdf and panel.index(pdf[0])+1==panel.index(cert[0])
        p=etree.Element("p",attrib={"class":"zenodo-preservation"})
        etree.SubElement(p,"a",href=row["zenodo_record_url"],target="_blank",rel="noopener noreferrer",attrib={"class":"button zenodo-button","aria-label":"View this article on Zenodo (opens in a new tab)"}).text=LABEL
        cert[0].addnext(p)
        assert panel.index(p)==panel.index(cert[0])+1
    assert doc.xpath('//a['+has_class("zenodo-button")+']/@href')==([row["zenodo_record_url"]] if row else [])
    write_doc(path,doc)

def update_policy(count):
    p=ROOT/"preservation/index.html"; d=html.parse(str(p)).getroot()
    content=d.xpath('//div['+has_class("info-content")+']/div['+has_class("panel")+']')
    assert len(content)==1
    for n in content[0].xpath('.//*[@data-zenodo-policy]'):n.drop_tree()
    section=etree.SubElement(content[0],"section",attrib={"data-zenodo-policy":"true"})
    etree.SubElement(section,"h2").text="Zenodo preservation"
    etree.SubElement(section,"p").text=f"ABC Research Alert maintains verified preservation copies of {count} archived articles in Zenodo. Each deposited article retains its original Crossref DOI and is available under the verified article license. The View on Zenodo link on the article page provides direct access to its preservation copy."
    etree.SubElement(section,"p").text="Articles without a Zenodo link have not yet been confirmed for deposit. This does not change the original journal publication or its DOI."
    write_doc(p,d)

def main():
    inventory,articles,routes,approved=load()
    assert (ROOT/CSS).is_file()
    counts=Counter()
    for a in articles:
        aid=str(a["id"]);route=routes[aid];row=approved.get(aid)
        for path in (ROOT/route/"index.html",ROOT/f"article/view/{aid}/index.html"):
            patch_page(path,a,route,row);counts["article_pages_checked"]+=1
            if row: counts["pages_with_verified_zenodo_link"]+=1
        counts["canonical_articles_with_zenodo_link" if row else "canonical_articles_without_zenodo_link"]+=1
    assert counts["canonical_articles_with_zenodo_link"]==len(approved)
    assert counts["pages_with_verified_zenodo_link"]==2*len(approved)
    update_policy(len(approved))
    report={"status":"pass","inventory_date":inventory["preservation_audit"]["date"],"counts":dict(counts),
        "unique_doi_mappings":len(approved),"unique_zenodo_records":len(approved),
        "unlinked_license_review":inventory["preservation_audit"]["license_review_required"],
        "unlinked_excluded":inventory["preservation_audit"]["excluded_missing_pdf_or_doi_or_retracted"],
        "source_publication_doi_and_canonical_unchanged":True,
        "verification":"Verified publication inventory matched to article metadata and source PDF checksum manifest; all canonical pages and legacy routes checked; only confirmed links shown; all links open in new tab."}
    (ROOT/"data/preservation-link-audit.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("PRESERVATION_LINK_AUDIT",json.dumps(report),flush=True)
if __name__=="__main__": main()
