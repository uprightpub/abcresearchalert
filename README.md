# ABC Research Alert

Open access scholarly archive and website for ABC Research Alert (e-ISSN 2413-5224), patronized by Asian Business Consortium.

**Preview:** https://uprightpub.github.io/abcresearchalert/

## Migration inventory (2013–2025)

- 37 issues, 154 article landing pages, 37 issue covers.
- 152 source PDF files (152,610,133 bytes); SHA-256 checksums recorded in `site/data/articles.json`.
- 153 article DOIs; the source retract notice for article 630 has no DOI or PDF. Article 663 has no public PDF galley on the original OJS and is retained as metadata only until the publisher supplies/authorizes the correct document.
- All obtainable PDFs are freely accessible. Copyright and license statements are retained from the original article pages. No login, paywall, or payment for reading.

Details: [`site/data/migration-report.json`](site/data/migration-report.json), [`site/data/issues.json`](site/data/issues.json), [`site/data/articles.json`](site/data/articles.json).

## Website and deployment

The generated static website is in `site/`. GitHub Pages uses an Actions deployment. The initial OJS import tool is `tools/migrate.py`. The import workflow fetches the public source, verifies counts and available PDF downloads, commits the generated archive, and publishes it. Do not rerun this source-import workflow after the original OJS domain has been switched away from OJS; use a deployment-only workflow and maintain the saved static data instead.

The preview has a noindex directive and canonical URLs on the existing journal domain to avoid competing with the active OJS site. Before production cutover, review publisher policies, outstanding PDF, Portico/OAI-PMH arrangements, original URLs and domain settings; remove preview-only directives, generate XML sitemap/robots, configure custom domain/HTTPS, and test DOI and PDF resolution. The original OJS remains unchanged until the publisher authorizes cutover.
