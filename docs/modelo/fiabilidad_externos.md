# Banco de fiabilidad del escáner

Generado por `python scripts/banco_fiabilidad.py`. Usa la CLI tal cual; no entrena ni modifica `models/`.

> **Esta es la corrida anterior a la exclusión ampliada de librerías de terceros (8-dic-2026)**; la vigente es `fiabilidad_hallazgos.json`
> (mismas detecciones; cambian las líneas de NodeGoat y PyGoat). Ver `fiabilidad_a_b.md`.
>
> **Nota (7-dic-2026):** `express` está en el entrenamiento (40 fragmentos de la fuente `libreria`, en `train`), así que sus filas
> **no valen como código limpio independiente**. Se dejan por transparencia. Ver `fiabilidad_a_b.md` y `scripts/comprobar_independencia.py`.

- **Detectada**: un hallazgo cubre la vulnerabilidad conocida con una categoría aceptable (`data/fiabilidad/verdad_conocida.json`).
- **Bloqueante**: severidad alta y estado «potencial» (política D2 del integrador).
- **Hallazgos sin verdad**: no coinciden con ninguna vulnerabilidad documentada; pueden ser falsos positivos o vulnerabilidades no documentadas.

## Vulnerabilidades conocidas

| Proyecto | Modelo | Detectadas | Otra categoría | No detectadas | Recall | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Sin verdad |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| crapi | `vulnminer_baseline@0.5` | 0/11 | 0 | 11 | 0.00 | 206 | 14.56 | 61.7 % | 73 | 206 |
| crapi | `vulnminer_baseline@0.6` | 0/11 | 0 | 11 | 0.00 | 122 | 8.62 | 55.7 % | 48 | 122 |
| crapi | `vulnminer_baseline@0.7` | 0/11 | 0 | 11 | 0.00 | 73 | 5.16 | 50.7 % | 31 | 73 |
| crapi | `vulnminer_baseline@0.8` | 0/11 | 0 | 11 | 0.00 | 44 | 3.11 | 59.1 % | 16 | 44 |
| crapi | `cand_A_indicadores@0.5` | 1/11 | 2 | 8 | 0.09 | 180 | 12.72 | 61.1 % | 63 | 178 |
| crapi | `cand_A_indicadores@0.6` | 1/11 | 2 | 8 | 0.09 | 112 | 7.91 | 51.8 % | 47 | 110 |
| crapi | `cand_A_indicadores@0.7` | 1/11 | 2 | 8 | 0.09 | 81 | 5.72 | 56.8 % | 28 | 79 |
| crapi | `cand_A_indicadores@0.8` | 1/11 | 2 | 8 | 0.09 | 46 | 3.25 | 39.1 % | 22 | 44 |
| demo_microservices | `vulnminer_baseline@0.5` | 9/12 | 1 | 2 | 0.75 | 16 | 164.95 | 12.5 % | 9 | 6 |
| demo_microservices | `vulnminer_baseline@0.6` | 8/12 | 0 | 4 | 0.67 | 13 | 134.02 | 7.7 % | 7 | 5 |
| demo_microservices | `vulnminer_baseline@0.7` | 6/12 | 0 | 6 | 0.50 | 11 | 113.4 | 36.4 % | 5 | 5 |
| demo_microservices | `vulnminer_baseline@0.8` | 5/12 | 0 | 7 | 0.42 | 7 | 72.16 | 28.6 % | 3 | 2 |
| demo_microservices | `cand_A_indicadores@0.5` | 10/12 | 1 | 1 | 0.83 | 19 | 195.88 | 21.1 % | 8 | 8 |
| demo_microservices | `cand_A_indicadores@0.6` | 10/12 | 1 | 1 | 0.83 | 19 | 195.88 | 21.1 % | 8 | 8 |
| demo_microservices | `cand_A_indicadores@0.7` | 10/12 | 1 | 1 | 0.83 | 19 | 195.88 | 26.3 % | 7 | 8 |
| demo_microservices | `cand_A_indicadores@0.8` | 10/12 | 0 | 2 | 0.83 | 16 | 164.95 | 18.8 % | 7 | 6 |
| dvna | `vulnminer_baseline@0.5` | 5/10 | 3 | 2 | 0.50 | 24 | 34.38 | 70.8 % | 6 | 16 |
| dvna | `vulnminer_baseline@0.6` | 2/10 | 0 | 8 | 0.20 | 13 | 18.62 | 69.2 % | 4 | 11 |
| dvna | `vulnminer_baseline@0.7` | 2/10 | 0 | 8 | 0.20 | 8 | 11.46 | 75.0 % | 2 | 6 |
| dvna | `vulnminer_baseline@0.8` | 2/10 | 0 | 8 | 0.20 | 2 | 2.87 | 0.0 % | 2 | 0 |
| dvna | `cand_A_indicadores@0.5` | 3/10 | 2 | 5 | 0.30 | 18 | 25.79 | 50.0 % | 7 | 13 |
| dvna | `cand_A_indicadores@0.6` | 3/10 | 2 | 5 | 0.30 | 17 | 24.36 | 58.8 % | 5 | 12 |
| dvna | `cand_A_indicadores@0.7` | 3/10 | 2 | 5 | 0.30 | 14 | 20.06 | 57.1 % | 4 | 9 |
| dvna | `cand_A_indicadores@0.8` | 3/10 | 1 | 6 | 0.30 | 9 | 12.89 | 44.4 % | 4 | 5 |
| nodegoat | `vulnminer_baseline@0.5` | 0/11 | 2 | 9 | 0.00 | 19 | 13.53 | 52.6 % | 9 | 17 |
| nodegoat | `vulnminer_baseline@0.6` | 0/11 | 0 | 11 | 0.00 | 11 | 7.83 | 45.5 % | 6 | 11 |
| nodegoat | `vulnminer_baseline@0.7` | 0/11 | 0 | 11 | 0.00 | 7 | 4.99 | 28.6 % | 5 | 7 |
| nodegoat | `vulnminer_baseline@0.8` | 0/11 | 0 | 11 | 0.00 | 4 | 2.85 | 25.0 % | 3 | 4 |
| nodegoat | `cand_A_indicadores@0.5` | 3/11 | 3 | 5 | 0.27 | 24 | 17.09 | 50.0 % | 12 | 18 |
| nodegoat | `cand_A_indicadores@0.6` | 3/11 | 2 | 6 | 0.27 | 18 | 12.82 | 33.3 % | 12 | 13 |
| nodegoat | `cand_A_indicadores@0.7` | 2/11 | 1 | 8 | 0.18 | 14 | 9.97 | 28.6 % | 10 | 11 |
| nodegoat | `cand_A_indicadores@0.8` | 1/11 | 1 | 9 | 0.09 | 12 | 8.55 | 25.0 % | 9 | 10 |
| pygoat | `vulnminer_baseline@0.5` | 10/15 | 3 | 2 | 0.67 | 171 | 54.7 | 50.3 % | 58 | 158 |
| pygoat | `vulnminer_baseline@0.6` | 8/15 | 1 | 6 | 0.53 | 115 | 36.79 | 53.0 % | 27 | 106 |
| pygoat | `vulnminer_baseline@0.7` | 6/15 | 0 | 9 | 0.40 | 67 | 21.43 | 52.2 % | 6 | 61 |
| pygoat | `vulnminer_baseline@0.8` | 3/15 | 0 | 12 | 0.20 | 51 | 16.31 | 51.0 % | 4 | 48 |
| pygoat | `cand_A_indicadores@0.5` | 9/15 | 4 | 2 | 0.60 | 178 | 56.94 | 57.3 % | 44 | 165 |
| pygoat | `cand_A_indicadores@0.6` | 9/15 | 4 | 2 | 0.60 | 130 | 41.59 | 51.5 % | 32 | 117 |
| pygoat | `cand_A_indicadores@0.7` | 9/15 | 3 | 3 | 0.60 | 98 | 31.35 | 41.8 % | 28 | 86 |
| pygoat | `cand_A_indicadores@0.8` | 8/15 | 2 | 5 | 0.53 | 76 | 24.31 | 35.5 % | 25 | 66 |

