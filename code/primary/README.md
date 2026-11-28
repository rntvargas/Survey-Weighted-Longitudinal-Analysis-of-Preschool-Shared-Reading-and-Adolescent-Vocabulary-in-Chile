# Primary survey-weighted analysis

Run the scripts from the repository root in the order below. They resolve output paths relative to the repository, but the raw ELPI files must be stored outside the repository because child-level data are not redistributed.

## Expected raw-data layout

```text
work/elpi/ELPI_2012_2024/2012/datos/{evaluaciones,entrevistada,hogar,cuidado_infantil}_2012.dta
work/elpi/ELPI_2012_2024/2024/datos/evaluaciones_2024.dta
work/additional/2010/{Entrevistada,Hogar,Evaluaciones,Cuidado_infantil}_2010.dta
work/additional/2017/Base_Cuidador*.dta
work/additional/2017/Base Evaluaciones ELPI III.dta
```

If the downloaded files use different names, update the input paths in the relevant script and document the change in your local notes. Variable definitions are summarized in [`docs/diccionario_cohorte.csv`](../../docs/diccionario_cohorte.csv).

## Run order

| Order | Script | Main aggregate outputs |
|---:|---|---|
| 1 | `00_link_waves_and_weight_audit.py` | `results/primary/contraste_paneles.csv` |
| 2 | `01_prepare_analytic_sample.py` | `results/primary/flujo.csv` |
| 3 | `02_primary_survey_models.R` | `modelos.csv`, `contraste_lectura.txt`, `diseno.csv`, `seleccion_ipw.csv` |
| 4 | `03_selection_diagnostics.R` | follow-up balance diagnostics |
| 5 | `05_prepare_extended_frame.py` | caregiver-vocabulary frame |
| 6 | `06_sensitivity_models.R` | `sensibilidades_ampliadas.csv` |
| 7 | `09_prepare_imputation.py` | imputation analysis sample |
| 8 | `10_multiple_imputation.R` | `imputacion_resultados.csv` |
| 9 | `12_independent_variance_check.py` | `verificacion_varianza_independiente.json` |
| 10 | `13_participant_flow.R` | participant-flow counts |

The R workflow uses `survey`, `smcfcs` and `mitools`. Install them in the active R environment before running the `.R` scripts. The repository's `results/primary/` directory contains the aggregate outputs distributed with the paper, so the results can be inspected without downloading the microdata.
