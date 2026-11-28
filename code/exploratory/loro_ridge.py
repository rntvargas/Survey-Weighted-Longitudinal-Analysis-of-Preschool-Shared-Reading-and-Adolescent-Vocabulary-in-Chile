"""Leave-one-region-out (LORO) ridge validation for the exploratory cohort (n = 6,688).

Run from the repository root after rebuilding data/cohorte_2012_2024.csv
(child-level file, not redistributed; see data/README.md).

Outputs
  results/loro_summary.csv      pooled MAE, RMSE, R2 and macro-RMSE with 95% region-bootstrap CIs (paper Table 4)
  results/loro_gains.csv        paired RMSE gains between models with 95% region-bootstrap CIs
  results/loro_by_region.csv    RMSE by held-out region (paper Fig. 4)

Notes
  * Each region is held out once; imputation, scaling and the ridge penalty are fitted on the
    14 training regions only (penalty by efficient leave-one-out CV inside RidgeCV).
  * The bootstrap resamples the 15 regions with replacement and re-evaluates the fixed
    out-of-region predictions; it does not refit models, so it reflects evaluation variability only.
"""
import os
import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

SEED = 42
B = 2000
c = pd.read_csv("data/cohorte_2012_2024.csv")
basic = ["edad_2012_meses", "tvip_2012", "sexo_2012"]
full = basic + ["educ_madre_codigo_2012", "integrantes_hogar_2012", "madre_conviviente_registrada",
                "hm2_1", "hm2_2", "hm2_4", "hm2_5", "hm2_10", "hm2_11", "hm2_15"]


def fit_predict(tr, te, cols):
    m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                      RidgeCV(alphas=np.logspace(-2, 3, 30)))
    m.fit(tr[cols], tr.tvip_2024)
    return m.predict(te[cols])


P = {k: np.zeros(len(c)) for k in ["mean", "basic", "full"]}
for r in sorted(c.region_2012.unique()):
    te = (c.region_2012 == r).values
    tr, tt = c[~te], c[te]
    P["mean"][te] = tr.tvip_2024.mean()
    P["basic"][te] = fit_predict(tr, tt, basic)
    P["full"][te] = fit_predict(tr, tt, full)

y = c.tvip_2024.values
reg = c.region_2012.values
regs = np.unique(reg)
idx = {r: np.where(reg == r)[0] for r in regs}


def metrics(i, p):
    e = y[i] - p[i]
    return (np.abs(e).mean(), np.sqrt((e ** 2).mean()),
            1 - (e ** 2).sum() / ((y[i] - y[i].mean()) ** 2).sum())  # R2 on pooled predictions


models = list(P)
rm = {k: np.array([metrics(idx[r], P[k])[1] for r in regs]) for k in models}
pairs = [("mean", "full"), ("mean", "basic"), ("basic", "full")]

rng = np.random.default_rng(SEED)
boot, macro, gain, mgain = [], [], [], []
for _ in range(B):
    s = rng.integers(0, len(regs), len(regs))
    i = np.concatenate([idx[regs[j]] for j in s])
    mt = {k: metrics(i, P[k]) for k in models}
    boot.append([mt[k] for k in models])
    macro.append([rm[k][s].mean() for k in models])
    gain.append([mt[a][1] - mt[b][1] for a, b in pairs])
    mgain.append([rm[a][s].mean() - rm[b][s].mean() for a, b in pairs])
boot, macro, gain, mgain = map(np.array, (boot, macro, gain, mgain))
q = lambda a: (np.percentile(a, 2.5, axis=0), np.percentile(a, 97.5, axis=0))
(lo, hi), (mlo, mhi), (glo, ghi), (mglo, mghi) = q(boot), q(macro), q(gain), q(mgain)

allidx = np.arange(len(y))
rows = []
for j, k in enumerate(models):
    mae, rmse, r2 = metrics(allidx, P[k])
    rows.append(dict(model=k, MAE=mae, RMSE=rmse, RMSE_lo=lo[j][1], RMSE_hi=hi[j][1],
                     macro_RMSE=rm[k].mean(), macro_lo=mlo[j], macro_hi=mhi[j],
                     R2=r2, R2_lo=lo[j][2], R2_hi=hi[j][2]))
grows = []
for j, (a, b) in enumerate(pairs):
    grows.append(dict(comparison=f"{a} minus {b}",
                      pooled_RMSE_gain=metrics(allidx, P[a])[1] - metrics(allidx, P[b])[1],
                      lo=glo[j], hi=ghi[j],
                      macro_RMSE_gain=rm[a].mean() - rm[b].mean(), macro_lo=mglo[j], macro_hi=mghi[j],
                      regions_improved=int((rm[b] < rm[a]).sum())))
summary = pd.DataFrame(rows).round(3)
gains = pd.DataFrame(grows).round(3)
by_region = pd.DataFrame({"region": regs.astype(int), "n": [len(idx[r]) for r in regs],
                          **{f"RMSE_{k}": rm[k].round(3) for k in models}})
os.makedirs("results", exist_ok=True)
summary.to_csv("results/loro_summary.csv", index=False)
gains.to_csv("results/loro_gains.csv", index=False)
by_region.to_csv("results/loro_by_region.csv", index=False)
print(summary.to_string(index=False)); print(gains.to_string(index=False)); print(by_region.to_string(index=False))
