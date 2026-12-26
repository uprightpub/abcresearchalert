# ABC Research Alert: domain cutover checklist

Target: https://abcresearchalert.com/ (apex, with www redirect)
Repository: uprightpub/abcresearchalert, GitHub Actions Pages deployment.
Verified 2026-12-26: all 153 archived article DOI resource URLs from Crossref match the original OJS article URLs. Existing URL paths are preserved. Do not mint replacement DOIs.

## Before changing DNS
- Verify full site audit and retain original OJS/database/files backup.
- Confirm access to authoritative DNS zone. Current NS: ns1.whitednszone.com, ns2.whitednszone.com, ns3.whitednszone.com.
- Existing apex A: 131.153.233.53; www CNAME: apex; mail CNAME: apex; MX priority 0: apex. **Changing apex now would break the existing mail routing.**
- Identify actual mailboxes and mail service with hosting provider. If existing host continues to receive mail, first set mail.abcresearchalert.com A to 131.153.233.53 (instead of CNAME), change MX 0 to mail.abcresearchalert.com, verify delivery and SPF / DKIM / DMARC, and wait for old MX and CNAME TTLs (14400 seconds). Do not assume provider supports this without verification. Keep all other mail/service records.
- Verify the domain in GitHub account Pages settings using generated TXT.
- Configure custom domain in repository Pages settings before switching website DNS, as GitHub recommends. This may redirect the old GitHub preview, so coordinate with the DNS change.

## Website DNS change
Replace only the old apex web A record with four A records:
185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153.
Set www CNAME to uprightpub.github.io. Do not modify nameservers or mail records without a verified plan.
Follow GitHub instructions: https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site

## After DNS and TLS
- Confirm apex and www resolution and HTTPS certificate, enable Enforce HTTPS.
- Verify homepage, 154 canonical article paths, 37 issue paths, 152 PDFs, and legacy galley URLs (which now link to PDF). Check incoming/outgoing email.
- Remove migration preview banner and noindex on canonical pages only. Retain noindex for duplicate alias/galley pages.
- Advertise sitemap.xml in robots.txt; submit the sitemap in Google Search Console after live domain verification. Keep old DOI landing targets.
- Only after a verified backup and live cutover consider retiring OJS. No deletion is authorized by this migration preparation alone.

Known source exceptions: article 630 retracted, no PDF; 663 source has no PDF. Eight legacy editorial portraits unavailable. The archive is open access.
