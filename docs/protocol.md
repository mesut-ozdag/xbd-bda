# Review protocol

**Priority when a work appears in several sources:** Scopus, Web of Science, IEEE Xplore, ACM, OpenAlex, arXiv.

**Included:** studies that use xBD images or labels to train, test or analyse a method.

**Exclusion codes** (`data/processed/screening_decisions.csv`)

| Code | Meaning |
|---|---|
| E1 | "xBD" means something else |
| E2 | Review or other secondary study |
| E3 | The xBD source papers |
| E4 | Data, software, slides |
| E5 | Thesis |
| E6 | Duplicate or earlier version of another record |
| E7 | xBD cited or named but not used |
| E8 | Retracted |

`not assessed`: the record cites xBD, does not name it in title, abstract or keywords, and no open full text was found.

**Protocol codes** (`config/audit_codes.csv`, 1 = yes, 0 = no)

| Column | Meaning |
|---|---|
| `split` | `official` (test or holdout set), `random` (random tile split), `event` (event held out), `other` (xBD in another role), `nr` (not reported) |
| `event_holdout` | At least one whole disaster event kept out of training |
| `external_test` | Tested on damage imagery from outside xBD |
| `repeats` | Several seeds or runs, cross-validation, or intervals |
| `calibration` | Calibration of predicted probabilities measured |
| `uncertainty` | Predictive uncertainty quantified |
| `code` | Link to the authors' own code or data |
| `leakage_ack` | Discusses or guards against dependence between training and test imagery |

The sole author screened the records and verified the final eligibility decisions and protocol codes. Pattern matching located candidate passages and generated non-exclusive method and theme labels. No second reviewer independently coded the corpus.

The xBD split category and the broader event-holdout flag answer different questions. For S0468, xBD served a supplementary role and an event was withheld for evaluation. This explains the 24 event-split studies in Figure 6(a) and the 25 event-holdout flags in Table 5 and Figure 6(b).

The analysis counts a gap of 25 m or less as adjacency. The area labelled 'unique_km2' is calculated separately for each event. Its sum retains overlap between different events.
