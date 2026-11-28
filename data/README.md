# Data directory

This directory is intentionally empty in the public repository. Individual-level ELPI files are not redistributed.

Download the public files from the Observatorio Social of Chile's Ministry of Social Development and Family:

- [First round, 2010](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-primera-ronda)
- [Second round, 2012](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-segunda-ronda)
- [Third round, 2017](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-tercera-ronda)
- [Fourth round, 2024](https://observatorio.ministeriodesarrollosocial.gob.cl/elpi-cuarta-ronda)

The exploratory workflow builds `data/cohorte_2012_2024.csv` with 6,688 children aged 36--71 months in 2012 who have both TVIP scores. Follow the variable definitions in [`../docs/diccionario_cohorte.csv`](../docs/diccionario_cohorte.csv) and the path instructions in [`../code/primary/README.md`](../code/primary/README.md).

Do not commit raw `.dta` files, derived child-level `.csv` files or `.rds` files. The repository `.gitignore` is configured to exclude them.
