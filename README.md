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

## Zenodo digital preservation (27 December 2026)

The journal's Zenodo preservation batch [52055858793](https://github.com/uprightpub/abcresearchalert/actions/runs/52055858793) completed successfully. The existing Crossref DOI is retained as the external DOI; no replacement DOI is assigned by this preservation workflow.

| Outcome | Records |
| --- | ---: |
| Newly published and publicly verified in this batch | 117 |
| Previously verified (not republished) | 3 |
| Already published (not duplicated) | 1 |
| Failed | 0 |
| **Total published and verified** | **121** |
| Pending individual license review | 31 |
| Excluded (retracted or missing PDF/DOI) | 2 |
| **Total archive records** | **154** |

The batch verifies the original DOI against the public Zenodo records API and confirms the DOI, publisher, ISSN, PDF filename and CC BY-NC 4.0 license on the unauthenticated public record page before reporting an item as published. Of the 117 newly published records, 41 have individual license metadata evidence and 76 have PDF plus journal policy evidence. The 31 license-review records and two excluded records were not deposited in this batch. Article 630 is retracted and lacks an original DOI/PDF; article 663 lacks a source PDF. The temporary publication token was revoked after completion. No Global LOCKSS inclusion is claimed.

Full machine-readable inventory: [zenodo-inventory.json](tools/preservation/zenodo-inventory.json). [Batch report artifact](https://github.com/uprightpub/abcresearchalert/actions/runs/52055858793/artifacts/17954664964).

### Earlier verified records

| Article ID | Original Crossref DOI | Public Zenodo record |
| --- | --- | --- |
| 677 | 10.18034/ra.v13i1.677 | [25675184](https://zenodo.org/records/25675184) |
| 669 | 10.18034/ra.v12i2.669 | [25675388](https://zenodo.org/records/25675388) |
| 676 | 10.18034/ra.v12i1.676 | [25675637](https://zenodo.org/records/25675637) |
| 673 | 10.18034/ra.v12i1.673 | [25675725](https://zenodo.org/records/25675725) |

### Newly published and verified records (117)

| Article ID | Original Crossref DOI | Public Zenodo record |
| --- | --- | --- |
| 668 | 10.18034/ra.v12i1.668 | [25675745](https://zenodo.org/records/25675745) |
| 667 | 10.18034/ra.v11i3.667 | [25675749](https://zenodo.org/records/25675749) |
| 664 | 10.18034/ra.v11i3.664 | [25675753](https://zenodo.org/records/25675753) |
| 658 | 10.18034/ra.v11i2.658 | [25675759](https://zenodo.org/records/25675759) |
| 657 | 10.18034/ra.v11i2.657 | [25675763](https://zenodo.org/records/25675763) |
| 656 | 10.18034/ra.v11i2.656 | [25675766](https://zenodo.org/records/25675766) |
| 652 | 10.18034/ra.v11i1.652 | [25675771](https://zenodo.org/records/25675771) |
| 647 | 10.18034/ra.v11i1.647 | [25675780](https://zenodo.org/records/25675780) |
| 646 | 10.18034/ra.v11i1.646 | [25675785](https://zenodo.org/records/25675785) |
| 653 | 10.18034/ra.v10i3.653 | [25675787](https://zenodo.org/records/25675787) |
| 644 | 10.18034/ra.v10i3.644 | [25675791](https://zenodo.org/records/25675791) |
| 643 | 10.18034/ra.v10i3.643 | [25675799](https://zenodo.org/records/25675799) |
| 640 | 10.18034/ra.v10i3.640 | [25675802](https://zenodo.org/records/25675802) |
| 639 | 10.18034/ra.v10i3.639 | [25675806](https://zenodo.org/records/25675806) |
| 638 | 10.18034/ra.v10i3.638 | [25675810](https://zenodo.org/records/25675810) |
| 631 | 10.18034/ra.v10i3.631 | [25675816](https://zenodo.org/records/25675816) |
| 629 | 10.18034/ra.v10i3.629 | [25675821](https://zenodo.org/records/25675821) |
| 626 | 10.18034/ra.v10i3.626 | [25675826](https://zenodo.org/records/25675826) |
| 618 | 10.18034/ra.v10i2.618 | [25675831](https://zenodo.org/records/25675831) |
| 613 | 10.18034/ra.v10i2.613 | [25675835](https://zenodo.org/records/25675835) |
| 612 | 10.18034/ra.v10i2.612 | [25675840](https://zenodo.org/records/25675840) |
| 611 | 10.18034/ra.v10i2.611 | [25675844](https://zenodo.org/records/25675844) |
| 610 | 10.18034/ra.v10i2.610 | [25675848](https://zenodo.org/records/25675848) |
| 608 | 10.18034/ra.v10i2.608 | [25675850](https://zenodo.org/records/25675850) |
| 604 | 10.18034/ra.v10i1.604 | [25675853](https://zenodo.org/records/25675853) |
| 600 | 10.18034/ra.v10i1.600 | [25675855](https://zenodo.org/records/25675855) |
| 588 | 10.18034/ra.v10i1.588 | [25675861](https://zenodo.org/records/25675861) |
| 584 | 10.18034/ra.v9i3.584 | [25675865](https://zenodo.org/records/25675865) |
| 581 | 10.18034/ra.v9i3.581 | [25675871](https://zenodo.org/records/25675871) |
| 573 | 10.18034/ra.v9i2.573 | [25675873](https://zenodo.org/records/25675873) |
| 567 | 10.18034/ra.v9i2.567 | [25675875](https://zenodo.org/records/25675875) |
| 563 | 10.18034/ra.v9i2.563 | [25675879](https://zenodo.org/records/25675879) |
| 561 | 10.18034/ra.v9i2.561 | [25675882](https://zenodo.org/records/25675882) |
| 557 | 10.18034/ra.v9i2.557 | [25675888](https://zenodo.org/records/25675888) |
| 544 | 10.18034/ra.v9i2.544 | [25675890](https://zenodo.org/records/25675890) |
| 525 | 10.18034/ra.v9i1.525 | [25675892](https://zenodo.org/records/25675892) |
| 513 | 10.18034/ra.v9i1.513 | [25675899](https://zenodo.org/records/25675899) |
| 504 | 10.18034/ra.v9i1.504 | [25675901](https://zenodo.org/records/25675901) |
| 661 | 10.18034/ra.v8i3.661 | [25675903](https://zenodo.org/records/25675903) |
| 497 | 10.18034/ra.v8i3.497 | [25675907](https://zenodo.org/records/25675907) |
| 496 | 10.18034/ra.v8i3.496 | [25675910](https://zenodo.org/records/25675910) |
| 489 | 10.18034/ra.v8i3.489 | [25675916](https://zenodo.org/records/25675916) |
| 488 | 10.18034/ra.v8i3.488 | [25675925](https://zenodo.org/records/25675925) |
| 485 | 10.18034/ra.v8i3.485 | [25675930](https://zenodo.org/records/25675930) |
| 482 | 10.18034/ra.v8i2.482 | [25675936](https://zenodo.org/records/25675936) |
| 477 | 10.18034/ra.v8i2.477 | [25675940](https://zenodo.org/records/25675940) |
| 469 | 10.18034/ra.v8i2.469 | [25675944](https://zenodo.org/records/25675944) |
| 455 | 10.18034/ra.v8i2.455 | [25675948](https://zenodo.org/records/25675948) |
| 451 | 10.18034/ra.v8i1.451 | [25675955](https://zenodo.org/records/25675955) |
| 449 | 10.18034/ra.v8i1.449 | [25675965](https://zenodo.org/records/25675965) |
| 448 | 10.18034/ra.v8i1.448 | [25675967](https://zenodo.org/records/25675967) |
| 447 | 10.18034/ra.v8i1.447 | [25675974](https://zenodo.org/records/25675974) |
| 660 | 10.18034/ra.v7i3.660 | [25675980](https://zenodo.org/records/25675980) |
| 654 | 10.18034/ra.v7i3.654 | [25675983](https://zenodo.org/records/25675983) |
| 270 | 10.18034/ra.v7i3.270 | [25675989](https://zenodo.org/records/25675989) |
| 269 | 10.18034/ra.v7i3.269 | [25675993](https://zenodo.org/records/25675993) |
| 268 | 10.18034/ra.v7i3.268 | [25675997](https://zenodo.org/records/25675997) |
| 266 | 10.18034/ra.v7i3.266 | [25676003](https://zenodo.org/records/25676003) |
| 265 | 10.18034/ra.v7i3.265 | [25676009](https://zenodo.org/records/25676009) |
| 264 | 10.18034/ra.v7i3.264 | [25676011](https://zenodo.org/records/25676011) |
| 262 | 10.18034/ra.v7i3.262 | [25676013](https://zenodo.org/records/25676013) |
| 261 | 10.18034/ra.v7i2.261 | [25676015](https://zenodo.org/records/25676015) |
| 260 | 10.18034/ra.v7i2.260 | [25676020](https://zenodo.org/records/25676020) |
| 259 | 10.18034/ra.v7i2.259 | [25676024](https://zenodo.org/records/25676024) |
| 258 | 10.18034/ra.v7i1.258 | [25676031](https://zenodo.org/records/25676031) |
| 257 | 10.18034/ra.v7i1.257 | [25676037](https://zenodo.org/records/25676037) |
| 256 | 10.18034/ra.v7i1.256 | [25676040](https://zenodo.org/records/25676040) |
| 255 | 10.18034/ra.v7i1.255 | [25676044](https://zenodo.org/records/25676044) |
| 254 | 10.18034/ra.v7i1.254 | [25676047](https://zenodo.org/records/25676047) |
| 250 | 10.18034/ra.v7i1.250 | [25676051](https://zenodo.org/records/25676051) |
| 249 | 10.18034/ra.v7i1.249 | [25676059](https://zenodo.org/records/25676059) |
| 247 | 10.18034/ra.v7i1.247 | [25676066](https://zenodo.org/records/25676066) |
| 246 | 10.18034/ra.v7i1.246 | [25676073](https://zenodo.org/records/25676073) |
| 237 | 10.18034/ra.v7i1.237 | [25676081](https://zenodo.org/records/25676081) |
| 236 | 10.18034/ra.v7i1.236 | [25676083](https://zenodo.org/records/25676083) |
| 672 | 10.18034/ra.v6i3.672 | [25676087](https://zenodo.org/records/25676087) |
| 662 | 10.18034/ra.v6i3.662 | [25676093](https://zenodo.org/records/25676093) |
| 335 | 10.18034/ra.v6i3.335 | [25676097](https://zenodo.org/records/25676097) |
| 334 | 10.18034/ra.v6i3.334 | [25676099](https://zenodo.org/records/25676099) |
| 333 | 10.18034/ra.v6i3.333 | [25676101](https://zenodo.org/records/25676101) |
| 332 | 10.18034/ra.v6i3.332 | [25676107](https://zenodo.org/records/25676107) |
| 331 | 10.18034/ra.v6i2.331 | [25676110](https://zenodo.org/records/25676110) |
| 330 | 10.18034/ra.v6i2.330 | [25676115](https://zenodo.org/records/25676115) |
| 329 | 10.18034/ra.v6i2.329 | [25676121](https://zenodo.org/records/25676121) |
| 327 | 10.18034/ra.v6i1.327 | [25676125](https://zenodo.org/records/25676125) |
| 326 | 10.18034/ra.v6i1.326 | [25676127](https://zenodo.org/records/25676127) |
| 325 | 10.18034/ra.v6i1.325 | [25676130](https://zenodo.org/records/25676130) |
| 324 | 10.18034/ra.v6i1.324 | [25676132](https://zenodo.org/records/25676132) |
| 323 | 10.18034/ra.v6i1.323 | [25676142](https://zenodo.org/records/25676142) |
| 322 | 10.18034/ra.v6i1.322 | [25676144](https://zenodo.org/records/25676144) |
| 321 | 10.18034/ra.v6i1.321 | [25676150](https://zenodo.org/records/25676150) |
| 320 | 10.18034/ra.v6i1.320 | [25676156](https://zenodo.org/records/25676156) |
| 319 | 10.18034/ra.v6i1.319 | [25676160](https://zenodo.org/records/25676160) |
| 318 | 10.18034/ra.v6i1.318 | [25676162](https://zenodo.org/records/25676162) |
| 659 | 10.18034/ra.v5i3.659 | [25676166](https://zenodo.org/records/25676166) |
| 655 | 10.18034/ra.v5i3.655 | [25676170](https://zenodo.org/records/25676170) |
| 650 | 10.18034/ra.v5i3.650 | [25676176](https://zenodo.org/records/25676176) |
| 590 | 10.18034/ra.v5i3.590 | [25676179](https://zenodo.org/records/25676179) |
| 317 | 10.18034/ra.v5i3.317 | [25676185](https://zenodo.org/records/25676185) |
| 316 | 10.18034/ra.v5i3.316 | [25676192](https://zenodo.org/records/25676192) |
| 315 | 10.18034/ra.v5i3.315 | [25676198](https://zenodo.org/records/25676198) |
| 314 | 10.18034/ra.v5i2.314 | [25676202](https://zenodo.org/records/25676202) |
| 313 | 10.18034/ra.v5i2.313 | [25676204](https://zenodo.org/records/25676204) |
| 312 | 10.18034/ra.v5i2.312 | [25676209](https://zenodo.org/records/25676209) |
| 309 | 10.18034/ra.v5i1.309 | [25676214](https://zenodo.org/records/25676214) |
| 651 | 10.18034/ra.v4i3.651 | [25676219](https://zenodo.org/records/25676219) |
| 307 | 10.18034/ra.v4i3.307 | [25676221](https://zenodo.org/records/25676221) |
| 306 | 10.18034/ra.v4i3.306 | [25676231](https://zenodo.org/records/25676231) |
| 281 | 10.18034/ra.v1i3.281 | [25676234](https://zenodo.org/records/25676234) |
| 280 | 10.18034/ra.v1i3.280 | [25676238](https://zenodo.org/records/25676238) |
| 279 | 10.18034/ra.v1i3.279 | [25676243](https://zenodo.org/records/25676243) |
| 278 | 10.18034/ra.v1i2.278 | [25676249](https://zenodo.org/records/25676249) |
| 277 | 10.18034/ra.v1i2.277 | [25676253](https://zenodo.org/records/25676253) |
| 276 | 10.18034/ra.v1i2.276 | [25676256](https://zenodo.org/records/25676256) |
| 245 | 10.18034/ra.v1i1.245 | [25676260](https://zenodo.org/records/25676260) |
| 244 | 10.18034/ra.v1i1.244 | [25676265](https://zenodo.org/records/25676265) |
| 243 | 10.18034/ra.v1i1.243 | [25676271](https://zenodo.org/records/25676271) |
