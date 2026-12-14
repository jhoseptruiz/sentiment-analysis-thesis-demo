# Clasificador de titulares: resultados

Generado por `entrenar.py` el 2026-11-21 04:04. Etiquetas: `etiquetas_claude.csv`
(etiquetadas por Claude con `guia_etiquetado.md`).

**Ojo:** la prueba mide acuerdo con las etiquetas de Claude, no con humanos. La validez real
se mide con `muestra_humana.csv` cuando los autores la etiqueten.

## Datos (separación temporal)

| Conjunto | Período | Titulares | Clases ['no_relevante', 'negativo', 'neutro', 'positivo'] |
|---|---|---|---|
| Entrenamiento | < 2026-07-15 | 1220 | [374, 92, 545, 209] |
| Validación | 2026-07-15 a 2026-09-10 | 347 | [98, 24, 185, 40] |
| Prueba | ≥ 2026-09-10 | 784 | [259, 46, 379, 100] |

Se sacaron de entrenamiento y validación los titulares idénticos a alguno de prueba.

## Resumen en prueba

| Modelo | Macro-F1 (4 clases) | F1 relevancia | Macro-F1 sentimiento (solo relevantes) |
|---|---|---|---|
| A. BETO-tuits (actual) | 0.338 | 0.802 | 0.556 |
| C. TF-IDF + reg. logística | 0.601 | 0.905 | 0.582 |
| F. BETO afinado (destilado) | 0.675 | 0.905 | 0.693 |

- TF-IDF: C = 2 (macro-F1 validación 0.633); reentrenado con entrenamiento + validación.
- BETO (`dccuchile/bert-base-spanish-wwm-cased`): mejor época 5 (macro-F1 validación 0.684); entrenamiento 22.3 min en CPU;
  inferencia 34.8 ms por titular en CPU.
- BETO-tuits no clasifica relevancia: todo lo trata como relevante.

## Detalle por modelo

### A. BETO-tuits (actual)

Macro-F1: **0.338**

```
              precision    recall  f1-score   support

no_relevante      0.000     0.000     0.000       259
    negativo      0.330     0.630     0.433        46
      neutro      0.529     0.702     0.603       379
    positivo      0.238     0.460     0.314       100

    accuracy                          0.435       784
   macro avg      0.274     0.448     0.338       784
weighted avg      0.305     0.435     0.357       784
Matriz de confusión (filas = real, columnas = predicho; orden ['no_relevante', 'negativo', 'neutro', 'positivo']):
[[  0  20 170  69]
 [  0  29  17   0]
 [  0  35 266  78]
 [  0   4  50  46]]
```

### C. TF-IDF + reg. logística

Macro-F1: **0.601**

```
              precision    recall  f1-score   support

no_relevante      0.854     0.722     0.782       259
    negativo      0.217     0.217     0.217        46
      neutro      0.732     0.765     0.748       379
    positivo      0.593     0.730     0.655       100

    accuracy                          0.714       784
   macro avg      0.599     0.609     0.601       784
weighted avg      0.725     0.714     0.717       784
Matriz de confusión (filas = real, columnas = predicho; orden ['no_relevante', 'negativo', 'neutro', 'positivo']):
[[187   1  63   8]
 [  3  10  23  10]
 [ 25  32 290  32]
 [  4   3  20  73]]
```

### F. BETO afinado (destilado)

Macro-F1: **0.675**

```
              precision    recall  f1-score   support

no_relevante      0.901     0.664     0.764       259
    negativo      0.500     0.587     0.540        46
      neutro      0.718     0.792     0.753       379
    positivo      0.587     0.710     0.643       100

    accuracy                          0.727       784
   macro avg      0.676     0.688     0.675       784
weighted avg      0.749     0.727     0.730       784
Matriz de confusión (filas = real, columnas = predicho; orden ['no_relevante', 'negativo', 'neutro', 'positivo']):
[[172   3  79   5]
 [  0  27  15   4]
 [ 19  19 300  41]
 [  0   5  24  71]]
```

