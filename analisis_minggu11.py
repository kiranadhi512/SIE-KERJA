"""Analisis terpadu Minggu 11 dari data/dataset_terintegrasi_provinsi_tahun.csv"""
import numpy as np, pandas as pd
from scipy import stats
D = "data/dataset_terintegrasi_provinsi_tahun.csv"

def fe_cluster(df, y, x, tahun_fe=True):
    z = df.dropna(subset=[y, x]).copy()
    X = [z[[x]].astype(float)]
    X.append(pd.get_dummies(z["provinsi"], drop_first=False, dtype=float))
    if tahun_fe: X.append(pd.get_dummies(z["tahun"], drop_first=True, dtype=float))
    X = pd.concat(X, axis=1); A = X.values; Y = z[y].values
    b = np.linalg.pinv(A.T @ A) @ A.T @ Y; e = Y - A @ b
    bread = np.linalg.pinv(A.T @ A); meat = np.zeros((A.shape[1],) * 2)
    g = z["provinsi"].values
    for k in np.unique(g):
        s = A[g == k].T @ e[g == k]; meat += np.outer(s, s)
    G, n, K = len(np.unique(g)), len(z), np.linalg.matrix_rank(A)
    V = bread @ meat @ bread * (G / (G - 1)) * ((n - 1) / (n - K))
    se = np.sqrt(V[0, 0]); p = 2 * (1 - stats.t.cdf(abs(b[0] / se), G - 1))
    return b[0], se, p, n, G

if __name__ == "__main__":
    d = pd.read_csv(D)
    for nm, y, x, t in [("TPT~PDRB (FE provinsi)", "tpt_rata2", "pdrb_growth_persen", False),
                        ("TPT~PDRB (FE provinsi+tahun)", "tpt_rata2", "pdrb_growth_persen", True),
                        ("TPT~UMP yoy (FE provinsi+tahun)", "tpt_rata2", "ump_yoy_persen", True)]:
        print(nm, [round(v, 3) for v in fe_cluster(d, y, x, t)])
