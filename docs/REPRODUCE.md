# Reproducing the results

## 1. Environment

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

The notebook was last run on a Python 3 kernel (see the notebook metadata). Package versions are not pinned; if a result differs, record the versions with `pip freeze > results/logs/pip_freeze.txt`.

## 2. Data

Follow [DATA.md](DATA.md) and place the corpora under `data/raw/`.

## 3. Run

Open `notebooks/main.ipynb` and run every cell **in the same kernel, from top to bottom**. Later cells reuse objects created by earlier ones.

## 4. Verify the frozen selection file

The confirmatory block depends on a selection file fixed before the frozen games ran.

```bash
sha256sum configs/CONFIRM_FROZEN.json   # expected prefix: c652915b
```

Do not edit the file; its bytes must match the file used for the frozen games.

## 5. Check outputs

Compare the CSVs in `results/csv/` with [RESULTS_MAP.md](RESULTS_MAP.md). Tables and figures read their numbers from these CSVs.

## 6. Randomness

Every game is determined by its seed (see [PROTOCOL.md](PROTOCOL.md)). Re-running a seed with the same data and package versions should reproduce its row.
