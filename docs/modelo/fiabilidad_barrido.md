# Banco de fiabilidad del escáner

Generado por `python scripts/banco_fiabilidad.py`. Usa la CLI tal cual; no entrena ni modifica `models/`.

- **Detectada**: un hallazgo cubre la vulnerabilidad conocida con una categoría aceptable (`data/fiabilidad/verdad_conocida.json`).
- **Bloqueante**: severidad alta y estado «potencial» (política D2 del integrador).
- **Hallazgos sin verdad**: no coinciden con ninguna vulnerabilidad documentada; pueden ser falsos positivos o vulnerabilidades no documentadas.

## Vulnerabilidades conocidas

| Proyecto | Modelo | Detectadas | Otra categoría | No detectadas | Recall | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Sin verdad |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| demo_microservices | `vulnminer_baseline@0.5` | 9/12 | 1 | 2 | 0.75 | 16 | 164.95 | 12.5 % | 9 | 6 |
| demo_microservices | `vulnminer_baseline@0.6` | 8/12 | 0 | 4 | 0.67 | 13 | 134.02 | 7.7 % | 7 | 5 |
| demo_microservices | `vulnminer_baseline@0.7` | 6/12 | 0 | 6 | 0.50 | 11 | 113.4 | 36.4 % | 5 | 5 |
| demo_microservices | `vulnminer_baseline@0.8` | 5/12 | 0 | 7 | 0.42 | 7 | 72.16 | 28.6 % | 3 | 2 |
| demo_microservices | `cand_A_indicadores@0.5` | 10/12 | 1 | 1 | 0.83 | 19 | 195.88 | 21.1 % | 8 | 8 |
| demo_microservices | `cand_A_indicadores@0.6` | 10/12 | 1 | 1 | 0.83 | 19 | 195.88 | 21.1 % | 8 | 8 |
| demo_microservices | `cand_A_indicadores@0.7` | 10/12 | 1 | 1 | 0.83 | 19 | 195.88 | 26.3 % | 7 | 8 |
| demo_microservices | `cand_A_indicadores@0.8` | 10/12 | 0 | 2 | 0.83 | 16 | 164.95 | 18.8 % | 7 | 6 |
| demo_microservices | `cand_B_literales3@0.5` | 9/12 | 1 | 2 | 0.75 | 19 | 195.88 | 26.3 % | 8 | 9 |
| demo_microservices | `cand_B_literales3@0.6` | 9/12 | 1 | 2 | 0.75 | 16 | 164.95 | 6.2 % | 8 | 6 |
| demo_microservices | `cand_B_literales3@0.7` | 9/12 | 1 | 2 | 0.75 | 15 | 154.64 | 13.3 % | 7 | 5 |
| demo_microservices | `cand_B_literales3@0.8` | 9/12 | 0 | 3 | 0.75 | 14 | 144.33 | 14.3 % | 7 | 5 |

### Detalle · demo_microservices

| Id | Archivo | Líneas | Esperadas | `vulnminer_baseline@0.5` | `vulnminer_baseline@0.6` | `vulnminer_baseline@0.7` | `vulnminer_baseline@0.8` | `cand_A_indicadores@0.5` | `cand_A_indicadores@0.6` | `cand_A_indicadores@0.7` | `cand_A_indicadores@0.8` | `cand_B_literales3@0.5` | `cand_B_literales3@0.6` | `cand_B_literales3@0.7` | `cand_B_literales3@0.8` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| demo-01 | orders/app.py | 15-15 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| demo-02 | files/app.py | 17-17 | A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✘ | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 |
| demo-03 | files/app.py | 23-23 | A01:2025, API7:2023 | ✔ A01:2025,API7:2023 | ✔ A01:2025,API7:2023 | ✘ | ✘ | ✔ A01:2025,API7:2023 | ✔ A01:2025,API7:2023 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025,API7:2023 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 |
| demo-04 | auth/app.js | 13-13 | A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 |
| demo-05 | auth/app.js | 18-18 | A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 |
| demo-06 | auth/app.js | 32-32 | A07:2025, API2:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ API2:2023,API4:2023 | ✘ | ✘ | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 |
| demo-07 | catalog/app.js | 9-9 | A02:2025, API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025 | ✔ A02:2025,API4:2023,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✘ | ✘ | ✘ | ✘ |
| demo-08 | catalog/app.js | 13-13 | API4:2023 | ✔ A05:2025,API4:2023 | ✘ | ✘ | ✘ | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 |
| demo-09 | docker-compose.yml | 9-11 | A02:2025, API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 |
| demo-10 | users/app.js | 4-7 | A01:2025 | ≠ A05:2025 | ✘ | ✘ | ✘ | ≠ API4:2023 | ≠ API4:2023 | ≠ API4:2023 | ✘ | ≠ API4:2023 | ≠ API4:2023 | ≠ API4:2023 | ✘ |
| demo-11 | files/Dockerfile | 1-7 | A02:2025, API8:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| demo-12 | auth/app.js | 9-9 | A07:2025, API2:2023 | ✘ | ✘ | ✘ | ✘ | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 |

