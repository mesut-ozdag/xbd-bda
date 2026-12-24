# xbd-bda

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25609634.svg)](https://doi.org/10.5281/zenodo.25609634)

Search records, screening decisions, protocol codes and scripts for the review

> *Building damage assessment with the xBD/xView2 dataset: a review with bidirectional snowballing and an audit of evaluation protocols*

Mesut Özdağ · Karabük University · [ORCID](https://orcid.org/0009-0004-0726-3505) · [Repository](https://github.com/mesut-ozdag/xbd-bda)

The 24 December 2026 snapshot contains 967 screening records, 324 included studies and 166 included full-text protocol assessments. The author verified the screening decisions and protocol codes. See [the protocol](docs/protocol.md) for the distinction between screening, full-text assessment and topic labels.

## Citation

If you use this replication package, please cite:

Özdağ, M. (2026). *xbd-bda: search records, protocol codes and scripts for a review of the xBD/xView2 literature* (Version v1.0.1) [Computer software]. Zenodo. [https://doi.org/10.5281/zenodo.25609635](https://doi.org/10.5281/zenodo.25609635)

## Contents

| Path | Content |
|---|---|
| `data/processed/screening_decisions.csv` | Every record that names or cites xBD, with decision and reason |
| `data/processed/included_studies.csv` | Included studies with method and theme labels |
| `data/processed/snowball_log.csv` | Counts for each snowballing round |
| `config/audit_codes.csv` | Evaluation-protocol codes from full texts |
| `config/generalisation_pairs.csv`, `config/reported_scores.csv` | Scores quoted from the sources, with table or section |
| `data/raw/official_split.csv` | Tile names of the official xBD subsets |
| `outputs/tables`, `outputs/figures`, `outputs/numbers.json` | Results used in the paper |
| `docs/` | Search strings and protocol |
| `scripts/` | Pipeline, in run order |

## Running

```bash
pip install -r requirements.txt
```

To reproduce the spatial analysis, supply your own copy of `xview_geotransforms.json`:

```bash
python scripts/08_dataset_geometry.py
```

The full pipeline, including the figure generator in step 09, also needs your own database exports (see `data/raw/README.md`). Run it in this order: `01_import_exports`, `02_search_open`, `02b_search_ieee_acm`, `03_merge_dedupe`, `04_snowball`, `05_fulltext` (`queue`, then `html-old`, `html-new`, `arxiv`, `other`), `06_audit`, `07_code_corpus`, `08_dataset_geometry`, `09_analysis`. Open sources change over time, so a new search may return different counts. The codes are keyed to record identifiers in this snapshot. Check identity by DOI or title before reusing codes with a fresh search. Do not apply old numeric identifiers to a new corpus without reconciling them.

## Not included

Scopus and Web of Science exports, full texts and xBD imagery are not redistributed. xBD is available from <https://xview2.org> under its own terms.

## Licence

Code: MIT (`LICENSE`). Tables, codes and figures made for this review: CC BY 4.0. Bibliographic metadata belong to their sources.
