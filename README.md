# QueuePrism

**How many more errors can your team catch with the same review budget?**

QueuePrism compares two scoring methods on the same labeled requests. It shows who enters review, who drops out, and how much of the change comes from ranking requests within groups or moving review slots between them.

[Sample CSV](demo.csv) · [Wine experiment](examples/README.md) · [Offline HTML report](examples/wine.html) · [Statistical methods](audit/README.md)

![Random forest versus logistic regression across 19 review budgets. The shaded area shows the simultaneous 95% band.](examples/budget.gif)

In a simulated inspection of 6,497 wines, a random forest caught **63 more low-scoring wines** than logistic regression at 25% capacity. The animation shows the gain per 1,000 incoming records. The lower edge of the 95% band stayed above zero at all 13 tested budgets from 20% through 50%.

## Inside the 25% review queue

One team inspects 1,624 records across red and white wines. A target is a wine with a sensory grade of 5 or lower. Both methods selected 959 of the same targets, but they disagreed on another 495.

![Logistic regression caught 1,175 targets and the forest caught 1,238. The forest gained 279 and lost 216.](examples/turnover.png)

### Separate ranking from allocation

**Ranking** determines which wines come first within each color. **Allocation** determines how many red and white wines get a slot. QueuePrism starts with the logistic queue and swaps in each part of the forest queue, one at a time.

![Changing ranking first adds 52 catches and allocation adds 11. Changing allocation first adds zero and ranking adds 63.](examples/contributions.png)

The order matters. Averaging the two paths assigns **57.5** extra catches to ranking and **5.5** to allocation. Together they account for all 63.

### What if the rankings stay exactly the same?

Convert each logistic score to a percentile within its color, then pool the two lists again. Every red wine keeps its position among reds. Every white wine keeps its position among whites.

![Percentiles moved 279 review slots from red to white wines. Target catches dropped from 1,175 to 1,143.](examples/allocation.png)

All 32 lost catches come from the shift in slots. A comparison of rankings within each color would miss that change.

## Quick start

Run these commands from the repository root with Python 3.9 or newer. NumPy is the only runtime dependency.

```sh
python -m pip install .
queueprism demo.csv --baseline base --budget 0.25
queueprism-report demo.csv --baseline base --out audit.html
```

Open `audit.html` locally. Drag the budget slider to compare the two queues, inspect ties at the cutoff, or change the cost of a missed target. Choose a fresh output filename for each report.

### Bring your own predictions

Use one row per request. **Lower scores enter review first.** Negate scores if higher values mean higher priority.

```csv
id,bad,group,stratum,base,challenger
r1,1,user1,siteA,0.72,0.19
r2,0,user1,siteA,0.91,0.93
r3,0,user2,siteB,0.12,0.46
r4,1,user3,siteB,0.35,0.31
```

| Column | What it represents |
|---|---|
| `id` | Unique request ID used to align prediction files |
| `bad` | Known outcome for every request, 1 for a target and 0 otherwise |
| `group` | Unit to resample together, such as all requests from one user |
| `stratum` | Partition that receives slots, such as a site or team. Use a constant for one queue. |
| Remaining columns | One numeric score per method |

Add `--scores other.csv` to join more methods by ID. The additional file needs an `id` column followed by new score columns and exactly the same requests.

<details>
<summary>Python API and reproducibility</summary>

```python
from queueprism import load, scan

y, scores, clusters, queues = load("demo.csv")
rows = scan(y, scores["base"], scores["shift"], clusters, queues,
            [.125, .25, .375, .50], seed=42)
print([r for r in rows if r["component"] == "net"])
```

Both commands accept `--seed 42 --repeats 2000`. The seed sets the tie order and bootstrap stream. To vary only tie order, pass a fixed `bootstrap_seed` to `scan`. CSV inputs are sorted by ID. Keep the same row order when passing arrays. Group and stratum labels accept integers and nonempty strings without surrounding whitespace.

Run `python -m unittest discover -s tests` for the tests. To regenerate the static figures from the [Wine counts](audit/result.log), install Pillow and run `python examples/figures.py`.

</details>

<details>
<summary>How to interpret bands, ties and costs</summary>

The budget sweep uses a paired cluster bootstrap with fixed predictions. Each simultaneous band covers the tested grid for one comparison and one component. The fixed-budget leakage metric uses all targets as its denominator. The sweep reports extra catches per 1,000 incoming requests.

Rounding forest scores to one decimal left 633 records tied for 426 slots. Changing only the tie order split the positive window in one of five runs. See the [tie experiment](audit/ties.log) and [audit notes](audit/README.md).

The cost table assumes equal review costs and successful resolution of every reviewed target. Use outcomes for the entire queue to avoid selection bias.

</details>

## License and data

[MIT](LICENSE) covers QueuePrism code © 2026 Hyacinth006. The [Wine Quality dataset](https://doi.org/10.24432/C56S3T) by Cortez et al. (2009) and the derived Wine figures and results use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We created binary labels, fitted models and simulated inspection queues. [Data and experiment details](examples/README.md)
