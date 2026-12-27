# ABC Research Alert — digital preservation preparation

Journal: ABC Research Alert (e-ISSN 2413-5224); publisher: Asian Business Consortium.
Website: https://abcresearchalert.com/; source archive 2013–2025.

This directory tracks preservation preparation and the verified Zenodo pilot draft. It does not indicate acceptance by LOCKSS or public publication at Zenodo. The website and DOI registrations are unchanged.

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
- Zenodo: authenticated via a draft-only repository secret; one pilot draft verified; pilot publicly published and remaining article deposits pending.
- The inventory's `not_deposited` value means this workflow has not deposited the record;
  it does not assert that no previously existing external copy exists.

## Pilot workflow (manual, draft only)

1. Sign in to the intended Zenodo account at https://zenodo.org/account/settings/applications/ and create a personal access token with `deposit:write` only. No publishing permission is needed.
2. Save the token as the repository Actions secret `ZENODO_ACCESS_TOKEN` at https://github.com/uprightpub/abcresearchalert/settings/secrets/actions. Never put a token in a commit, issue, chat, or workflow input.
3. In Actions, select **Zenodo preservation pilot**, run from main with `validate` for an offline check, or `create-draft` to create one unpublished draft (article 677 only).
4. Inspect the draft, existing DOI, uploaded PDF, authors, rights and metadata before any manual publication. An existing account draft/public record or API error stops the workflow without automatically creating another deposit. A draft may exist after an interrupted upload: inspect it rather than retrying blindly.

The real pilot PDF and metadata passed offline and live API checks. The first authenticated workflow run succeeded on 2026-12-27. No website content has changed.

## Verified pilot — 2026-12-27

- Article 677: existing Crossref DOI `10.18034/ra.v13i1.677` retained.
- Draft: https://zenodo.org/uploads/25675184 (unpublished; access requires account).
- Successful workflow: https://github.com/uprightpub/abcresearchalert/actions/runs/52052634770
- PDF: 596,886 bytes, checksum verified, 10 pages previewed; CC BY-NC 4.0 confirmed in the source PDF and draft. Original publisher, volume, issue, pages, ISSN and copyright verified in preview.
- Preview displays a separate Zenodo concept DOI that it says may be registered when the first version is published. Do not publish or batch-deposit without resolution of the publisher's DOI preference and rights review. The original DOI has not been changed. The pilot has now been publicly published after explicit approval.

## Published pilot and batch authorization

Article 677 published at https://zenodo.org/records/25675184. Public preview verified the original Crossref DOI, original citation and license; no Zenodo concept DOI is displayed, and new version is disabled. A temporary separately authorized publish token (`ZENODO_PUBLISH_TOKEN`) is used only for ABC Research Alert batch and must be revoked afterwards. The batch validates the source PDF checksum and individual license or supporting PDF license plus journal policy; uncertain records remain for review. It uses each journal-assigned DOI as an external PID and never reserves an alternative DOI. The batch stops on an uncertain create or publish outcome.
