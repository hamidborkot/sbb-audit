# Data sources (not redistributed)

The raw corpora are public but large; download them once and keep them outside
the repository.

| Corpus | File(s) | Size | Source |
|---|---|---|---|
| LANL authentication | `auth.txt` | ~68 GiB uncompressed | https://csr.lanl.gov/data/cyber1/ (download `auth.txt.gz`; unzip) |
| LANL red-team labels | `redteam.txt.gz` | small | https://csr.lanl.gov/data/cyber1/ |
| CERT r4.2 | `logon.csv`, `device.csv`, `psych.csv`, `LDAP/`, `redteam.csv` | ~1.5 GB | https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841747 |
| CERT r5.2 / r6.2 | same layout as r4.2 | ~1.5 GB each | same Kilthub page (r5.2, r6.2 versions) |

Contract construction (window table per release) is done by the notebook
(`the final.ipynb`, STAGE 0 / STAGE L1 cells) or by `src/run_experiments.py`.
Expected contract shapes used as sanity checks:

| release | rows | positives | employees | insiders | features |
|---|---|---|---|---|---|
| r4.2 | 66,166 | 366 | 1,000 | 70 | 40 |
| r5.2 | 138,125 | 694 | 2,000 | 99 | 40 |
| r6.2 | 279,248 | 25 | 4,000 | 5 | 40 |
| lanl (user-day) | built from `auth.txt` | red-team days | ~11,000 users | 87 insiders | user-day features |

Nothing in `results/` contains raw log data; the CSVs are aggregates and
audit-game summaries only.
