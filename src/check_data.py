"""check_data.py -- pre-flight check: are the window contracts in place and
correct BEFORE you start a multi-hour run?

    python check_data.py

Looks for the contract CSVs exactly where run_experiments.py looks, prints
rows / positives / employees / insiders for each, and compares against the
frozen EXPECT shapes. All green = safe to run the suite.
"""
from pathlib import Path

import pandas as pd

EXPECT = {"r4.2": (66166, 366, 1000),
          "r5.2": (138125, 694, 2000),
          "r6.2": (279248, 25, 4000)}


def find_csv(release: str):
    """Same search order as tifs2.contract.find_contract (subset)."""
    for base in (Path("."), Path("data"), Path("results")):
        if base.name == "results":
            p = base / f"{release}_windows_rawcontract.csv"
            if p.is_file():
                return p
        for pat in (f"{release}/*window*contract*.csv", f"*{release}*window*.csv"):
            hits = sorted(base.glob(pat))
            if hits:
                return hits[-1]
    return None


def main():
    print(f"{'release':<8}{'file':<48}{'rows':>9}{'pos':>7}{'emp':>7}"
          f"{'insiders':>9}  verdict")
    ok_all = True
    for r, (rows, pos, emp) in EXPECT.items():
        p = find_csv(r)
        if p is None:
            print(f"{r:<8}{'-':<48}{rows:>9}{pos:>7}{emp:>7}{'':>9}  "
                  f"MISSING (expected shape {rows}/{pos}/{emp})")
            ok_all = False
            continue
        df = pd.read_csv(p, usecols=lambda c: c.lower() in ("user", "y"))
        n, npos, nemp = len(df), int(df["y"].sum()), df["user"].nunique()
        nins = df.loc[df["y"] == 1, "user"].nunique()
        ok = (n, npos, nemp) == (rows, pos, emp)
        ok_all &= ok
        print(f"{r:<8}{p.name:<48}{n:>9}{npos:>7}{nemp:>7}{nins:>9}  "
              f"{'OK' if ok else f'SHAPE MISMATCH (expected {rows}/{pos}/{emp})'}")
    print("\nALL CONTRACTS OK - safe to run:  python run_experiments.py all"
          if ok_all else
          "\nFIX THE ISSUES ABOVE FIRST (copy/rename the notebook's "
          "official_fed_windows_rawcontract.csv files, see RUN_GUIDE.md).")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
