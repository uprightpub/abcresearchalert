# ABC Research Alert — digital preservation

Journal: ABC Research Alert (e-ISSN 2413-5224); publisher: Asian Business Consortium.
Website: https://abcresearchalert.com/; source archive 2013–2025.

## Global LOCKSS Network

Publisher enquiry: lockss-publishers@lockss.org. Enquiry pending; no acceptance confirmed. Ask the network to assess eligibility, open-access coverage, crawl permissions and technical requirements. Do not claim inclusion before confirmation.

## Zenodo status — 2026-12-27

Two public records verified with the original Crossref DOI and original journal metadata:

| Article | Original Crossref DOI | Public preservation copy |
|---|---|---|
| 677 | 10.18034/ra.v13i1.677 | https://zenodo.org/records/25675184 |
| 669 | 10.18034/ra.v12i2.669 | https://zenodo.org/records/25675388 |

Both public pages display the original DOI, publisher, journal and ISSN, and the PDF. No separate Concept DOI is displayed. Original Crossref DOI registrations and website unchanged.

Inventory: 154 source records; 2 published and verified; 119 passed the current audit and await publication; 31 require individual licensing evidence; 2 excluded due to missing DOI/PDF or retraction. The inventory does not assert that no unrelated external copies exist.

## Workflows

The pilot workflow is manual and uses the existing draft-only repository secret ZENODO_ACCESS_TOKEN. The batch script checks source PDF SHA-256, licenses, authors, dates, existing account and public records, original DOI, and file upload checksum. It stops on uncertainty and does not create a substitute DOI. The initial batch intentionally stopped because the API did not expose the expected external DOI provider. The diagnostic verified exact DOI values but did not expose the expected RDM publisher, ISSN or PID metadata. Article 669 was completed through the verified Zenodo interface after a successful checksum-verified upload. Do not run automatic publication until metadata verification is resolved. The temporary Zenodo publishing token was revoked; the GitHub secret entry remained visible after deletion attempts, but the credential is invalid. The separate draft-only token was retained. No credential values are stored in the repository.

- Pilot workflow: https://github.com/uprightpub/abcresearchalert/actions/runs/52052634770
- Batch test: https://github.com/uprightpub/abcresearchalert/actions/runs/52053878667
- Diagnostic: https://github.com/uprightpub/abcresearchalert/actions/runs/52054314299
- Article 669 upload: https://github.com/uprightpub/abcresearchalert/actions/runs/52054493983

Future work: resolve the API metadata discrepancy, verify rights for legacy articles, prevent duplicates, and obtain separate limited authorization for publishing. Never discard an uncertain draft or repeat a publication blindly.

## Follow-up — 2026-12-27

The explicit RDM metadata mapping was tested on article 676 and confirmed in Zenodo's interface. The automated one-record test for article 673 passed API and public HTML verification. Both retain their original Crossref DOI.

- Article 676: https://zenodo.org/records/25675637 (10.18034/ra.v12i1.676)
- Article 673: https://zenodo.org/records/25675725 (10.18034/ra.v12i1.673)
- Corrected test: https://github.com/uprightpub/abcresearchalert/actions/runs/52055614427
- Remaining eligible batch (117): https://github.com/uprightpub/abcresearchalert/actions/runs/52055858793. Dispatched, not yet marked published. The workflow uses a user-authorized temporary token, which must be revoked when terminal. 31 records require license review; 2 excluded. Check actual report before claiming preservation or revocation.