### Detalle · crapi

| Id | Archivo | Líneas | Esperadas | `vulnminer_baseline@0.5` | `vulnminer_baseline@0.6` | `vulnminer_baseline@0.7` | `vulnminer_baseline@0.8` | `cand_A_indicadores@0.5` | `cand_A_indicadores@0.6` | `cand_A_indicadores@0.7` | `cand_A_indicadores@0.8` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| crapi-01 | services/identity/src/main/java/com/crapi/controller/VehicleController.java | 121-123 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-02 | services/workshop/crapi/mechanic/views.py | 235-243 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-03 | services/identity/src/main/java/com/crapi/controller/AuthController.java | 126-134 | A07:2025, API2:2023, API4:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-04 | services/workshop/crapi/merchant/views.py | 69-82 | API4:2023 | ✘ | ✘ | ✘ | ✘ | ≠ A07:2025 | ≠ A07:2025 | ≠ A07:2025 | ≠ A07:2025 |
| crapi-05 | services/workshop/crapi/merchant/views.py | 84-92 | A01:2025, API7:2023 | ✘ | ✘ | ✘ | ✘ | ≠ A07:2025 | ≠ A07:2025 | ≠ A07:2025 | ≠ A07:2025 |
| crapi-06 | services/workshop/crapi/shop/views.py | 386-394 | A05:2025 | ✘ | ✘ | ✘ | ✘ | ✔ A05:2025,A07:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| crapi-07 | services/identity/src/main/java/com/crapi/controller/ProfileController.java | 129-137 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-08 | services/identity/src/main/java/com/crapi/config/JwtProvider.java | 177-183 | A07:2025, API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-09 | services/identity/src/main/java/com/crapi/config/JwtProvider.java | 157-162 | A07:2025, API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-10 | services/identity/src/main/java/com/crapi/config/JwtProvider.java | 129-148 | A07:2025, API2:2023, API7:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| crapi-11 | services/identity/src/main/java/com/crapi/config/WebSecurityConfig.java | 85-86 | A07:2025, API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |

