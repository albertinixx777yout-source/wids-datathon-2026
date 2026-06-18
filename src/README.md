# src/ — código modular

A medida que el notebook crezca, mueve la lógica reutilizable aquí. Estructura sugerida:

```
src/
├── data.py          # descarga / carga / splits
├── features.py      # ingeniería de variables (temporales, geográficas, etc.)
├── models.py        # entrenamiento (Cox, RSF, LightGBM, ensembles)
├── evaluate.py      # métricas (C-index) y validación
└── submit.py        # construcción del submission.csv en el formato oficial
```

Importa desde el notebook con, por ejemplo:

```python
import sys; sys.path.append('../src')
from features import build_temporal_features
```
