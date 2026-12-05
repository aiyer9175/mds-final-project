"""Hierarchical Bayesian model of carry-over and direct entry across sonata movements.

plays[k] = rho_s * plays[k-1] + D[k],  D[k] = d[k] * plays[k-1] >= 0
  rho_s : share of listeners who carry on to the next movement (one per sonata,
          partially pooled across sonatas on the logit scale)
  d[k]  : direct entries at movement k, as a multiple of the previous movement's plays
          (heavy-tailed half-Cauchy prior: most steps ~0, a few can be large)
  noise : lognormal, multiplicative
"""
import numpy as np, pandas as pd, pymc as pm, arviz as az

data = {
 'No. 3':  [802121, 726641, 595864, 564315],
 'No. 5':  [761375, 669077, 539960],
 'No. 6':  [524590, 473693, 490785],
 'No. 8 Pathétique': [2284303, 5722907, 2480504],
 'No. 9':  [428709, 458411, 331662],
 'No. 14 Moonlight': [48540720, 8168590, 20072757],
 'No. 16': [226502, 196734, 165190],
 'No. 20': [268731, 220636],
 'No. 30 Op. 109': [211664, 217658, 184673],
}
names = list(data)
rows = []
for s_idx, (s, p) in enumerate(data.items()):
    for k in range(1, len(p)):
        rows.append(dict(sonata=s, s_idx=s_idx, step=f'{"I II III IV".split()[k-1]}→{"I II III IV".split()[k]}',
                         prev=p[k-1], obs=p[k]))
df = pd.DataFrame(rows)
s_idx = df.s_idx.values
log_prev, log_obs = np.log(df.prev.values), np.log(df.obs.values)

with pm.Model() as m:
    mu = pm.Normal('mu', mu=np.log(0.85/0.15), sigma=1.0)          # typical carry-over ~85%
    tau = pm.HalfNormal('tau', 0.5)                                 # spread across sonatas
    z = pm.Normal('z', 0, 1, shape=len(names))
    rho = pm.Deterministic('rho', pm.math.sigmoid(mu + tau * z))
    d = pm.HalfStudentT('d', nu=3, sigma=0.1, shape=len(df))       # direct entry (sparse-ish)
    sigma = pm.HalfNormal('sigma', 0.15)
    mean = log_prev + pm.math.log(rho[s_idx] + d)
    pm.Normal('y', mu=mean, sigma=sigma, observed=log_obs)
    share = pm.Deterministic('direct_share', d / (rho[s_idx] + d))
    idata = pm.sample(2000, tune=2000, chains=4, target_accept=0.995, random_seed=7, progressbar=False)

post = idata.posterior
sh = post['direct_share'].stack(n=('chain', 'draw')).values
dd = post['d'].stack(n=('chain', 'draw')).values
out = df[['sonata', 'step', 'prev', 'obs']].copy()
out['observed_ratio'] = (df.obs / df.prev).round(3)
out['direct_share_median'] = np.median(sh, axis=1).round(2)
out['direct_share_5%'] = np.quantile(sh, 0.05, axis=1).round(2)
out['direct_share_95%'] = np.quantile(sh, 0.95, axis=1).round(2)
out['P(direct entry > 10% of prev plays)'] = (dd > 0.10).mean(axis=1).round(2)
pd.set_option('display.width', 200)
print(out.to_string(index=False))
r = post['rho'].stack(n=('chain', 'draw')).values
print('\ncarry-over rho by sonata (median, 90% interval)')
for i, s in enumerate(names):
    print(f'  {s:18s} {np.median(r[i]):.2f}  [{np.quantile(r[i], .05):.2f}, {np.quantile(r[i], .95):.2f}]')
print('\ntypical carry-over (sigmoid mu):', np.round(np.quantile(1/(1+np.exp(-post["mu"].values.ravel())), [.05, .5, .95]), 2))
print(az.summary(idata, var_names=['mu', 'tau', 'sigma'], round_to=3)[['mean', 'r_hat', 'ess_bulk']])
print('divergences:', int(idata.sample_stats.diverging.sum()))
out.to_csv('direct_entry_estimates.csv', index=False)
