# Valeurs de référence pour vérifier les mesures DAX

Calculées par `verification_mesures.py` avec les mêmes définitions que `mesures_dax.md`. Dans Power BI, filtrez la même entreprise et la même période (segment `periode`) : vous devez retrouver ces valeurs aux arrondis près. Un écart signale une erreur de relation, de filtre ou de formule.

## Toute la période (01/01/2015 - 26/10/2026)

| Ticker | Rendement période | Rendement annualisé | Volatilité annualisée | Drawdown max | Ratio rendement/vol | Bêta STOXX 50 | Corrélation Brent | Bêta Brent | Corr. mensuelle gaz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TTE.PA | 291.2 % | 12.2 % | 26.7 % | -58.7 % | 0.46 | 0.88 | 0.42 | 0.23 | 0.04 |
| ENGI.PA | 153.1 % | 8.2 % | 23.6 % | -47.7 % | 0.35 | 0.76 | 0.12 | 0.06 | -0.02 |
| ENI.MI | 284.6 % | 12.1 % | 27.2 % | -59.8 % | 0.44 | 0.89 | 0.46 | 0.25 | 0.03 |
| REP.MC | 290.6 % | 12.2 % | 31.4 % | -64.8 % | 0.39 | 0.85 | 0.45 | 0.28 | 0.03 |
| GALP.LS | 286.0 % | 12.1 % | 31.5 % | -57.8 % | 0.38 | 0.70 | 0.42 | 0.26 | 0.09 |
| ^STOXX50E | 102.3 % | 6.1 % | 18.7 % | -38.3 % | 0.33 | 1.00 | 0.16 | 0.06 | -0.04 |

## Pré-Covid (01/01/2015 - 19/02/2020)

| Ticker | Rendement période | Rendement annualisé | Volatilité annualisée | Drawdown max | Ratio rendement/vol | Bêta STOXX 50 | Corrélation Brent | Bêta Brent | Corr. mensuelle gaz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TTE.PA | 38.5 % | 6.6 % | 21.7 % | -25.8 % | 0.30 | 0.95 | 0.56 | 0.34 | 0.15 |
| ENGI.PA | 17.2 % | 3.1 % | 21.6 % | -37.6 % | 0.15 | 0.87 | 0.22 | 0.13 | -0.26 |
| ENI.MI | 18.4 % | 3.3 % | 23.3 % | -33.3 % | 0.14 | 1.03 | 0.55 | 0.35 | 0.05 |
| REP.MC | 7.5 % | 1.4 % | 26.9 % | -53.4 % | 0.05 | 1.06 | 0.55 | 0.41 | 0.08 |
| GALP.LS | 108.8 % | 15.4 % | 26.4 % | -29.3 % | 0.58 | 0.79 | 0.53 | 0.39 | 0.12 |
| ^STOXX50E | 27.9 % | 4.9 % | 17.0 % | -30.0 % | 0.29 | 1.00 | 0.35 | 0.17 | 0.02 |

## Covid (20/02/2020 - 30/06/2021)

| Ticker | Rendement période | Rendement annualisé | Volatilité annualisée | Drawdown max | Ratio rendement/vol | Bêta STOXX 50 | Corrélation Brent | Bêta Brent | Corr. mensuelle gaz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TTE.PA | -4.3 % | -3.1 % | 46.0 % | -51.3 % | -0.07 | 1.30 | 0.36 | 0.17 | 0.05 |
| ENGI.PA | -26.9 % | -20.6 % | 36.0 % | -47.6 % | -0.57 | 0.98 | 0.20 | 0.07 | 0.35 |
| ENI.MI | -12.7 % | -9.5 % | 46.0 % | -51.2 % | -0.21 | 1.32 | 0.40 | 0.19 | 0.00 |
| REP.MC | -5.9 % | -4.4 % | 52.9 % | -54.9 % | -0.08 | 1.33 | 0.37 | 0.20 | -0.05 |
| GALP.LS | -32.5 % | -25.1 % | 45.6 % | -51.4 % | -0.55 | 1.10 | 0.36 | 0.17 | -0.09 |
| ^STOXX50E | 6.3 % | 4.6 % | 28.5 % | -37.6 % | 0.16 | 1.00 | 0.32 | 0.09 | 0.09 |