## Código limpio (casi todo hallazgo es un falso positivo)

| Corpus | Modelo | Líneas | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Bloqueantes por 1000 líneas |
|---|---|---:|---:|---:|---:|---:|---:|
| joblib | `vulnminer_baseline@0.5` | 9455 | 162 | 17.13 | 64.8 % | 57 | 6.03 |
| joblib | `vulnminer_baseline@0.6` | 9455 | 90 | 9.52 | 83.3 % | 15 | 1.59 |
| joblib | `vulnminer_baseline@0.7` | 9455 | 35 | 3.7 | 97.1 % | 1 | 0.11 |
| joblib | `vulnminer_baseline@0.8` | 9455 | 7 | 0.74 | 85.7 % | 1 | 0.11 |
| joblib | `cand_A_indicadores@0.5` | 9455 | 158 | 16.71 | 53.8 % | 73 | 7.72 |
| joblib | `cand_A_indicadores@0.6` | 9455 | 100 | 10.58 | 69.0 % | 31 | 3.28 |
| joblib | `cand_A_indicadores@0.7` | 9455 | 55 | 5.82 | 92.7 % | 4 | 0.42 |
| joblib | `cand_A_indicadores@0.8` | 9455 | 12 | 1.27 | 91.7 % | 1 | 0.11 |
| joblib | `cand_B_literales3@0.5` | 9455 | 221 | 23.37 | 48.4 % | 114 | 12.06 |
| joblib | `cand_B_literales3@0.6` | 9455 | 148 | 15.65 | 56.8 % | 64 | 6.77 |
| joblib | `cand_B_literales3@0.7` | 9455 | 92 | 9.73 | 79.3 % | 19 | 2.01 |
| joblib | `cand_B_literales3@0.8` | 9455 | 42 | 4.44 | 92.9 % | 3 | 0.32 |
| vulnminer | `vulnminer_baseline@0.5` | 1556 | 9 | 5.78 | 88.9 % | 1 | 0.64 |
| vulnminer | `vulnminer_baseline@0.6` | 1556 | 2 | 1.29 | 50.0 % | 1 | 0.64 |
| vulnminer | `vulnminer_baseline@0.7` | 1556 | 1 | 0.64 | 100.0 % | 0 | 0.0 |
| vulnminer | `vulnminer_baseline@0.8` | 1556 | 0 | 0.0 | 0.0 % | 0 | 0.0 |
| vulnminer | `cand_A_indicadores@0.5` | 1556 | 9 | 5.78 | 66.7 % | 3 | 1.93 |
| vulnminer | `cand_A_indicadores@0.6` | 1556 | 3 | 1.93 | 0.0 % | 3 | 1.93 |
| vulnminer | `cand_A_indicadores@0.7` | 1556 | 3 | 1.93 | 33.3 % | 2 | 1.29 |
| vulnminer | `cand_A_indicadores@0.8` | 1556 | 1 | 0.64 | 0.0 % | 1 | 0.64 |
| vulnminer | `cand_B_literales3@0.5` | 1556 | 12 | 7.71 | 50.0 % | 4 | 2.57 |
| vulnminer | `cand_B_literales3@0.6` | 1556 | 9 | 5.78 | 77.8 % | 2 | 1.29 |
| vulnminer | `cand_B_literales3@0.7` | 1556 | 3 | 1.93 | 33.3 % | 2 | 1.29 |
| vulnminer | `cand_B_literales3@0.8` | 1556 | 2 | 1.29 | 50.0 % | 1 | 0.64 |
