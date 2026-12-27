#!/usr/bin/env python3
"""ABC Research Alert archive preservation. Never substitute a new DOI."""
import argparse, datetime, json, hashlib, html, pathlib, os, re, subprocess, time, urllib.parse
from zenodo_pilot import api
ROOT=pathlib.Path(__file__).resolve().parents[2]
SITE=ROOT/"site"
LICENSE_URL="https://creativecommons.org/licenses/by-nc/4.0/"
PILOT="677"
def clean(s): return " ".join(str(s or "").split())
def normalized(s): return re.sub(r"[^a-z0-9]+","",str(s).casefold())
def names(r):
    # The journal's original APA citation gives surnames; match each against original author order.
    authors=[clean(n) for n in r["authors"]]
    special={"588":["Roy, Shovon","Jonaed"],"561":["Moniruzzaman","Ullah, Safi"],
             "477":["Rahman, Md. Ziaur","Rashid, S.M. Harun-ur-","Azam, Md. Golam","Nuruzzaman, Md.","Rahman, Md. Gausur"]}
    if str(r["id"]) in special: formatted=special[str(r["id"])]
    else:
        pre=re.split(r"\s+\(\d{4}\)",r["citation"],maxsplit=1)[0]
        pre=re.sub(r",\s*&\s*|\s+&\s+",", ",pre)
        chunks=[clean(p) for p in pre.split(",")]
        if len(chunks)!=2*len(authors): raise ValueError("unresolved creator surname")
        formatted=[]
        for i,n in enumerate(authors):
            family=chunks[2*i]
            if not family or not n.casefold().endswith(family.casefold()): raise ValueError("creator surname mismatch")
            given=n[:-len(family)].strip()
            formatted.append(family+(", "+given if given else ""))
    if len(formatted)!=len(authors) or any(normalized(n)!=normalized(" ".join(reversed(f.split(", ",1)))) for n,f in zip(authors,formatted)):
        raise ValueError("creator spelling/order mismatch")
    affiliations=r.get("affiliations",[])
    return [dict(name=f,**({"affiliation":clean(affiliations[i])} if len(affiliations)==len(authors) and clean(affiliations[i]) else {})) for i,f in enumerate(formatted)]
def prepare(r):
    if r.get("retracted") or not r.get("doi") or len(r.get("pdfs",[]))!=1: raise ValueError("retracted or missing original DOI/PDF")
    if not re.fullmatch(r"10\.\d{4,9}/\S+",r["doi"]): raise ValueError("invalid original DOI")
    p=r["pdfs"][0]; path=(SITE/p["path"]).resolve()
    if not path.is_relative_to(SITE.resolve()): raise ValueError("invalid PDF path")
    data=path.read_bytes()
    if not data.startswith(b"%PDF-") or len(data)!=p["size"] or hashlib.sha256(data).hexdigest()!=p["sha256"]: raise ValueError("PDF integrity failure")
    source=clean(r.get("license",""))
    individual=LICENSE_URL in r.get("license_urls",[]) and "Creative Commons Attribution-NonCommercial 4.0" in source
    # Check the PDF's own licensing statement for legacy articles without individual license links.
    extracted=subprocess.run(["pdftotext","-f","1","-l","2",str(path),"-"],capture_output=True,timeout=20)
    if extracted.returncode!=0: raise ValueError("PDF text extraction failed")
    first=clean(extracted.stdout.decode("utf-8","replace")).casefold()
    links=re.findall(r"creativecommons\.org/licenses/([a-z-]+)/(?:[ \t]*)?([0-9.]+)",first)
    conflicting=any(kind!="by-nc" or ver.rstrip(".")!="4.0" for kind,ver in links)
    direct=any(kind=="by-nc" and ver.rstrip(".")=="4.0" for kind,ver in links) or bool(re.search(r"creative commons attribution[\s-]+non[\s-]*commercial(?:\s+international)?\s+4\.0",first))
    if conflicting: raise ValueError("conflicting license link in PDF")
    if not individual and not (direct and "CC BY-NC 4.0 International License" in source): raise ValueError("individual license not established by PDF and source policy")
    date=datetime.date.fromisoformat(r["date"].replace("/","-")).isoformat()
    # Preserve exact stated copyright, if supplied; do not invent one for older content.
    match=re.search(r"Copyright \(c\) .*?(?= This work is licensed)",source)
    copyright=match.group(0) if match else ""
    meta={"title":r["title"],"upload_type":"publication","publication_type":"article","publication_date":date,
          "creators":names(r),"description":"<p>"+html.escape(r["abstract"])+"</p><p>Original publication: "+html.escape(r["citation"])+"</p>",
          "access_right":"open","license":"cc-by-nc-4.0","doi":r["doi"],"journal_title":"ABC Research Alert","journal_volume":str(r["volume"]),
          "journal_issue":str(r["issue"]),"journal_pages":"-".join(filter(None,[str(r.get("firstpage") or ""),str(r.get("lastpage") or "")])),
          "keywords":r["keywords"]}
    return meta,data,copyright,"individual-metadata" if individual else "pdf-and-journal-policy"
