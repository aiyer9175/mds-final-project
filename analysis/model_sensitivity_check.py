"""Phase 5: one-time prior sensitivity check on rho and cv.

NOT part of run_all.py -- this refits the model 4 extra times (~4x the
runtime of 05_model.py for no change in the committed outputs) purely to
check that the main fit's conclusions aren't an artifact of exactly where
rho and cv are anchored. Run by hand; results are recorded in AI_LOG.md
and the README decisions log, not written to analysis/outputs/.

Reuses the exact model structure in 05_model.py -- see that file for the
model's full rationale.
"""
import numpy as np
import pandas as pd
import pymc as pm
import pytensor.tensor as pt
import arviz as az

from importlib import import_module

m5 = import_module("05_model")

SAMPLE_KWARGS = dict(draws=3000, tune=3000, chains=4, cores=4, random_seed=20261205,
                      target_accept=0.95, progressbar=False)


def build_and_fit(pts, cen, rho_mu, rho_nu, cv_mu, cv_sigma, label):
    all_rows = pd.concat([pts, cen], ignore_index=True)
    n_pts = len(pts)
    mvt_key = list(zip(all_rows["work"], all_rows["movement_after"]))
    mvt_uniq = sorted(set(mvt_key))
    mvt_idx = np.array([mvt_uniq.index(k) for k in mvt_key])
    n_mvt = len(mvt_uniq)
    touches_famous = all_rows["touches_famous"].to_numpy().astype(int)

    ratio_pt = pts["ratio"].to_numpy()
    bound_cen = cen["ratio_bound"].to_numpy()
    is_lower = (cen["ratio_bound_type"] == "lower").to_numpy()

    with pm.Model():
        rho = pm.Beta("rho", mu=rho_mu, nu=rho_nu)
        tau_M = pm.HalfNormal("tau_M", sigma=0.3)
        M_raw = pm.HalfStudentT("M_raw", nu=4, sigma=1.0, shape=n_mvt)
        M = pm.Deterministic("M", tau_M * M_raw)

        tau_R_ordinary = pm.HalfNormal("tau_R_ordinary", sigma=0.3)
        tau_R_famous = pm.HalfNormal("tau_R_famous", sigma=0.3)
        tau_R_i = pm.math.switch(touches_famous, tau_R_famous, tau_R_ordinary)
        R_raw = pm.Normal("R_raw", mu=0, sigma=1, shape=len(all_rows))
        R = pm.Deterministic("R", R_raw * tau_R_i)

        s = pm.Deterministic("s", M[mvt_idx] * pm.math.exp(R))
        mu = rho + s
        cv = pm.Gamma("cv", mu=cv_mu, sigma=cv_sigma)
        sigma_all = cv * mu

        pm.Gamma("y_point", mu=mu[:n_pts], sigma=sigma_all[:n_pts], observed=ratio_pt)

        mu_cen = mu[n_pts:]
        sigma_cen = sigma_all[n_pts:]
        cen_dist = pm.Gamma.dist(mu=mu_cen, sigma=sigma_cen)
        logcdf_bound = pm.logcdf(cen_dist, bound_cen)
        censored_logp = pt.switch(is_lower, pt.log1p(-pt.exp(logcdf_bound)), logcdf_bound)
        pm.Potential("y_censored", censored_logp.sum())

        idata = pm.sample(**SAMPLE_KWARGS)

    full = az.summary(idata, var_names=["rho", "tau_M", "M_raw", "tau_R_ordinary", "tau_R_famous", "cv"])
    n_div = int(idata.sample_stats["diverging"].sum())
    print(f"[{label}] divergences={n_div}  max_rhat={full['r_hat'].max():.4f}  "
          f"rho={float(idata.posterior['rho'].mean()):.4f}  "
          f"tau_R_famous={float(idata.posterior['tau_R_famous'].mean()):.4f}  "
          f"cv={float(idata.posterior['cv'].mean()):.4f}")
    return idata


def main() -> None:
    pts, cen = m5.load_steps()
    print("=== main (rho mu=0.89 nu=2000, cv mu=0.187 sigma=0.02) ===")
    build_and_fit(pts, cen, 0.89, 2000, 0.187, 0.02, "main")
    print("-- rho prior loosened (nu 2000 -> 200) --")
    build_and_fit(pts, cen, 0.89, 200, 0.187, 0.02, "rho loose")
    print("-- rho prior shifted (mu 0.89 -> 0.85) --")
    build_and_fit(pts, cen, 0.85, 2000, 0.187, 0.02, "rho shifted")
    print("-- cv prior loosened (sigma 0.02 -> 0.08) --")
    build_and_fit(pts, cen, 0.89, 2000, 0.187, 0.08, "cv loose")
    print("-- cv prior shifted (mu 0.187 -> 0.25) --")
    build_and_fit(pts, cen, 0.89, 2000, 0.25, 0.02, "cv shifted")


if __name__ == "__main__":
    main()
