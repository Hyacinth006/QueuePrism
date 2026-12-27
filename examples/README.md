# Wine Quality · shared inspection capacity

Cortez, Cerdeira, Almeida, Matos & Reis (2009). [Wine Quality](https://doi.org/10.24432/C56S3T), UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original CSVs are excluded. The HTML report and grid.csv are derived aggregate results. We constructed a binary target (sensory grade at most 5), fit models and simulated review queues. There are no observed inspection decisions. No affiliation or endorsement is implied.

From the root after downloading [the original ZIP](https://archive.ics.uci.edu/static/public/186/wine+quality.zip) into a temporary directory as wine.zip, supply its path in the first command. The training example additionally uses scikit-learn 1.6.1, SciPy and threadpoolctl. Tested with NumPy 2.0.2. Use fresh output names.

```sh
python examples/wine.py /path/to/wine.zip scored.csv
python -m queueprism.queue_report scored.csv --baseline Logistic --out result.html
```

All 6,497 rows retained. Identical vectors of 11 features share a fold and resampling unit (5,318 distinct vectors), not necessarily a producer or production batch. Five shuffled group folds, seed 42. Train red and white models separately, then pool out-of-fold scores. Logistic uses standardized inputs. Forest uses 200 trees with minimum leaf size 5. WithinRank uses the logistic percentile within each color. RoundedForest rounds scores to one decimal. A high score indicates lower priority for review.

At 25% budget the forest catches 63 more targets, with 279 newly caught and 216 lost. WithinRank leaves within-color order unchanged and loses 32 through allocation alone. Compare the four replay cells in wine.html. Intervals resample feature groups with fixed scores, not refitted models. The scenario is a retrospective demonstration, not a recommendation for production quality control.

To add the source note to the generic output, run `python audit/annotate.py result.html wine-report.html`.

Two of the 5,318 feature clusters span both colors. We keep matching feature vectors together across colors to avoid splitting duplicates across folds or bootstrap units. This conservative grouping makes no claim about physical batches. Models still train separately by color.