def owned(token):
    records=[]
    for page in range(1,101):
        x=api("/api/deposit/depositions?"+urllib.parse.urlencode({"page":page,"size":100}),token)
        if not isinstance(x,list): raise ValueError("unexpected account deposit listing")
        records.extend(x)
        if len(x)<100: return records
    raise ValueError("account scan incomplete")

def enrich(meta, copyright):
    # The original DOI is supplied through the documented legacy DOI field.
    # Include publisher/ISSN in plain metadata as well as dedicated fields.
    m=dict(meta)
    m["publisher"]="Asian Business Consortium"
    m["journal_issn"]="2413-5224"
    if copyright: m["copyright"]=copyright
    m["description"] += "<p>Original publisher: Asian Business Consortium. Journal ISSN: 2413-5224.</p>"
    return m
def rdm_payload(meta, copyright):
    creators=[]
    for c in meta["creators"]:
        n=c["name"].split(", ",1)
        person={"type":"personal","family_name":n[0]}
        if len(n)>1: person["given_name"]=n[1]
        creator={"person_or_org":person}
        if c.get("affiliation"): creator["affiliations"]=[{"name":c["affiliation"]}]
        creators.append(creator)
    m={"resource_type":{"id":"publication-article"},"title":meta["title"],"creators":creators,
       "publication_date":meta["publication_date"],"description":meta["description"],
       "publisher":"Asian Business Consortium","rights":[{"id":"cc-by-nc-4.0"}]}
    if copyright: m["copyright"]=copyright
    if meta.get("keywords"): m["subjects"]=[{"subject":k} for k in meta["keywords"] if k]
    return {"metadata":m,"access":{"record":"public","files":"public"},"files":{"enabled":True},
            "pids":{"doi":{"identifier":meta["doi"],"provider":"external"}},
            "custom_fields":{"journal:journal":{"title":"ABC Research Alert","issn":"2413-5224",
               "volume":meta["journal_volume"],"issue":meta["journal_issue"],"pages":meta["journal_pages"]}}}
def audit_fields(x):
    m=x.get("metadata") or {}
    p=x.get("pids") or {}
    return {"id":x.get("id"),"doi":m.get("doi") or x.get("doi") or (p.get("doi") or {}).get("identifier"),
        "provider":(p.get("doi") or {}).get("provider"),"publisher":m.get("publisher"),
        "issn":m.get("journal_issn") or (x.get("custom_fields",{}).get("journal:journal") or {}).get("issn"),
        "copyright":bool(m.get("copyright")),"submitted":x.get("submitted"),"keys":sorted(x.keys())}
def verify_doi(x, doi):
    fields=audit_fields(x)
    if fields["doi"]!=doi or fields["provider"] not in (None,"external"):
        raise ValueError("external DOI mismatch")
