# ADR-0018: The bias model (M-4.4) is solved exactly, without PyMC

- **Status:** Accepted (draft from T-040, merged in #44; numbered 2026-12-02). Amends
  the M-4.4 line of [ADR-0005](0005-analysis-stack.md).
- **Date:** 2026-12-01
- **Related:** ADR-0005, M-4.4, T-040, T-043, T-050, T-060

## Context
[ADR-0005](0005-analysis-stack.md) names PyMC + ArviZ for the hierarchical
Bayesian model of M-4.4. T-040 implements that model. With the sampling error
`σ_i` of each poll known (M-4.1), the model is linear and Gaussian: given the
variance scales (`τ_b`, `τ_γ` and, after T-040 D-7, `τ_ε`), the house terms
`b` and election misses `γ` can be integrated out analytically, and only the
three scales are unknown. The MVP data have 47 units (final polls × named
entities).

PyMC would add a large dependency tree (PyTensor, which wants a C compiler on
Windows to run at a usable speed), MCMC diagnostics (R-hat, divergences), and
results that move slightly with the seed.

## Decision
- Solve M-4.4 **exactly** with NumPy/SciPy (already dependencies):
  closed-form conditional posteriors of `b` and `γ` given the scales, and a
  numerical integration of the scales on a grid (`sondaje.stats.bayes`).
- Every reported quantity (`m`, `b`, `γ`) is a linear combination of `b` and
  `γ`, so its posterior is a mixture of normals: means, equal-tailed
  intervals and sign probabilities are computed from the mixture, with no
  sampling noise and no seed.
- The fit checks that replace R-hat are: little posterior mass near the upper
  end of the grid, and the same results on a grid of half the resolution.
- No new runtime dependency is added. PyMC + ArviZ stay the documented option
  if a later model is no longer Gaussian with known variances (for example a
  binomial likelihood on the counts, or `σ_i` estimated per house).

## Consequences
- `uv sync` is unchanged; `sondaje bayes` runs in about 8 s on Windows (about
  70 s with the sensitivity grid).
- Outputs are deterministic and reproducible bit for bit, which suits the
  static site (T-050) and the trust score (T-043).
- The grid approach scales with the number of variance parameters, not with
  the data: it suits 2–4 scales; a model with many more hyper-parameters
  would need MCMC (and this ADR revisited).
- ADR-0005's line "PyMC + ArviZ (M-4.4)" should read "NumPy/SciPy, exact
  (M-4.4; PyMC + ArviZ if the model leaves the Gaussian family)".

## Alternatives considered
- **PyMC + ArviZ (ADR-0005).** Flexible, but heavy for a Gaussian model with
  three scale parameters, and stochastic.
- **Empirical Bayes (scales fixed at their maximum-likelihood values).**
  Simpler, but it ignores the uncertainty of the scales, which is large with
  3 elections; intervals would be too narrow.