### Detalle · demo_microservices

| Id | Archivo | Líneas | Esperadas | `vulnminer_baseline@0.5` | `vulnminer_baseline@0.6` | `vulnminer_baseline@0.7` | `vulnminer_baseline@0.8` | `cand_A_indicadores@0.5` | `cand_A_indicadores@0.6` | `cand_A_indicadores@0.7` | `cand_A_indicadores@0.8` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| demo-01 | orders/app.py | 15-15 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| demo-02 | files/app.py | 17-17 | A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✘ | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 |
| demo-03 | files/app.py | 23-23 | A01:2025, API7:2023 | ✔ A01:2025,API7:2023 | ✔ A01:2025,API7:2023 | ✘ | ✘ | ✔ A01:2025,API7:2023 | ✔ A01:2025,API7:2023 | ✔ A01:2025 | ✔ A01:2025 |
| demo-04 | auth/app.js | 13-13 | A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 |
| demo-05 | auth/app.js | 18-18 | A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 |
| demo-06 | auth/app.js | 32-32 | A07:2025, API2:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ API2:2023,API4:2023 | ✘ | ✘ | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API4:2023 |
| demo-07 | catalog/app.js | 9-9 | A02:2025, API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025 | ✔ A02:2025,API4:2023,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 |
| demo-08 | catalog/app.js | 13-13 | API4:2023 | ✔ A05:2025,API4:2023 | ✘ | ✘ | ✘ | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 | ✔ API4:2023 |
| demo-09 | docker-compose.yml | 9-11 | A02:2025, API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 |
| demo-10 | users/app.js | 4-7 | A01:2025 | ≠ A05:2025 | ✘ | ✘ | ✘ | ≠ API4:2023 | ≠ API4:2023 | ≠ API4:2023 | ✘ |
| demo-11 | files/Dockerfile | 1-7 | A02:2025, API8:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| demo-12 | auth/app.js | 9-9 | A07:2025, API2:2023 | ✘ | ✘ | ✘ | ✘ | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 |

### Detalle · dvna

| Id | Archivo | Líneas | Esperadas | `vulnminer_baseline@0.5` | `vulnminer_baseline@0.6` | `vulnminer_baseline@0.7` | `vulnminer_baseline@0.8` | `cand_A_indicadores@0.5` | `cand_A_indicadores@0.6` | `cand_A_indicadores@0.7` | `cand_A_indicadores@0.8` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dvna-01 | core/appHandler.js | 10-11 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| dvna-02 | core/appHandler.js | 38-40 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| dvna-03 | core/authHandler.js | 49-49 | A04:2025, A07:2025, API2:2023 | ✔ API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| dvna-04 | core/authHandler.js | 78-78 | A04:2025, A07:2025, API2:2023 | ✔ API2:2023 | ✘ | ✘ | ✘ | ≠ A01:2025 | ≠ A01:2025 | ≠ A01:2025 | ✘ |
| dvna-05 | server.js | 23-25 | A07:2025, API2:2023 | ✔ API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| dvna-06 | core/appHandler.js | 234-236 | A02:2025, API8:2023 | ≠ A05:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| dvna-07 | routes/app.js | 42-42 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| dvna-08 | core/appHandler.js | 144-154 | A01:2025 | ≠ API2:2023 | ✘ | ✘ | ✘ | ≠ A07:2025,API2:2023 | ≠ A07:2025,API2:2023 | ≠ A07:2025,API2:2023 | ≠ A07:2025 |
| dvna-09 | core/appHandler.js | 196-198 | A05:2025 | ✘ | ✘ | ✘ | ✘ | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| dvna-10 | core/appHandler.js | 187-188 | A01:2025 | ≠ A05:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |

### Detalle · nodegoat

| Id | Archivo | Líneas | Esperadas | `vulnminer_baseline@0.5` | `vulnminer_baseline@0.6` | `vulnminer_baseline@0.7` | `vulnminer_baseline@0.8` | `cand_A_indicadores@0.5` | `cand_A_indicadores@0.6` | `cand_A_indicadores@0.7` | `cand_A_indicadores@0.8` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ng-01 | app/routes/contributions.js | 32-34 | A05:2025 | ✘ | ✘ | ✘ | ✘ | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| ng-02 | app/data/allocations-dao.js | 77-79 | A05:2025 | ✘ | ✘ | ✘ | ✘ | ✔ A05:2025 | ✔ A05:2025 | ✘ | ✘ |
| ng-03 | app/routes/session.js | 115-117 | A07:2025, API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| ng-04 | server.js | 78-86 | A02:2025, API8:2023 | ✘ | ✘ | ✘ | ✘ | ≠ API4:2023 | ≠ API4:2023 | ✘ | ✘ |
| ng-05 | app/routes/index.js | 55-56 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ≠ API4:2023 | ✘ | ✘ | ✘ |
| ng-06 | app/routes/allocations.js | 16-23 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| ng-07 | app/routes/index.js | 71-72 | A01:2025 | ✘ | ✘ | ✘ | ✘ | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✘ |
| ng-08 | app/routes/research.js | 15-16 | A01:2025, API7:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| ng-09 | app/routes/profile.js | 59-61 | API4:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| ng-10 | app/data/profile-dao.js | 61-66 | A04:2025 | ≠ A05:2025 | ✘ | ✘ | ✘ | ≠ A05:2025,A07:2025 | ≠ A05:2025 | ≠ A05:2025 | ≠ A05:2025 |
| ng-11 | server.js | 144-147 | A04:2025 | ≠ A05:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |

### Detalle · pygoat

| Id | Archivo | Líneas | Esperadas | `vulnminer_baseline@0.5` | `vulnminer_baseline@0.6` | `vulnminer_baseline@0.7` | `vulnminer_baseline@0.8` | `cand_A_indicadores@0.5` | `cand_A_indicadores@0.6` | `cand_A_indicadores@0.7` | `cand_A_indicadores@0.8` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pg-01 | dockerized_labs/sql_injection_lab/app.py | 50-57 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✘ | ✘ | ✔ A05:2025,A07:2025,API2:2023 | ✔ A05:2025,A07:2025,API2:2023 | ✔ A05:2025,A07:2025,API2:2023 | ✔ A05:2025,A07:2025,API2:2023 |
| pg-02 | dockerized_labs/command_injection_lab/app.py | 23-31 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✘ | ✘ | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| pg-03 | dockerized_labs/command_injection_lab/app.py | 48-49 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 |
| pg-04 | dockerized_labs/ssrf_lab/app.py | 21-23 | A01:2025, API7:2023 | ✔ A01:2025 | ✔ A01:2025 | ✔ A01:2025 | ✘ | ✔ A01:2025,API4:2023 | ✔ A01:2025,API4:2023 | ✔ A01:2025 | ✔ A01:2025 |
| pg-05 | dockerized_labs/ssrf_lab/app.py | 36-37 | A01:2025, API7:2023 | ✔ A01:2025 | ✘ | ✘ | ✘ | ✔ A01:2025,API4:2023,API7:2023 | ✔ A01:2025,API4:2023,API7:2023 | ✔ A01:2025 | ✘ |
| pg-06 | dockerized_labs/xxe_lab/app.py | 57-61 | A02:2025, API8:2023 | ≠ A05:2025 | ✘ | ✘ | ✘ | ≠ A05:2025,API4:2023 | ≠ A05:2025,API4:2023 | ≠ API4:2023 | ≠ API4:2023 |
| pg-07 | dockerized_labs/crypto_failure_lab/app.py | 25-25 | A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 | ✘ | ✔ A04:2025,API4:2023 | ✔ A04:2025 | ✔ A04:2025 | ✔ A04:2025 |
| pg-08 | dockerized_labs/crypto_failure_lab/app.py | 38-38 | A04:2025 | ≠ A07:2025,API2:2023 | ≠ API2:2023 | ✘ | ✘ | ≠ API4:2023 | ≠ API4:2023 | ≠ API4:2023 | ≠ API4:2023 |
| pg-09 | dockerized_labs/broken_access_lab/main.py | 35-41 | A01:2025 | ≠ API2:2023 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| pg-10 | dockerized_labs/sec_misconfig/app.py | 8-8 | A02:2025, API8:2023 | ✘ | ✘ | ✘ | ✘ | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 | ✔ A02:2025,API8:2023 |
| pg-11 | dockerized_labs/sec_misconfig/app.py | 97-99 | A04:2025, A07:2025, API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 |
| pg-12 | dockerized_labs/sec_misconfig/app.py | 115-117 | A04:2025, A07:2025, API2:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023,API4:2023 | ✔ A07:2025,API2:2023 |
| pg-13 | dockerized_labs/xss_lab/app.py | 54-55 | A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✔ A05:2025 | ✘ | ≠ API4:2023 | ≠ API4:2023 | ✘ | ✘ |
| pg-14 | dockerized_labs/xss_lab/app.py | 63-66 | A05:2025 | ✔ A05:2025 | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| pg-15 | dockerized_labs/xss_lab/app.py | 75-78 | A05:2025 | ✘ | ✘ | ✘ | ✘ | ≠ API4:2023 | ≠ API4:2023 | ≠ API4:2023 | ✘ |