def create_test(rows, token):
    r=next(r for r in rows if str(r["id"])=="676")
    meta,data,copyright,evidence=prepare(r)
    doi=meta["doi"]
    for item in owned(token):
        m=item.get("metadata",{})
        if str(m.get("doi",item.get("doi",""))).casefold()==doi.casefold() or normalized(m.get("title",""))==normalized(meta["title"]):
            raise ValueError("Existing account deposit found: "+str(item.get("id")))
    found=api("/api/records?"+urllib.parse.urlencode({"q":'doi:"'+doi+'"',"size":100}),token)
    if not isinstance(found.get("hits",{}).get("hits"),list) or found["hits"]["hits"]:
        raise ValueError("Existing public record or search not verified")
    obj=api("/api/deposit/depositions",token,"POST",{"metadata":enrich(meta,copyright)})
    ident=obj.get("id")
    if not isinstance(ident,int): raise ValueError("unexpected draft ID")
    print("TEST_DRAFT_ID",ident,flush=True)
    legacy_path="/api/deposit/depositions/"+str(ident)
    path="/api/records/"+str(ident)+"/draft"
    current=api(legacy_path,token)
    verify_doi(current,doi)
    if current.get("submitted") is not False: raise ValueError("draft submitted unexpectedly")
    print("LEGACY_BEFORE",json.dumps(audit_fields(current)),flush=True)
    print("RDM_BEFORE",json.dumps(audit_fields(api(path,token))),flush=True)
    try:
        response=api(path,token,"PUT",rdm_payload(meta,copyright))
        print("RDM_UPDATE",json.dumps(audit_fields(response)),flush=True)
    except RuntimeError as e: print("RDM_UPDATE_FAILED",str(e),flush=True)
    current=api(legacy_path,token); verify_doi(current,doi)
    latest=api(path,token);verify_doi(latest,doi)
    print("LEGACY_AFTER",json.dumps(audit_fields(current)),flush=True)
    print("RDM_AFTER",json.dumps(audit_fields(latest)),flush=True)
    bucket=current.get("links",{}).get("bucket") or obj.get("links",{}).get("bucket")
    if not isinstance(bucket,str): raise ValueError("missing bucket")
    result=api(bucket.rstrip("/")+"/ABCRA-676.pdf",token,"PUT",data,"application/octet-stream")
    if result.get("size")!=len(data) or result.get("checksum")!="md5:"+hashlib.md5(data).hexdigest(): raise ValueError("upload checksum mismatch")
    print("TEST_UPLOADED",json.dumps({"id":ident,"doi":doi,"bytes":len(data)}),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--operation",choices=["audit","publish","test-draft"],default="audit");p.add_argument("--limit",type=int,default=1);args=p.parse_args()
    if not 1<=args.limit<=152: raise ValueError("invalid batch limit")
    raw=json.loads((SITE/"data/articles.json").read_text());rows=raw if isinstance(raw,list) else raw["articles"]
    if args.operation=="test-draft":
        token=os.environ.get("ZENODO_ACCESS_TOKEN","").strip()
        if not token: raise ValueError("missing draft-only API token")
        create_test(rows,token)
        return
    counts={}; results=[]; valid=[]
    def log(r,status,**details):
        rec={"id":str(r["id"]),"doi":r.get("doi"),"status":status,**details}
        results.append(rec);counts[status]=counts.get(status,0)+1
        print(json.dumps(rec,ensure_ascii=False),flush=True)
    for r in rows:
        try: meta,data,copyright,evidence=prepare(r)
        except (ValueError,KeyError,TypeError,FileNotFoundError,subprocess.TimeoutExpired) as e:
            log(r,"review_required",reason=str(e));continue
        valid.append(r)
        if args.operation=="audit": log(r,"eligible",license_evidence=evidence)
    if args.operation=="publish":
        token=os.environ.get("ZENODO_PUBLISH_TOKEN","").strip()
        if not token: raise ValueError("ZENODO_PUBLISH_TOKEN missing")
        existing=owned(token);processed=0
        for r in valid:
            if str(r["id"])==PILOT: log(r,"pilot_published",record_id=25675184);continue
            if processed>=args.limit: log(r,"not_attempted");continue
            meta,data,copyright,evidence=prepare(r)
            doi=meta["doi"]; title=normalized(meta["title"])
            match=[item for item in existing if str(item.get("metadata",{}).get("doi",item.get("doi",""))).casefold()==doi.casefold() or normalized(item.get("metadata",{}).get("title",""))==title]
            if match:
                item=match[0]; same=str(item.get("metadata",{}).get("doi",item.get("doi",""))).casefold()==doi.casefold()
                log(r,"already_published" if same and item.get("submitted") else "existing_deposit_review",record_id=item.get("id"));continue
            processed+=1
            found=api("/api/records?"+urllib.parse.urlencode({"q":'doi:"'+doi+'"',"size":100}),token)
            if not isinstance(found,dict) or not isinstance(found.get("hits",{}).get("hits"),list): raise ValueError("unexpected public search response")
            if found["hits"]["hits"]:
                log(r,"existing_public_record_review",record_id=found["hits"]["hits"][0].get("id"));continue
            ident=None
            try:
                obj=api("/api/deposit/depositions",token,"POST",{"metadata":meta})
                ident=obj.get("id")
                if not isinstance(ident,int): raise ValueError("unexpected draft response")
                current=api("/api/deposit/depositions/"+str(ident),token)
                if current.get("submitted") is not False or current.get("metadata",{}).get("doi")!=doi: raise ValueError("original DOI not retained")
                # Extend the legacy API draft with original publisher, copyright and ISSN using RDM metadata.
                path="/api/records/"+str(ident)+"/draft"
                rdm=api(path,token)
                if rdm.get("pids",{}).get("doi",{}).get("identifier")!=doi or rdm["pids"]["doi"].get("provider")!="external": raise ValueError("DOI not externally managed")
                payload={k:rdm[k] for k in ("metadata","access","pids","custom_fields","files") if k in rdm}
                payload["metadata"]["publisher"]="Asian Business Consortium"
                if copyright: payload["metadata"]["copyright"]=copyright
                payload.setdefault("custom_fields",{}).setdefault("journal:journal",{})["issn"]="2413-5224"
                payload["files"]={"enabled":True}
                api(path,token,"PUT",payload)
                check=api(path,token)
                if check.get("pids",{}).get("doi",{}).get("identifier")!=doi or check["pids"]["doi"].get("provider")!="external" or check["metadata"].get("publisher")!="Asian Business Consortium" or check.get("custom_fields",{}).get("journal:journal",{}).get("issn")!="2413-5224":
                    raise ValueError("draft metadata verification failed")
                url=current.get("links",{}).get("bucket") or obj.get("links",{}).get("bucket")
                if not isinstance(url,str): raise ValueError("missing draft bucket")
                file_result=api(url.rstrip("/")+"/ABCRA-"+str(r["id"])+".pdf",token,"PUT",data,"application/octet-stream")
                if file_result.get("size")!=len(data) or file_result.get("checksum")!="md5:"+hashlib.md5(data).hexdigest(): raise ValueError("upload checksum mismatch")
                current=api("/api/deposit/depositions/"+str(ident),token)
                if current.get("submitted") is not False or current.get("metadata",{}).get("doi")!=doi: raise ValueError("final DOI check failed")
                pub=api("/api/deposit/depositions/"+str(ident)+"/actions/publish",token,"POST")
                # Verify the actual public record and primary DOI, not merely the publish response.
                for i in range(8):
                    try:
                        public=api("/api/records/"+str(ident),token)
                        break
                    except RuntimeError:
                        time.sleep(3)
                else: raise ValueError("public verification unavailable; inspect manually")
                if public.get("pids",{}).get("doi",{}).get("identifier")!=doi or public["pids"]["doi"].get("provider")!="external": raise ValueError("published external DOI verification failed")
                log(r,"published",record_id=ident,url="https://zenodo.org/records/"+str(ident),license_evidence=evidence)
                time.sleep(1)
            except (RuntimeError,ValueError,KeyError,TypeError) as e:
                log(r,"stopped_review_required",record_id=ident,reason=str(e))
                # Never retry a create or publish of uncertain outcome.
                break
    print("SUMMARY",json.dumps(counts),flush=True)
    pathlib.Path("zenodo-batch-report.json").write_text(json.dumps({"counts":counts,"records":results},indent=2,ensure_ascii=False))
    if counts.get("stopped_review_required"): raise SystemExit(1)
if __name__=="__main__":main()
