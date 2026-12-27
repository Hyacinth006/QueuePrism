# QueuePrism

**Did the model rank requests better, or did it move review slots between queues?**

QueuePrism compares scores on the same labeled requests under a shared review budget. It counts which errors enter or leave review, replays each ranking with the other method’s quotas, and shows how the answer changes as capacity grows.

![A 19-step sweep of the random forest gain over logistic regression, with a simultaneous uncertainty band](examples/budget.gif)

[Wine experiment](examples/README.md) · [Offline HTML report](examples/wine.html) · [Statistical audit](audit/README.md) · [Synthetic example](demo.csv)

## One queue, two very different explanations

In a [public wine quality dataset](https://doi.org/10.24432/C56S3T), suppose inspectors can review 1,624 of 6,497 records. We mark sensory scores of 5 or lower as targets. Red and white wines share the same team. Higher catch counts are better.

| Method | Targets caught | Change | Ranking | Slot allocation |
|---|---:|---:|---:|---:|
| Logistic regression | 1,175 | — | — | — |
| Random forest | 1,238 | +63 | +57.5 | +5.5 |
| Logistic scores converted to percentiles within each color | 1,143 | −32 | 0 | −32 |

The forest brought 279 new targets into review and displaced 216. Switching to percentiles left both internal rankings unchanged, yet shifted 279 review slots away from red wine. All 32 lost catches came from that shift.

**Ties matter.** With forest scores rounded to one decimal, 633 records compete for 426 remaining slots at 25%. Changing only the tie order split the supported window in one of five trials. See the [sensitivity results](audit/ties.log).

The animation shows the forest comparison. Its lower confidence band was above zero at the 13 tested budgets from 20% through 50%. The band covers one comparison on a discrete grid. It does not identify an optimal budget, a continuous interval, or an effect in a new population.

_Data and derived chart: Cortez et al. (2009), [UCI Wine Quality](https://doi.org/10.24432/C56S3T), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We constructed labels, fitted models and simulated queues._

## Try it locally

From the repository root, use Python 3.9+ with NumPy 1.23+. The demo uses eight synthetic records. Open the resulting HTML locally in a browser. Report paths must be new.

```sh
python -m queueprism.core demo.csv --baseline base --budget 0.25
python -m queueprism.queue_report demo.csv --baseline base --out audit.html
python -m unittest discover -s tests
```

After local installation with `python -m pip install .`, the equivalent commands are `queueprism` and `queueprism-report`. No model service or internet connection is required for evaluation.

## Bring your own predictions

Use one row per request. Put these four metadata columns first, followed by numeric scores. **Lower scores enter review first.** Negate a high-risk score if necessary.

```csv
id,bad,group,stratum,base,challenger
r1,1,user1,siteA,0.72,0.19
r2,0,user1,siteA,0.91,0.93
r3,0,user2,siteB,0.12,0.46
r4,1,user3,siteB,0.35,0.31
```

- **id** is a unique, case-sensitive string. CSV rows are sorted by ID. Array callers should preserve row order.
- **bad** is 1 if the request should be caught, 0 otherwise. Both methods must share this definition and the same requests.
- **group** is the independent resampling unit. Repeated requests from one user should travel together.
- **stratum** is a queue partition such as a site, team or model fold. Use a single constant when no partition applies.

To join another prediction file, add `--scores other.csv`. It must contain an ID column named `id` followed by new score columns. Duplicate or unmatched keys, malformed rows, missing values and nonfinite scores fail validation. No automatic join can detect a valid ID attached to the wrong prediction.

## Read the report

1. **Net catches** compare the two pooled queues. **Fixed quotas** keep each partition’s baseline slots and change its ranking.
2. **Ranking and allocation** average the two possible replacement orders. Fractions such as 57.5 are contributions, not fractional reviewed requests.
3. **Budget sweep** reports extra catches per 1,000 incoming requests. Drag the slider to inspect a grid point. Expand the table for all four components.
4. **Ties** show theoretical catch limits and the observed range across 100 tie permutations. These ranges are distinct from bootstrap intervals.
5. **Cost sensitivity** assumes every reviewed error is resolved and all reviews cost one unit. It compares a finite set of budgets.

The tool is intended for retrospective audits of fully labeled queues with similar per-item costs. Labels collected only from reviewed records can bias comparisons. The package does not model reviewer accuracy, refit classifiers during resampling, or solve online staffing decisions.

## Python API

```python
from queueprism.inputs import load
from queueprism.budget_scan import scan

y, scores, clusters, queues = load("demo.csv")
rows = scan(y, scores["base"], scores["shift"], clusters, queues,
            [.125, .25, .375, .50], seed=42)
print([r for r in rows if r["component"] == "net"])
```

The synthetic demo is too small for inference. See the [audit notes](audit/README.md) for assumptions and reproduction checks. 
Both commands accept `--seed 42 --repeats 2000`. The seed sets both the tie order and the bootstrap stream. To vary only tie order, pass a fixed `bootstrap_seed` to `scan`. Group and stratum labels accept integers and nonempty strings without surrounding whitespace. Integer 1 and string "1" identify distinct groups. Booleans are invalid.

## Licensing

[MIT](LICENSE) covers QueuePrism code © 2026 Hyacinth006. Wine Quality and the derived Wine examples, figures and results retain separate [CC BY 4.0 attribution](examples/README.md).
