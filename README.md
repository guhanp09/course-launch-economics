# Course Launch Economics

An independent, AI-assisted work sample on launching an executive education course. The exercise compares a six-week applied AI operations cohort with a twelve-week leadership certificate. It uses eight public programme observations and a separate operating model with synthetic costs and conversion rates.

**Decision:** Validate the six-week India pilot before committing to delivery. At the illustrative ₹62,000 tuition, the base case yields 41.1 retained learners and 20.7% contribution margin after direct cohort and acquisition costs. The downside case falls to 27.9 learners and 2.0%. The longer course misses the 20% hurdle in all three modelled cases.

| Option | Case | Retained learners | Net tuition | Cohort contribution | Margin | Commercial gate |
|---|---|---:|---:|---:|---:|---|
| Operations pilot | Downside | 27.9 | ₹17.29 lakh | ₹0.34 lakh | 2.0% | Hold |
| Operations pilot | Base | 41.1 | ₹25.49 lakh | ₹5.28 lakh | 20.7% | Pass |
| Operations pilot | Upside | 52.8 | ₹32.74 lakh | ₹9.64 lakh | 29.4% | Pass |
| Leadership certificate | Downside | 24.8 | ₹24.34 lakh | –₹3.22 lakh | –13.2% | Hold |
| Leadership certificate | Base | 36.6 | ₹35.91 lakh | ₹3.18 lakh | 8.9% | Hold |
| Leadership certificate | Upside | 47.8 | ₹46.87 lakh | ₹9.25 lakh | 19.7% | Hold |

- [Launch decision brief](Launch%20decision.md) covers the target learner, alternatives, partner brief, positioning, channel plan, and learning measures.
- [Excel model](outputs/course_launch_model.xlsx) has editable course and scenario controls and a formula-driven cohort calculation.
- [Benchmark data](data/benchmark.csv) records each programme’s source, market, date, reporting currency, and fee basis.
- [Scenario results](outputs/scenario_results.csv) and [price/conversion sensitivity](outputs/price_conversion_grid.csv) expose every comparison and each underlying cost and enrolment measure.

## Reproduce the model

Python 3.10 or newer works with the standard library.

```sh
python3 -m unittest discover -s tests -v
python3 launch_model.py
python3 launch_model.py --output new-results
```

Edit [the assumptions](data/assumptions.json) to use different budgets, conversion rates, partner economics, or cohort limits. The CLI writes CSV and a benchmark summary. The supplied workbook changes with its own editable inputs. For the supplied assumptions, the workbook builder compares retained learners, net tuition, contribution, margin and the gate against Python in all six scenarios.

The optional [workbook builder](tools/build-workbook.mjs) requires the OpenAI artifact-tool runtime. Run it from the project root after regenerating the scenario CSV, passing a path for its preview PNG. The published workbook and the Python analysis are usable independently of that build dependency.

## Model boundary

Each acquisition channel uses deduped first-touch leads as an assumption. The model progresses through application, qualification, and paid booking. Price elasticity is a dial, with no observed response curve. Paid demand is capped before refunds. Net tuition is booked tuition after assumed refunds, exclusive of GST. The model deducts partner revenue share on net tuition, payment processing on gross tuition, delivery costs for retained learners, acquisition spend and fixed cohort costs. Contribution excludes corporate overhead and income tax. It is a single-cohort contribution view with simplified timing.

Catalogue entries are dated advertised offers. Different credential types, cohort dates, intensities and fee bases make them useful positioning evidence with limits. Demand remains a hypothesis for discovery and the pilot. The example uses independent assumptions for all internal economics, learner metrics and proposed thresholds. It uses public catalogue facts and synthetic operating inputs. Enrolment, payments, partner approval and learning outcome measurement are proposed follow-up stages.

AI assistance was used to develop the analysis and code. See the linked launch brief for evidence and interpretation boundaries.
