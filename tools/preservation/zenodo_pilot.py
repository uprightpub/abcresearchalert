#!/usr/bin/env python3
"""Create ONE private Zenodo draft for the verified pilot article. Never publish."""
import argparse
import datetime
import hashlib
import html
import json
import os
import pathlib
import re
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://zenodo.org"
ROOT = pathlib.Path(__file__).resolve().parents[2]
PILOT = "677"
DOI = "10.18034/ra.v13i1.677"
LICENSE_URL = "https://creativecommons.org/licenses/by-nc/4.0/"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def api(path, token, method="GET", payload=None, content_type=None):
    url = BASE + path if path.startswith("/") else path
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.netloc != "zenodo.org" or not parts.path.startswith("/api/"):
        raise RuntimeError("Refusing unexpected API destination.")
    headers = {"Authorization": "Bearer " + token,
               "User-Agent": "ABCResearchAlert-Preservation/1.0 (+https://abcresearchalert.com/)",
               "Accept": "application/json"}
    if payload is not None:
        headers["Content-Type"] = content_type or "application/json"
        if content_type is None:
            payload = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        raise RuntimeError("Zenodo API returned HTTP " + str(err.code) + "; check the account or API settings. No automatic retry.") from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Zenodo API connection failed. Inspect account drafts before retrying.") from None

def prepare(root=ROOT):
    site = root / "site"
    raw = json.loads((site / "data/articles.json").read_text(encoding="utf-8"))
    records = raw if isinstance(raw, list) else raw["articles"]
    matches = [r for r in records if str(r["id"]) == PILOT]
    if len(matches) != 1:
        raise ValueError("Pilot record missing or ambiguous.")
    r = matches[0]
    if (r.get("doi") != DOI or r.get("retracted") or
        LICENSE_URL not in r.get("license_urls", []) or
        "Creative Commons Attribution-NonCommercial 4.0" not in r.get("license", "") or
        len(r.get("pdfs", [])) != 1 or r.get("authors") != ["Md. Shahinoor Rahman"]):
        raise ValueError("Pilot metadata or individual licensing changed; manual review required.")
    pdf = r["pdfs"][0]
    path = (site / pdf["path"]).resolve()
    if not path.is_relative_to(site.resolve()):
        raise ValueError("Invalid PDF path.")
    data = path.read_bytes()
    if not data.startswith(b"%PDF-") or len(data) != pdf["size"] or hashlib.sha256(data).hexdigest() != pdf["sha256"]:
        raise ValueError("Source PDF failed integrity checks.")
    date = datetime.date.fromisoformat(r["date"].replace("/", "-")).isoformat()
    description = "<p>" + html.escape(r["abstract"]) + "</p><p>Original publication: " + html.escape(r["citation"]) + "</p>"
    meta = {"title": r["title"], "upload_type": "publication", "publication_type": "article",
            "publication_date": date, "creators": [{"name": "Rahman, Md. Shahinoor",
            "affiliation": r["affiliations"][0]}], "description": description,
            "access_right": "open", "license": "cc-by-nc-4.0", "doi": DOI,
            "journal_title": "ABC Research Alert", "journal_volume": str(r["volume"]),
            "journal_issue": str(r["issue"]), "journal_pages": r["firstpage"] + "-" + r["lastpage"],
            "keywords": r["keywords"]}
    return meta, data

def duplicates(meta, token):
    # Search published records for the original DOI, plus scan all owned drafts and records.
    # If API access/search is unavailable, fail closed before creating anything.
    query = urllib.parse.urlencode({"q": 'doi:"' + DOI + '"', "size": 100})
    found = api("/api/records?" + query, token)
    if not isinstance(found, dict) or not isinstance(found.get("hits", {}).get("hits"), list):
        raise ValueError("Unexpected public search response.")
    if found["hits"]["hits"]:
        raise ValueError("Possible existing public record. Review Zenodo before depositing.")
    expected_title = " ".join(meta["title"].casefold().split())
    for page in range(1, 101):
        query = urllib.parse.urlencode({"page": page, "size": 100})
        existing = api("/api/deposit/depositions?" + query, token)
        if not isinstance(existing, list):
            raise ValueError("Unexpected account deposit list response.")
        for item in existing:
            m = item.get("metadata", {})
            title = " ".join(str(m.get("title", "")).casefold().split())
            if str(m.get("doi", item.get("doi", ""))).casefold() == DOI or title == expected_title:
                raise ValueError("Possible existing account deposit (ID " + str(item.get("id", "")) + "). Review; no duplicate created.")
        if len(existing) < 100:
            return
    raise ValueError("Account deposit scan did not finish; no draft created.")

def draft(meta, data, token):
    duplicates(meta, token)
    created = api("/api/deposit/depositions", token, "POST", {"metadata": meta})
    ident = created.get("id")
    if not isinstance(ident, int):
        raise ValueError("Unexpected draft response. Inspect Zenodo account before retrying.")
    print("Created unpublished draft ID:", ident, flush=True)
    # Validate external DOI persisted BEFORE upload. Never reserve or publish a DOI.
    current = api("/api/deposit/depositions/" + str(ident), token)
    if current.get("submitted") is not False or current.get("metadata", {}).get("doi") != DOI:
        raise ValueError("Draft did not retain external DOI or is not unpublished; inspect manually.")
    bucket = current.get("links", {}).get("bucket") or created.get("links", {}).get("bucket")
    if not isinstance(bucket, str):
        raise ValueError("Draft bucket missing; inspect manually.")
    name = "ABCRA-677.pdf"
    result = api(bucket.rstrip("/") + "/" + name, token, "PUT", data, "application/octet-stream")
    expected_md5 = "md5:" + hashlib.md5(data).hexdigest()
    if result.get("checksum") != expected_md5 or result.get("size") != len(data):
        raise ValueError("Uploaded file integrity check failed. Review draft before publish.")
    current = api("/api/deposit/depositions/" + str(ident), token)
    if current.get("submitted") is not False or current.get("metadata", {}).get("doi") != DOI:
        raise ValueError("Final draft DOI or submission status was not verified.")
    print("Unpublished draft and uploaded PDF verified; original DOI:", DOI)
    print("Review the draft on https://zenodo.org/uploads/" + str(ident))
    print("No publish operation was performed.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft", action="store_true", help="Explicitly create one private draft; never publish")
    args = parser.parse_args()
    meta, data = prepare()
    print("Pilot validated:", meta["doi"], "| PDF bytes:", len(data), "| license:", meta["license"])
    if not args.draft:
        print("Dry run complete. No API calls or uploads.")
        return
    token = os.environ.get("ZENODO_ACCESS_TOKEN", "").strip()
    if not token:
        raise ValueError("ZENODO_ACCESS_TOKEN secret is missing.")
    draft(meta, data, token)

if __name__ == "__main__":
    main()
