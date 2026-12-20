"""Defense registry: every fitter used in the paper, one name -> one config.

Fitter interface (uniform with the notebook):
    fit_fn(X, y, emp, train_mask, seed) -> model with .decision_function(X)
"""
import numpy as np

from .config import HB_R2
from .gbdt import SBBGBDT


def _hgb(seed=0, l2=0.0, max_leaf_nodes=None, min_samples_leaf=20):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(
        max_iter=HB_R2["rounds"], learning_rate=HB_R2["lr"], max_leaf_nodes=max_leaf_nodes,
        min_samples_leaf=min_samples_leaf, l2_regularization=l2, random_state=seed)


def make_fitter(name: str):
    """Return a fitter for a defense name. Signature: f(X, y, emp, mask, seed) -> model."""
    r2 = dict(rounds=HB_R2["rounds"], lr=HB_R2["lr"], max_leaves=HB_R2["max_leaves"],
              min_leaf=HB_R2["min_leaf"], lam=HB_R2["lam"])

    if name == "hgb_base":
        return lambda X, y, emp, mask, seed: _SkWrap(
            _hgb(seed, l2=0.0, max_leaf_nodes=31, min_samples_leaf=20), X[mask], y[mask])
    if name == "hgb_r2reg":
        return lambda X, y, emp, mask, seed: _SkWrap(
            _hgb(seed, l2=HB_R2["lam"], max_leaf_nodes=HB_R2["max_leaves"],
                 min_samples_leaf=HB_R2["min_leaf"]), X[mask], y[mask])
    if name in ("rf_base", "lr_base", "mlp_base"):
        if name == "rf_base":
            from sklearn.ensemble import RandomForestClassifier
            mk = lambda s: RandomForestClassifier(n_estimators=300, n_jobs=-1,
                                                  random_state=s, min_samples_leaf=5)
        elif name == "lr_base":
            from sklearn.linear_model import LogisticRegression
            mk = lambda s: LogisticRegression(max_iter=2000, C=1.0)
        else:
            from sklearn.neural_network import MLPClassifier
            mk = lambda s: MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=300,
                                         random_state=s)
        return lambda X, y, emp, mask, seed: _SkWrap(mk(seed), X[mask], y[mask])
    if name == "nb_base":
        return lambda X, y, emp, mask, seed: SBBGBDT(
            rounds=r2["rounds"], lr=r2["lr"], max_leaves=r2["max_leaves"],
            min_leaf=r2["min_leaf"], lam=0.0, seed=seed).fit(X, y, emp, mask)
    if name == "nb_r2reg":
        return lambda X, y, emp, mask, seed: SBBGBDT(**r2, seed=seed).fit(X, y, emp, mask)
    if name.startswith("nb_r2reg_cap"):
        capk = float(name.rsplit("cap", 1)[1])
        return lambda X, y, emp, mask, seed: SBBGBDT(**r2, emp_cap=capk,
                                                     seed=seed).fit(X, y, emp, mask)
    if name == "nbc_L4":
        return lambda X, y, emp, mask, seed: SBBGBDT(
            **dict(r2, max_leaves=4), seed=seed).fit(X, y, emp, mask)
    if name == "nbc_M200":
        return lambda X, y, emp, mask, seed: SBBGBDT(
            **dict(r2, min_leaf=200), seed=seed).fit(X, y, emp, mask)
    if name == "nbc_L4_M200":
        return lambda X, y, emp, mask, seed: SBBGBDT(
            **dict(r2, max_leaves=4, min_leaf=200), seed=seed).fit(X, y, emp, mask)
    if name.startswith("sbb_s"):
        s = float(name[5:]) / 100.0
        return lambda X, y, emp, mask, seed: SBBGBDT(
            **dict(r2, max_share=s), seed=seed).fit(X, y, emp, mask)
    if name.startswith("sbb_e"):
        ke = float(name[5:])
        return lambda X, y, emp, mask, seed: SBBGBDT(
            **dict(r2, min_eff=ke), seed=seed).fit(X, y, emp, mask)
    if name == "sbb_bag50":
        return lambda X, y, emp, mask, seed: SBBGBDT(
            **dict(r2, bag_frac=0.5), seed=seed).fit(X, y, emp, mask)
    raise KeyError(f"Unknown defense name: {name}")


class _SkWrap:
    """Adapter: sklearn model trained on masked rows; scores on any X."""

    def __init__(self, model, X_tr, y_tr):
        if hasattr(model, "fit"):
            model.fit(X_tr, y_tr)
        self.m = model

    def decision_function(self, X):
        return self.m.decision_function(X) if hasattr(self.m, "decision_function") \
            else self.m.predict_proba(X)[:, 1]


DEFENSE_FAMILY = {}
for _n in ("hgb_base", "hgb_r2reg", "rf_base", "lr_base", "mlp_base", "nb_base",
           "nb_r2reg", "nb_r2reg_cap1", "nb_r2reg_cap2", "nb_r2reg_cap4",
           "nbc_L4", "nbc_M200", "nbc_L4_M200", "sbb_s50", "sbb_s34", "sbb_s25",
           "sbb_s20", "sbb_e2", "sbb_e3", "sbb_e4", "sbb_e6", "sbb_e8", "sbb_e12",
           "sbb_bag50"):
    DEFENSE_FAMILY[_n] = "sklearn" if _n.startswith(("hgb", "rf_", "lr_", "mlp")) else "numpy"
