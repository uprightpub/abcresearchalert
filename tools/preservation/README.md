# ABC Research Alert — digital preservation preparation

Journal: ABC Research Alert (e-ISSN 2413-5224); publisher: Asian Business Consortium.
Website: https://abcresearchalert.com/; source archive 2013–2025.

This directory is an internal preparation inventory only. It does not indicate acceptance
by LOCKSS or any deposit/publication at Zenodo. The website and DOI registrations are unchanged.

## Global LOCKSS Network

Publisher enquiry: lockss-publishers@lockss.org.
Ask the network to assess the journal for inclusion, eligibility for open-access
coverage, crawl permissions and any technical requirements for the migrated GitHub Pages site.
Confirm the canonical website and HTTPS before authorizing harvesting.
No LOCKSS permission statement or inclusion claim has been added to the public site.

## Zenodo

The inventory is a snapshot of site/data/articles.json. It lists 154 article records:
45 with individual CC BY-NC 4.0 licensing evidence and complete DOI/PDF,
107 with complete DOI/PDF and journal-wide licensing text
requiring rights review before external deposit, and 2 excluded.
Verify the source PDF and its SHA-256, publication date, original authors, title,
journal/volume/issue, and license before each deposit. Use the original Crossref DOI
as the existing external DOI and retain the journal landing page; never mint replacement DOIs.
Search Zenodo for the existing DOI, including account drafts, before deposit to prevent duplicates.
Create and review one draft first; no bulk publication or automatic deposit is enabled.
Confirm the publisher account, rights, and successful pilot before public deposit.
No credentials are stored in this repository.

## Status

- LOCKSS: enquiry pending; no acceptance confirmed.
- Zenodo: inventory ready; account authentication and pilot draft pending.
- The inventory's `not_deposited` value means this workflow has not deposited the record;
  it does not assert that no previously existing external copy exists.

## Pilot workflow (manual, draft only)

1. Sign in to the intended Zenodo account at https://zenodo.org/account/settings/applications/ and create a personal access token with `deposit:write` only. No publishing permission is needed.
2. Save the token as the repository Actions secret `ZENODO_ACCESS_TOKEN` at https://github.com/uprightpub/abcresearchalert/settings/secrets/actions. Never put a token in a commit, issue, chat, or workflow input.
3. In Actions, select **Zenodo preservation pilot**, run from main with `validate` for an offline check, or `create-draft` to create one unpublished draft (article 677 only).
4. Inspect the draft, existing DOI, uploaded PDF, authors, rights and metadata before any manual publication. An existing account draft/public record or API error stops the workflow without automatically creating another deposit. A draft may exist after an interrupted upload: inspect it rather than retrying blindly.

The real pilot PDF and metadata passed local offline integrity checks. The network path has not been exercised with a real token. No Zenodo deposit or publication has been performed by this setup. No website content has changed.
