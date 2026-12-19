# sbb-audit

Code, data pipeline and results for **employee-level membership-leakage audits of insider-threat detectors** and **share-bounded boosting (SBB)**.

> **Status:** repository skeleton. The notebook, source code, CSV results and figures are added by the authors; see [docs/RESULTS_MAP.md](docs/RESULTS_MAP.md) for where each paper item lives.
> Authors and affiliations are omitted for review.

---

## What this repository supports

Organizations audit detectors trained on employee logs for membership leakage and usually report one **pooled** attack score. Insider threats are rare, so that score is dominated by ordinary employees and can sit at chance while every insider is exposed. This work

1. **bounds** what a pooled audit can reveal when positives are rare (by malicious label and by owning employee),
2. replaces it with an **employee-level audit** (the employee is the unit of membership) with a negative control,
3. shows with a fixed-total **canary** experiment that leakage rises when the same evidence is concentrated in fewer employees,
4. measures the **influence share** of an employee in a tree leaf and turns it into a training rule, **share-bounded boosting (SBB)**, and
5. compares SBB at **matched detection utility** with five other ways of limiting an employee's contribution, with a frozen confirmation block.

### Headline numbers (undefended HGB-base)

| Corpus | Pooled AUC | Insider AUC | Label ceiling |
|---|---|---|---|
| CERT r4.2 | 0.550 | 0.921 | 0.5055 |
| CERT r5.2 | 0.527 | 0.920 | 0.5050 |
| LANL | 0.504 | 0.994 | 0.5007 |
| CERT r6.2 | 0.499 | 1.000 | 0.5001 |

SBB lowers insider AUC below capacity-only limits in every fresh game and below all five control families in every frozen LANL game (attacker with 24 shadow detectors). It does not remove leakage and is not a differential-privacy guarantee.

---

## Repository layout

```
sbb-audit/
+-- README.md
+-- LICENSE
+-- requirements.txt
+-- .gitignore
+-- notebooks/        main analysis notebook (add: main.ipynb)
+-- src/              Python modules used by the notebook
+-- configs/          frozen selection file and run settings
+-- data/
|   +-- raw/          original corpora (not tracked; see docs/DATA.md)
|   +-- processed/    window-level feature tables (optional, small files only)
+-- results/
|   +-- csv/          every CSV behind every table and figure
|   +-- logs/         run logs
+-- figures/          final figures (PDF and PNG)
+-- docs/
    +-- DATA.md           corpora, licenses, window construction
    +-- PROTOCOL.md       audit, metrics, SBB settings, evidence blocks
    +-- REPRODUCE.md      step-by-step reproduction
    +-- RESULTS_MAP.md    paper item -> file map
```

---

## Quick start

```bash
git clone https://github.com/hamidborkot/sbb-audit.git
cd sbb-audit
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

1. Download the corpora and place them as described in [docs/DATA.md](docs/DATA.md).
2. Open `notebooks/main.ipynb` and run all cells **in one kernel, top to bottom**.
3. Compare the CSVs written to `results/csv/` with the files listed in [docs/RESULTS_MAP.md](docs/RESULTS_MAP.md).

Full instructions, including how to verify the frozen selection file, are in [docs/REPRODUCE.md](docs/REPRODUCE.md).

---

## Evidence blocks

Only the frozen block is confirmatory.

| Block | Seeds | Shadow detectors K | Role |
|---|---|---|---|
| Development | 1-8 | 10-12 | exploratory |
| Fresh | 9-13 | 10 | matched-utility comparison |
| Frozen | 14-18 | 24 | confirmatory (rule hashed before running) |
| Post-hoc | 14-18 | 24 | chosen after the frozen results |
| Canary | 3-5 draws | 8 | controlled, pre-registered |

Details: [docs/PROTOCOL.md](docs/PROTOCOL.md).

---

## Data

* **CERT insider-threat test datasets** r4.2, r5.2, r6.2 (synthetic, CC BY 4.0): <https://doi.org/10.1184/R1/12841247.v1>
* **LANL comprehensive multi-source cyber-security events** (authentication and red-team data): <https://doi.org/10.17021/1179829>

Raw data are not redistributed here; follow the original sources and their licenses. See [docs/DATA.md](docs/DATA.md).

---

## Scope and limits

* CERT is synthetic; LANL is one red-team campaign and its positive accounts are not insiders; r6.2 has only five insiders (descriptive).
* SBB is implemented for boosted trees and lowers, but does not eliminate, insider leakage.
* Attackers use likelihood-ratio scores with known labels and up to 24 shadow detectors.

## License

Code: MIT (see [LICENSE](LICENSE)). The datasets keep their original licenses.

## Citation

Anonymous authors, under review. A citation entry will be added after the review process.
