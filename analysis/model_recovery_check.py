"""Phase 5: one-time recovery check for the final model structure.

NOT part of run_all.py -- simulates data from known ground-truth parameters
(including deliberate large spikes and one-sided censored observations,
mirroring real Moonlight/Tempest/Pathetique replication levels), fits the
exact same model structure used in 05_model.py, and asserts the posterior
recovers every hyperparameter inside its 89% credible interval. This is the
validation step every increment up to the final structure skipped -- they
were all fit directly to real data as a quick-look, never checked against
ground truth. Run by hand; results recorded in AI_LOG.md.
"""
import numpy as np
import pandas as pd
import pymc as pm
import pytensor.tensor as pt
import arviz as az

SAMPLE_KWARGS = dict(draws=3000, tune=3000, chains=4, cores=4, random_seed=20261205,
                      target_accept=0.95, progressbar=False)


def simulate(rng: np.random.Generator):
    n_mvt = 70
    n_famous_mvt = 4  # real data: Pathetique II, Moonlight I, Moonlight III, Tempest III only
    n_ordinary_obs = 95
    n_famous_obs = 18  # spread across those 4 -- same replication level as real data (~4-5 recordings each)
    n_censored = 3

    truth = dict(rho=0.885, tau_M=0.15, tau_R_ordinary=0.25, tau_R_famous=1.1, cv=0.19)

    # M shares ONE scale across every movement, famous or not -- matching the
    # actual fitted model (only one tau_M). The fame signal is meant to come
    # entirely through tau_R, not through M having a different scale by fame.
    true_M = np.abs(rng.standard_t(4, n_mvt)) * truth["tau_M"]

    mvt_idx_ord = rng.integers(n_famous_mvt, n_mvt, n_ordinary_obs)
    mvt_idx_fam = rng.integers(0, n_famous_mvt, n_famous_obs)
    mvt_idx = np.concatenate([mvt_idx_ord, mvt_idx_fam])
    touches_famous = np.concatenate([np.zeros(n_ordinary_obs, dtype=int), np.ones(n_famous_obs, dtype=int)])

    true_tau_R_i = np.where(touches_famous, truth["tau_R_famous"], truth["tau_R_ordinary"])
    true_R = rng.normal(0, true_tau_R_i)
    # 3 deliberate large spikes among the famous obs, mimicking Schiff's 110x Tempest step.
    spike_positions = n_ordinary_obs + np.array([0, 1, 2])
    true_R[spike_positions] = [3.2, 2.8, 3.5]

    true_s = true_M[mvt_idx] * np.exp(true_R)
    true_mu = truth["rho"] + true_s
    true_sigma = truth["cv"] * true_mu
    n_obs = n_ordinary_obs + n_famous_obs
    sim_ratio = rng.gamma(shape=(true_mu / true_sigma) ** 2, scale=(true_sigma ** 2 / true_mu))

    # Censor 3 observations (2 lower-bound, 1 upper-bound), same convention as real data.
    # Spikes are excluded from censoring -- need them visible as point obs.
    censorable = np.setdiff1d(np.arange(n_obs), spike_positions)
    cen_idx = rng.choice(censorable, n_censored, replace=False)
    is_lower = np.array([True, True, False])
    bound_cen = np.array([sim_ratio[idx] * (0.85 if lo else 1.15) for idx, lo in zip(cen_idx, is_lower)])

    point_mask = np.ones(n_obs, dtype=bool)
    point_mask[cen_idx] = False
    n_pts = int(point_mask.sum())
    all_mvt_idx = np.concatenate([mvt_idx[point_mask], mvt_idx[cen_idx]])
    all_touches_famous = np.concatenate([touches_famous[point_mask], touches_famous[cen_idx]])

    orig_to_pt_pos = -np.ones(n_obs, dtype=int)
    orig_to_pt_pos[np.where(point_mask)[0]] = np.arange(n_pts)

    return dict(truth=truth, n_mvt=n_mvt, n_pts=n_pts, all_mvt_idx=all_mvt_idx,
                all_touches_famous=all_touches_famous, ratio_pt=sim_ratio[point_mask],
                bound_cen=bound_cen, is_lower=is_lower, true_s=true_s,
                true_s_pt=true_s[point_mask], spike_pt_pos=orig_to_pt_pos[spike_positions])


