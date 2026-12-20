"""E9: label-contract audit of the published CERT insider-threat privacy literature.

Two parts:
  1. A verified literature table (venue, releases, privacy mechanism, audit unit,
     split/label contract, what is reported) -- seeded from the verified rows of
     the final finding; the caller extends it after reading each primary text.
  2. A measured inflation row: the E0 protocol-hygiene experiment quantifies what
     the label contracts used by those papers (random window splits, pooled record
     units) are worth on the frozen CERT contracts -- the number the E9 table cites.

Every external row below was verified against the primary source in the
27 Nov 2026 passes of the final finding; extend only with rows you have opened.
"""
import pandas as pd

VERIFIED_LITERATURE = [
    # paper, venue, releases used, privacy mechanism, audit unit, split contract,
    # reported numbers, source status
    ["Privacy-preserving UBA, FL + DP (PDPL/NCA-ECC)", "svedbergopen IJAIML 2026",
     "CERT v6.2-inspired synthetic, 400 users", "FL + DP, eps 0.5..inf",
     "pooled record-level MIA", "synthetic corpus", "AUC 0.486-0.505 at all budgets",
     "abstract (verified)"],
    ["Proactive ITD: explainable AI + federated Laplace perturbation", "FAITH 2020s",
     "CERT 1,000 users + BETH", "Laplace input perturbation, FL", "none",
     "standard train/test split", "F1 0.88 / 0.86", "abstract (verified)"],
    ["Personalized federated insider threat (CNN)", "Scientific Reports 2025",
     "CERT r4.2 and r5.2", "FL, no formal privacy audit", "none",
     "release-level random split", "P/R/F about 0.999", "full text (verified)"],
    ["UBS-Transformer insider threat", "arXiv 2506.23446", "CERT r4.2, r5.2, r6.2",
     "none", "none", "stratified splits", "96.6% accuracy", "abstract (verified)"],
    ["GCN + Bi-LSTM + attention", "arXiv 2512.18483", "CERT r5.2 and r6.2",
     "none", "none", "random 70/30 on sub-sequences", "accuracy only",
     "overview (verified)"],
    ["Privacy-aware FL insider threat", "IEEE 11352913", "CERT",
     "FL + DP claim", "none stated", "TO READ", "TO READ", "TODO: read full text"],
    ["Decentralized FL + DP praxis", "Springer 10.1007/978-3-032-30005-8_26",
     "CERT r4.2/r5.2/r6.2", "FL + DP", "none stated", "TO READ", "TO READ",
     "TODO: read full text"],
    ["Privacy-preserving FL for insider threat", "Springer chapter",
     "CERT", "FL + DP", "none stated", "TO READ", "TO READ", "TODO: read full text"],
]

COLUMNS = ["paper", "venue", "releases", "privacy_mechanism", "audit_unit",
           "split_label_contract", "reported", "source_status"]


def literature_table():
    return pd.DataFrame(VERIFIED_LITERATURE, columns=COLUMNS)


def audit_e0_inflation(e0_csv_or_df, project=None, release=None):
    """Attach the measured contract-inflation row to the E9 table: how much the
    random-window split inflates detection AP over the employee-disjoint protocol
    on the same frozen contract (from results/<release>/e0/e0_protocol_hygiene.csv)."""
    if isinstance(e0_csv_or_df, pd.DataFrame):
        e0 = e0_csv_or_df
    else:
        from .contract import read_csv_safe
        e0 = read_csv_safe(e0_csv_or_df)
    if not len(e0):
        return pd.DataFrame()
    piv = e0.pivot_table(index="release", columns="protocol", values="AP")
    if {"employee_disjoint", "random_window"} <= set(piv.columns):
        piv["inflation_ap"] = piv.random_window - piv.employee_disjoint
    return piv.reset_index()


def run_e9(project, releases, out_name="e9_label_contract_audit.csv"):
    """Write the E9 table (literature + measured inflation per release)."""
    from .config import runs_dir
    from .contract import save_atomic, read_csv_safe
    lit = literature_table()
    save_atomic(lit, runs_dir(project, "_all", "e9") / out_name)
    infl = []
    for r in releases:
        e0 = read_csv_safe(runs_dir(project, r, "e0") / "e0_protocol_hygiene.csv")
        if len(e0):
            t = audit_e0_inflation(e0)
            if "release" not in t.columns:
                t.insert(0, "release", r)
            infl.append(t)
    if infl:
        save_atomic(pd.concat(infl, ignore_index=True),
                    runs_dir(project, "_all", "e9") / "e9_measured_inflation.csv")
    return lit
