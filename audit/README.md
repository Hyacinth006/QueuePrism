# Statistical audit

## Estimands

All rows are eligible. K is the budget fraction times the current row count, rounded half up using the decimal spelling of the fraction. A shared seeded permutation breaks ties before outcomes are inspected. A review is counted as catching a target if its label is 1. A lower leakage rate is better. The fixed-budget leakage difference in percentage points divides by the number of targets. The scan instead reports extra catches per 1,000 incoming requests. Its sign and denominator differ.

| Within-stratum order | Baseline slots | Challenger slots |
|---|---:|---:|
| Baseline | A | C |
| Challenger | B | D |

Fixed gain is B − A. Ranking contribution is ((B − A) + (D − C)) / 2. Allocation contribution is ((C − A) + (D − B)) / 2. The sum equals D − A. This symmetric two-factor decomposition splits the interaction equally. It is descriptive. It gives no causal interpretation to the factors. With unchanged internal order, B = A and D = C.

## Uncertainty and windows

Resample clusters uniformly with replacement. Copy all rows from each sampled cluster, hold the shared tie order fixed, recompute K and both slot allocations, and replay all four queues. Cluster sizes may vary. The estimand weights rows, not clusters equally. Both methods see identical draws. Fixed-budget leakage intervals omit draws with zero targets. Scans keep them because the denominator is incoming rows.

For each component take the maximum absolute difference from the observed curve over the prespecified grid in each bootstrap draw. Add and subtract the 95th percentile of these maxima from the observed curve. This is an approximate unstudentized simultaneous band for one component and one comparison. Pointwise intervals use percentile limits. Neither corrects for tuning, other components, other comparisons, selected datasets, or model training. Sparse clusters and heavy ties may invalidate bootstrap approximations. A stable resampling seed check is not a coverage proof.

The HTML uses 19 points from 5% to 50% in steps of 2.5 percentage points. A run requires positive values at consecutive grid points spanning at least three distinct observed review counts. Observed runs use gain > 0. Supported runs use simultaneous lower bound > 0. Reports flag small demonstrations. Never claim interpolation between points. When methods use group percentiles, their supplied scores remain fixed in each draw.

## Reproduce the audit

Run from the repository root with the local package on PYTHONPATH or installed. See examples/README.md for the original archive and dependencies. Use fresh file paths.

```sh
python examples/wine.py wine.zip scored.csv
python audit/run.py scored.csv check.csv
python audit/independent.py scored.csv check.csv
python audit/sensitivity.py scored.csv
```

The independent script imports no QueuePrism code. It explicitly repeats resampled rows and computes red and white prefix counts separately. It uses integer arithmetic for the 19 budgets and splits the interaction term. It checks 228 rows with five numeric results each, including both band endpoints, to absolute tolerance 1e-10. It shares the wine predictions and random design. It checks computational agreement, not external validity. The original matrix of scores is reproduced by examples/wine.py. The sensitivity script varies the bootstrap seed while retaining the original tie permutation.

The legacy binary floating-point calculation could allocate 14 rather than 15 slots at 29% of 50. The decimal implementation fixes this. None of the original wine grid draws changed. Window detection also now requires distinct integer quotas. See the tests directory for regression cases.

Optional chart reproduction uses Pillow and Arial or DejaVu Sans with python examples/animate.py. The GIF shows all 19 measured points and starts at the primary 25% budget.

### Which ordering did the band use?

Run `python audit/ties.py scored.csv` to vary the tie seed from 42 to 46 with 2,000 bootstrap draws held fixed at seed 42. [Results](ties.log) show the Forest lower band above zero at the same 13 grid points in all five runs. RoundedForest starts at 20%, 25% or 27.5% and loses the 40% point in one run. At 25% its attainable catch counts range from 1,156 to 1,363 under arbitrary boundary orderings. These extrema describe a single budget. They do not form a simultaneous band. Five orderings cannot establish robustness to every tie rule.