## Crise énergétique (01/07/2021 - 30/04/2023)

| Ticker | Rendement période | Rendement annualisé | Volatilité annualisée | Drawdown max | Ratio rendement/vol | Bêta STOXX 50 | Corrélation Brent | Bêta Brent | Corr. mensuelle gaz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TTE.PA | 67.9 % | 32.8 % | 29.1 % | -17.4 % | 1.13 | 0.68 | 0.36 | 0.25 | -0.21 |
| ENGI.PA | 46.4 % | 23.2 % | 26.6 % | -30.7 % | 0.87 | 0.74 | -0.11 | -0.07 | -0.08 |
| ENI.MI | 48.9 % | 24.4 % | 27.5 % | -26.2 % | 0.89 | 0.66 | 0.36 | 0.24 | -0.13 |
| REP.MC | 38.0 % | 19.3 % | 31.4 % | -28.0 % | 0.61 | 0.49 | 0.46 | 0.35 | -0.22 |
| GALP.LS | 25.9 % | 13.5 % | 34.5 % | -26.2 % | 0.39 | 0.46 | 0.47 | 0.39 | 0.05 |
| ^STOXX50E | 6.9 % | 3.7 % | 20.5 % | -25.5 % | 0.18 | 1.00 | -0.05 | -0.03 | -0.10 |

## Post-crise (01/05/2023 - 26/10/2026)

| Ticker | Rendement période | Rendement annualisé | Volatilité annualisée | Drawdown max | Ratio rendement/vol | Bêta STOXX 50 | Corrélation Brent | Bêta Brent | Corr. mensuelle gaz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TTE.PA | 83.4 % | 19.0 % | 21.4 % | -26.7 % | 0.89 | 0.31 | 0.45 | 0.21 | 0.40 |
| ENGI.PA | 102.9 % | 22.5 % | 18.1 % | -19.9 % | 1.24 | 0.27 | 0.01 | 0.00 | -0.15 |
| ENI.MI | 156.9 % | 31.1 % | 22.0 % | -23.5 % | 1.41 | 0.23 | 0.52 | 0.26 | 0.46 |
| REP.MC | 190.3 % | 35.7 % | 25.7 % | -36.2 % | 1.39 | 0.11 | 0.50 | 0.29 | 0.52 |
| GALP.LS | 117.9 % | 25.0 % | 29.8 % | -39.7 % | 0.84 | 0.18 | 0.38 | 0.25 | 0.41 |
| ^STOXX50E | 42.4 % | 10.7 % | 14.8 % | -16.6 % | 0.72 | 1.00 | -0.22 | -0.07 | -0.25 |

## Corrélation glissante 3 mois avec le Brent (€), quelques dates

| Date | TTE.PA | ENGI.PA | ENI.MI | REP.MC | GALP.LS | ^STOXX50E |
| --- | --- | --- | --- | --- | --- | --- |
| 31/12/2019 | 0.65 | 0.24 | 0.70 | 0.47 | 0.44 | 0.60 |
| 30/04/2020 | 0.34 | 0.21 | 0.39 | 0.36 | 0.38 | 0.34 |
| 31/03/2022 | 0.06 | -0.50 | 0.21 | 0.40 | 0.50 | -0.51 |
| 30/09/2022 | 0.50 | 0.05 | 0.43 | 0.55 | 0.57 | 0.13 |
| 30/06/2025 | 0.47 | -0.16 | 0.42 | 0.43 | 0.39 | 0.03 |

Lecture des unités : rendements, volatilité et drawdown en %, les autres indicateurs sans unité. Le STOXX 50 a un bêta de 1 par construction.
