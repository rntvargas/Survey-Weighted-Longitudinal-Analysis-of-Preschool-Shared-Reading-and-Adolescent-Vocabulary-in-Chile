# Survey-Weighted Longitudinal Analysis of Preschool Shared Reading and Adolescent Vocabulary in Chile

Code, documentation and aggregate outputs for the ICICCDS 2027 paper:

> Quispe-Vargas, R., Yana-Yucra, A. M., Vilca-Solorzano, R. A., and Yana-Yucra, D. M. *Survey-Weighted Longitudinal Analysis of Preschool Shared Reading and Adolescent Vocabulary in Chile.*

![Overview of the main associations and the exploratory prediction benchmark](docs/figures/readme_overview.svg)

## What this repository contains

This repository contains the scripts, data dictionary, aggregate tables and diagnostic outputs used for the paper. Individual-level ELPI microdata are not redistributed. The raw files must be downloaded directly from the Chilean Observatorio Social and placed locally as described in [`data/README.md`](data/README.md).

The analysis links ELPI rounds 2010, 2012, 2017 and 2024. The primary analysis estimates survey-weighted associations between preschool shared reading and adolescent TVIP vocabulary. A separate exploratory analysis evaluates leave-one-region-out ridge prediction using 2012 information.

## Main findings represented by the aggregate outputs

- In the primary M2 model, daily reading was associated with 2.17 TVIP standard-score points versus no reading (95% CI 0.83--3.51; Holm-adjusted *p* = .006).
- Ten or more visible children's books were associated with 0.94 points (95% CI -0.06--1.93).
- The exploratory full ridge model had pooled RMSE 14.04, compared with 15.32 for the training-fold mean and 14.30 for the basic ridge model.
- The study is observational. The estimates are associations, not causal effects, and the prediction analysis does not support individual-level use.

## Repository layout

```text
code/
  primary/       survey-weighted association analysis
  exploratory/   cohort reconciliation and leave-one-region-out prediction
  figures/       scripts that regenerate paper figures from aggregate outputs
data/            empty data directory; raw and child-level files are not committed
docs/
  figures/       README image
  *.csv/json     data dictionary, original labels and file inventory
results/
  primary/       model estimates, weight audit, design and sensitivity outputs
  exploratory/   LORO accuracy, gains, regional RMSE and descriptives
```

## Data access and local layout

Download the public ELPI files from the Observatorio Social:

- [ELPI first round (2010)](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-primera-ronda)
- [ELPI second round (2012)](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-segunda-ronda)
- [ELPI third round (2017)](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-tercera-ronda)
- [ELPI fourth round (2024)](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-cuarta-ronda)

The scripts expect the raw files outside this repository. The exact folder names and required files are documented in [`code/primary/README.md`](code/primary/README.md). Do not commit `.dta`, `.rds`, `.csv` child-level files or other restricted data; the repository `.gitignore` excludes them.

## Quick start: exploratory analysis

From the repository root:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python code/exploratory/build_cohort_and_weight_audit.py
python code/exploratory/loro_ridge.py
python code/figures/make_paper_figures.py
```

The first command requires the public 2012 and 2024 ELPI files. The scripts write derived child-level data to `data/`, which is intentionally ignored by Git, and aggregate outputs to `results/` and `figures/`.

## Primary survey-weighted analysis

The primary workflow requires Python 3.12 and R 4.5.2. Install the R packages `survey`, `smcfcs` and `mitools`, then follow the numbered run order in [`code/primary/README.md`](code/primary/README.md). The workflow includes the four-wave linkage, weight-membership audit, analytic sample construction, M1/M2 survey models, sensitivity analyses, multiple imputation and independent variance checks.

## Key output files

| Paper component | Aggregate output |
|---|---|
| Weight-membership audit | [`results/primary/contraste_paneles.csv`](results/primary/contraste_paneles.csv) |
| M1/M2 estimates and Holm adjustment | [`results/primary/modelos.csv`](results/primary/modelos.csv) |
| All 44 sensitivity contrasts | [`results/primary/table_s2_all_44_contrasts.csv`](results/primary/table_s2_all_44_contrasts.csv) |
| Primary design summary | [`results/primary/diseno.csv`](results/primary/diseno.csv) |
| LORO summary metrics | [`results/exploratory/loro_summary.csv`](results/exploratory/loro_summary.csv) |
| Paired RMSE gains | [`results/exploratory/loro_gains.csv`](results/exploratory/loro_gains.csv) |
| Regional RMSE | [`results/exploratory/loro_by_region.csv`](results/exploratory/loro_by_region.csv) |

## Reproducibility notes

- The repository stores aggregate outputs, not individual records.
- The sensitivity specifications were not preregistered; most were chosen after the initial results.
- No cluster identifier is available in the public release used here, so the reported standard errors should be interpreted cautiously.
- The published multi-wave weights were audited by membership. The analysis uses `f_exp_10121724`, whose positive-weight membership matches the four-wave panel.
- Software versions and random seeds are recorded in the result session files and the paper.

## Citation

If you use this repository, please cite the paper and the repository metadata in [`CITATION.cff`](CITATION.cff).

## License and data availability

No individual-level data are included. The ELPI data remain subject to the terms and access conditions of the Observatorio Social. This repository contains research code and aggregate results for scholarly reproducibility.
