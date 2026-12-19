# Data

Raw corpora are **not** stored in this repository. Download them from the original sources and respect their licenses.

## Sources

| Corpus | Description | Source |
|---|---|---|
| CERT r4.2, r5.2, r6.2 | Synthetic insider-threat test datasets with scripted insider scenarios and an answer key (CC BY 4.0) | <https://doi.org/10.1184/R1/12841247.v1> |
| LANL | 58 consecutive days of enterprise authentication events with red-team labels | <https://doi.org/10.17021/1179829> |

## Folder convention

```
data/raw/CERT/r4.2/   data/raw/CERT/r5.2/   data/raw/CERT/r6.2/
data/raw/LANL/
data/processed/       window-level feature tables written by the notebook
```

`data/raw/` is git-ignored. Only small processed tables (if any) should be committed.

## Corpora used in the paper

| Corpus | Windows | Positive windows | Employees | Positive employees | pi | q | Label ceiling |
|---|---|---|---|---|---|---|---|
| r4.2 | 66,166 | 366 | 1,000 | 70 | 0.00553 | 0.0466 | 0.50552 |
| r5.2 | 138,125 | 694 | 2,000 | 99 | 0.00502 | 0.0393 | 0.50501 |
| LANL | 221,766 | 155 | 10,385 | 87 | 0.00070 | 0.0099 | 0.50070 |
| r6.2 | 279,248 | 25 | 4,000 | 5 | 0.00009 | 0.0010 | 0.50009 |

`pi` is the share of positive windows, `q` the share of windows owned by insiders, and the label ceiling is `1/2 + pi - pi^2/2`.

## Window construction

* **CERT:** 14-day windows with a 7-day stride, 40 features per window; a window is positive if it overlaps a labeled malicious activity (the answer key).
* **LANL:** user-day windows with 35 features, labeled from the red-team file; 87 of 104 red-team accounts have a usable positive window. These are accounts hit by one red-team campaign, not insiders.

## Notes

* All evaluation is employee-disjoint: members and non-members are disjoint sets of employees.
* r6.2 has five insiders; results on it are descriptive.
