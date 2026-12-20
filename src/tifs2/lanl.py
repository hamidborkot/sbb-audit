"""LANL user-day contract builder: auth.txt (+ redteam.txt) -> user-day windows.

Streams auth.txt (LANL cyber1, ~68 GiB) in chunks, aggregates per (user, day),
attaches red-team labels from redteam.txt, and writes the same contract CSV format
as the CERT releases (user, y, features...). Resumable via chunking; checkpoints
not needed because chunks stream in time order."""
import numpy as np
import pandas as pd

COLS = ["time", "user", "src_domain", "src_computer", "dst_domain",
        "dst_computer", "auth_type", "logon_type", "activity", "outcome"]


def auth_preflight(auth_path, n_rows=2_000_000):
    df = pd.read_csv(auth_path, nrows=n_rows, header=None, names=COLS)
    return dict(rows_read=len(df), t_min=int(df.time.min()), t_max=int(df.time.max()),
                monotone=bool(df.time.is_monotonic_increasing),
                human_src_share=float((df.src_domain == "DOM1").mean()),
                human_users=int(df.user.nunique()),
                computers=int(df.dst_computer.nunique()))


def build_userday(auth_path, redteam_path, out_csv, day_seconds=86400,
                  burnin_days=0, min_active_days=1, chunk_rows=20_000_000):
    """Per-user-day features from the auth stream; red-team days labeled y=1.

    Features: n_events, n_logon, n_logoff, n_fail, n_success, n_dst, n_src,
    night_share, n_first_dest (first-time destinations for that user).
    """
    auth_path, redteam_path = str(auth_path), str(redteam_path)
    seen_dest = {}                       # user -> set of computers ever seen
    cells = {}                            # (user, day) -> feature list
    for chunk in pd.read_csv(auth_path, header=None, chunksize=chunk_rows, names=COLS):
        day = (chunk.time.to_numpy() // day_seconds).astype(np.int64)
        chunk = chunk.assign(day=day)
        # first-time destinations within this chunk for each user
        pairs = chunk[["user", "day", "dst_computer"]].drop_duplicates()
        novel = []
        for (u, d), sub in pairs.groupby(["user", "day"], sort=False):
            old = seen_dest.setdefault(u, set())
            news = set(sub.dst_computer) - old
            novel.append((u, d, len(news)))
            old.update(sub.dst_computer)
        novel = pd.DataFrame(novel, columns=["user", "day", "n_first_dest"])
        g = chunk.groupby(["user", "day"], sort=False).agg(
            n_events=("time", "size"), n_logon=("activity", lambda a: int((a == "LogOn").sum())),
            n_logoff=("activity", lambda a: int((a == "LogOff").sum())),
            n_fail=("outcome", lambda v: int((v != "Success").sum())),
            n_success=("outcome", lambda v: int((v == "Success").sum())),
            n_dst=("dst_computer", "nunique"), n_src=("src_computer", "nunique"))
        g["night_share"] = chunk.assign(
            night=((chunk.time.to_numpy() % day_seconds) < 6 * 3600)).groupby(
            ["user", "day"], sort=False).night.mean()
        g = g.join(novel.set_index(["user", "day"]))
        for (u, d), row in g.iterrows():
            cells[(u, d)] = [row.n_events, row.n_logon, row.n_logoff, row.n_fail,
                             row.n_success, row.n_dst, row.n_src,
                             row.night_share if not np.isnan(row.night_share) else 0.0,
                             row.n_first_dest if not np.isnan(row.n_first_dest) else 0]
    ud = pd.DataFrame([(u, d, *v) for (u, d), v in cells.items()],
                      columns=["user", "day", "n_events", "n_logon", "n_logoff",
                               "n_fail", "n_success", "n_dst", "n_src",
                               "night_share", "n_first_dest"])
    rt = pd.read_csv(redteam_path, header=None, names=COLS)
    rt_days = set(zip(rt.user, (rt.time // day_seconds).astype(np.int64)))
    ud["y"] = [int((u, d) in rt_days) for u, d in zip(ud.user, ud.day)]
    if burnin_days:
        ud = ud[ud.day > burnin_days]
    if min_active_days > 1:
        act = ud.groupby("user").day.nunique()
        ud = ud[ud.user.isin(act[act >= min_active_days].index)]
    ud = ud.sort_values(["user", "day"]).reset_index(drop=True)
    ud.to_csv(out_csv, index=False)
    return ud


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="Build the LANL user-day window contract "
                    "(auth.txt + redteam.txt -> contract CSV).")
    ap.add_argument("--auth", required=True, help="path to auth.txt (LANL cyber1)")
    ap.add_argument("--redteam", required=True, help="path to redteam.txt")
    ap.add_argument("--out", required=True,
                    help="output CSV, e.g. results/lanl_windows_rawcontract.csv")
    ap.add_argument("--burnin-days", type=int, default=0)
    ap.add_argument("--min-active-days", type=int, default=1)
    a = ap.parse_args()
    print("preflight:", auth_preflight(a.auth), flush=True)
    ud = build_userday(a.auth, a.redteam, a.out, burnin_days=a.burnin_days,
                       min_active_days=a.min_active_days)
    print(f"wrote {a.out}: {len(ud):,} user-days | {int(ud.y.sum())} positive "
          f"days | {ud.user.nunique()} users", flush=True)