## Código limpio (casi todo hallazgo es un falso positivo)

| Corpus | Modelo | Líneas | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Bloqueantes por 1000 líneas |
|---|---|---:|---:|---:|---:|---:|---:|
| express | `vulnminer_baseline@0.5` | 2369 | 134 | 56.56 | 47.0 % | 70 | 29.55 |
| express | `vulnminer_baseline@0.6` | 2369 | 99 | 41.79 | 40.4 % | 59 | 24.91 |
| express | `vulnminer_baseline@0.7` | 2369 | 78 | 32.93 | 43.6 % | 44 | 18.57 |
| express | `vulnminer_baseline@0.8` | 2369 | 56 | 23.64 | 51.8 % | 27 | 11.4 |
| express | `cand_A_indicadores@0.5` | 2369 | 81 | 34.19 | 43.2 % | 37 | 15.62 |
| express | `cand_A_indicadores@0.6` | 2369 | 64 | 27.02 | 37.5 % | 33 | 13.93 |
| express | `cand_A_indicadores@0.7` | 2369 | 55 | 23.22 | 49.1 % | 21 | 8.86 |
| express | `cand_A_indicadores@0.8` | 2369 | 39 | 16.46 | 79.5 % | 3 | 1.27 |
| flask | `vulnminer_baseline@0.5` | 6691 | 84 | 12.55 | 76.2 % | 19 | 2.84 |
| flask | `vulnminer_baseline@0.6` | 6691 | 43 | 6.43 | 88.4 % | 4 | 0.6 |
| flask | `vulnminer_baseline@0.7` | 6691 | 16 | 2.39 | 100.0 % | 0 | 0.0 |
| flask | `vulnminer_baseline@0.8` | 6691 | 2 | 0.3 | 100.0 % | 0 | 0.0 |
| flask | `cand_A_indicadores@0.5` | 6691 | 98 | 14.65 | 66.3 % | 30 | 4.48 |
| flask | `cand_A_indicadores@0.6` | 6691 | 59 | 8.82 | 66.1 % | 17 | 2.54 |
| flask | `cand_A_indicadores@0.7` | 6691 | 36 | 5.38 | 66.7 % | 9 | 1.35 |
| flask | `cand_A_indicadores@0.8` | 6691 | 20 | 2.99 | 70.0 % | 5 | 0.75 |
| joblib | `vulnminer_baseline@0.5` | 9455 | 162 | 17.13 | 64.8 % | 57 | 6.03 |
| joblib | `vulnminer_baseline@0.6` | 9455 | 90 | 9.52 | 83.3 % | 15 | 1.59 |
| joblib | `vulnminer_baseline@0.7` | 9455 | 35 | 3.7 | 97.1 % | 1 | 0.11 |
| joblib | `vulnminer_baseline@0.8` | 9455 | 7 | 0.74 | 85.7 % | 1 | 0.11 |
| joblib | `cand_A_indicadores@0.5` | 9455 | 158 | 16.71 | 53.8 % | 73 | 7.72 |
| joblib | `cand_A_indicadores@0.6` | 9455 | 100 | 10.58 | 69.0 % | 31 | 3.28 |
| joblib | `cand_A_indicadores@0.7` | 9455 | 55 | 5.82 | 92.7 % | 4 | 0.42 |
| joblib | `cand_A_indicadores@0.8` | 9455 | 12 | 1.27 | 91.7 % | 1 | 0.11 |