def fit(sim: dict):
    n_mvt, n_pts = sim["n_mvt"], sim["n_pts"]
    all_mvt_idx, all_touches_famous = sim["all_mvt_idx"], sim["all_touches_famous"]

    with pm.Model():
        rho = pm.Beta("rho", mu=0.89, nu=2000)
        tau_M = pm.HalfNormal("tau_M", sigma=0.3)
        M_raw = pm.HalfStudentT("M_raw", nu=4, sigma=1.0, shape=n_mvt)
        M = pm.Deterministic("M", tau_M * M_raw)

        tau_R_ordinary = pm.HalfNormal("tau_R_ordinary", sigma=0.3)
        tau_R_famous = pm.HalfNormal("tau_R_famous", sigma=0.3)
        tau_R_i = pm.math.switch(all_touches_famous, tau_R_famous, tau_R_ordinary)
        R_raw = pm.Normal("R_raw", mu=0, sigma=1, shape=len(all_mvt_idx))
        R = pm.Deterministic("R", R_raw * tau_R_i)

        s = pm.Deterministic("s", M[all_mvt_idx] * pm.math.exp(R))
        mu = rho + s
        cv = pm.Gamma("cv", mu=0.187, sigma=0.02)
        sigma_all = cv * mu

        pm.Gamma("y_point", mu=mu[:n_pts], sigma=sigma_all[:n_pts], observed=sim["ratio_pt"])

        mu_cen = mu[n_pts:]
        sigma_cen = sigma_all[n_pts:]
        cen_dist = pm.Gamma.dist(mu=mu_cen, sigma=sigma_cen)
        logcdf_bound = pm.logcdf(cen_dist, sim["bound_cen"])
        censored_logp = pt.switch(sim["is_lower"], pt.log1p(-pt.exp(logcdf_bound)), logcdf_bound)
        pm.Potential("y_censored", censored_logp.sum())

        idata = pm.sample(**SAMPLE_KWARGS)
    return idata


def main() -> None:
    rng = np.random.default_rng(20261205)
    sim = simulate(rng)
    print(f"simulated: {sim['n_pts']} point obs, {len(sim['bound_cen'])} censored obs, "
          f"{sim['n_mvt']} movements, true params={sim['truth']}")

    idata = fit(sim)
    full = az.summary(idata, var_names=["rho", "tau_M", "M_raw", "tau_R_ordinary", "tau_R_famous", "cv"])
    n_div = int(idata.sample_stats["diverging"].sum())
    max_rhat, min_ess = float(full["r_hat"].max()), float(full["ess_bulk"].min())
    print(f"divergences={n_div}  max_rhat={max_rhat:.4f}  min_ess={min_ess:.0f}")
    assert n_div == 0 and max_rhat < 1.01 and min_ess > 400, "sampling gate failed on simulated data"

    print("\nrecovery (true value vs 89% credible interval):")
    all_recovered = True
    for k, v in sim["truth"].items():
        lb, ub = full.loc[k, "eti89_lb"], full.loc[k, "eti89_ub"]
        ok = lb <= v <= ub
        all_recovered &= ok
        print(f"  {k}: true={v:.3f}  89% CI=({lb:.3f}, {ub:.3f})  recovered={ok}")
    assert all_recovered, "recovery check failed: see which parameter(s) missed their 89% CI above"

    s_mean = idata.posterior["s"].mean(dim=("chain", "draw")).to_numpy()
    corr = np.corrcoef(sim["true_s_pt"], s_mean[: sim["n_pts"]])[0, 1]
    print(f"\ns recovery on point obs: corr(true_s, est_s)={corr:.3f}")
    spike_mask = sim["spike_pt_pos"] >= 0
    print(f"spike obs true_s={sim['true_s_pt'][sim['spike_pt_pos'][spike_mask]]}  "
          f"est_s={s_mean[sim['spike_pt_pos'][spike_mask]]}")


if __name__ == "__main__":
    main()
