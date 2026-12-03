# Systematic review: deep learning for seismic fault interpretation and quantum–classical imaging models (2023–2026)

Data, decisions and scripts for the systematic review by M. K. Atwa, S. S. Azab and H. A. Hafny
(Faculty of Graduate Studies for Statistical Research, Cairo University). Reported following PRISMA 2020.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24769424.svg)](https://doi.org/10.5281/zenodo.24769424)

## Contents
| Folder | What is in it |
|---|---|
| `protocol/` | Review protocol with all dated amendments (1–8), search strings, search log, PRISMA counts |
| `screening/` | Every record with its title/abstract decision and reason (`TA_Screening.csv`), deduplication, full-text decisions (`FT_Screening_A/B.csv`), retrieval log, re-check of mapped records |
| `screening/reviewer2/` | Second-reviewer screening: round 1 (calibration) and round 2 decisions of both reviewers, agreement results, resolved disagreements |
| `extraction/` | Data extraction and appraisal of all included studies (`Extraction_A.xlsx`, `Extraction_B.xlsx`, with the supporting sentence for each coded value) and the abstract-level mapping of strand B medical records |
| `extraction/reviewer2/` | Blind second-reviewer extraction, Reviewer 1 first-pass coding, agreement (Cohen's kappa), resolved disagreements, verification of the re-check |
| `scripts/` | Python scripts used in every step (search, deduplication, screening, retrieval, extraction, appraisal, re-checks, figures) |
| `supplementary/` | Supplementary Tables S1 (included studies), S2 (mapped records), S3 (full-text exclusions) |

## Record identifiers
Every record has an identifier `R####` assigned after deduplication; it is used in all files and in the manuscript.

## Not included
Full texts and abstracts are not redistributed (copyright and database licence terms); records can be found by DOI or arXiv identifier. Raw Scopus exports are not shared for the same reason; the search strings and counts allow the search to be repeated.

## Licence
Data and documents: CC BY 4.0. Code: MIT. See `LICENSE`.

## Citation
Please cite the article (details to be added) and this archive: doi:10.5281/zenodo.24769424
