# Contrôle qualité des données

Généré automatiquement par `nettoyage.py` le 27/10/2026. Données brutes téléchargées le 27/10/2026 (`data/raw/manifeste.json`).

## 1. Tables produites (data/clean/)

| Table | Lignes | Colonnes | Date min | Date max | Cellules vides |
| --- | --- | --- | --- | --- | --- |
| dim_date | 4383 | 13 | 01/01/2015 | 31/12/2026 | 0 |
| dim_entreprise | 6 | 7 | - | - | 0 |
| fact_cours | 18155 | 7 | 02/01/2015 | 26/10/2026 | 252 |
| fact_matieres_premieres | 3026 | 10 | 02/01/2015 | 26/10/2026 | 399 |

- Calendrier de séances retenu : **3026 séances** du 02/01/2015 au 26/10/2026.
- Dernière séance commune complète : 26/10/2026. Les lignes postérieures (dont le cours intraday du 27/10/2026) sont écartées.
- `dim_date` couvre tous les jours calendaires jusqu'au 31/12 de la dernière année (exigé par Power BI pour une table de dates continue).

### Valeurs vides par colonne

- **fact_cours** : `volume` : 84, `rendement_jour` : 168
- **fact_matieres_premieres** : `brent_usd` : 4, `brent_eur` : 4, `usd_par_eur` : 1, `gaz_usd_mmbtu` : 18, `gaz_eur_mmbtu` : 18, `rendement_brent_usd` : 82, `rendement_brent_eur` : 272

Les rendements vides sont **volontaires** (jour reporté, lendemain d'un report, première séance) : les mesures DAX les ignorent. Les cours du Brent et du gaz sont vides après leur dernière publication (pas d'extrapolation).

## 2. Cours Yahoo Finance

| Ticker | Devise | Lignes brutes | Clôtures vides (brut) | Volume = 0 (brut) | Séances reportées | Rendements vides | Lignes finales | Date min | Date max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TTE.PA | EUR | 3026 | 0 | 3 | 1 | 3 | 3026 | 02/01/2015 | 26/10/2026 |
| ENGI.PA | EUR | 3026 | 0 | 2 | 1 | 3 | 3026 | 02/01/2015 | 26/10/2026 |
| ENI.MI | EUR | 3005 | 0 | 1 | 22 | 44 | 3026 | 02/01/2015 | 26/10/2026 |
| REP.MC | EUR | 3024 | 0 | 1 | 3 | 7 | 3026 | 02/01/2015 | 26/10/2026 |
| GALP.LS | EUR | 3025 | 0 | 1 | 1 | 3 | 3026 | 02/01/2015 | 26/10/2026 |
| ^STOXX50E | EUR | 2970 | 0 | 15 | 56 | 109 | 3025 | 05/01/2015 | 26/10/2026 |

**Devise** : les 6 séries sont déclarées en EUR par Yahoo Finance (champ `currency`) ; le script d'acquisition s'arrête si ce n'est pas le cas.

### Séances absentes chez Yahoo (valeur reportée de la veille)

- **TTE.PA** (1) : 31/12/2015
- **ENGI.PA** (1) : 31/12/2015
- **ENI.MI** (22) : 24/12/2015, 15/08/2016, 15/08/2017, 15/08/2018, 24/12/2018, 31/12/2018, 15/08/2019, 24/12/2019, 25/12/2019, 31/12/2019, 24/12/2020, 31/12/2020, 24/12/2021, 31/12/2021, 15/08/2022, 15/08/2023, 15/08/2024, 24/12/2024, 31/12/2024, 15/08/2025, 24/12/2025, 31/12/2025
- **REP.MC** (3) : 20/09/2018, 24/12/2021, 31/12/2021
- **GALP.LS** (1) : 25/12/2019
- **^STOXX50E** (57) : 02/01/2015, 06/01/2015, 14/05/2015, 25/05/2015, 24/12/2015, 31/12/2015, 05/05/2016, 16/05/2016, 01/08/2016, 02/01/2017, 25/05/2017, 05/06/2017, 01/08/2017, 02/01/2018, 10/05/2018, 21/05/2018, 01/08/2018, 24/12/2018, 31/12/2018, 02/01/2019, 30/05/2019, 10/06/2019, 01/08/2019, 24/12/2019, 25/12/2019, 31/12/2019, 02/01/2020, 21/05/2020, 01/06/2020, 24/12/2020, 31/12/2020, 13/05/2021, 24/05/2021, 24/12/2021, 31/12/2021, 26/05/2022, 06/06/2022, 01/08/2022, 02/01/2023, 18/05/2023, 29/05/2023, 01/08/2023, 02/01/2024, 09/05/2024, 20/05/2024, 01/08/2024, 24/12/2024, 31/12/2024, 02/01/2025, 29/05/2025, 09/06/2025, 01/08/2025, 24/12/2025, 31/12/2025, 02/01/2026, 14/05/2026, 25/05/2026

Lecture : pour Eni, il s'agit surtout du 15 août et des 24/31 décembre (Borsa Italiana fermée). Pour le **STOXX 50**, Yahoo n'a pas de données pour l'Ascension, le lundi de Pentecôte et le 1er août (fête nationale suisse), alors que l'indice est calculé ces jours-là : c'est une lacune de la source, neutralisée en laissant ces rendements vides.

### Variations journalières supérieures à 15 % (non modifiées)

- **TTE.PA** : 09/03/2020 (-16.6 %), 09/11/2020 (+15.1 %)
- **ENGI.PA** : 12/03/2020 (-17.2 %)
- **ENI.MI** : 09/03/2020 (-20.9 %), 12/03/2020 (-18.1 %)
- **REP.MC** : 09/03/2020 (-15.1 %), 24/03/2020 (+15.7 %), 09/11/2020 (+18.2 %)
- **GALP.LS** : 09/03/2020 (-16.5 %), 09/11/2020 (+17.4 %), 22/04/2024 (+20.6 %)

Ces valeurs correspondent à des événements réels (krach Covid de mars 2020, annonce du vaccin Pfizer le 09/11/2020, découverte pétrolière de Galp en Namibie en avril 2024) : elles sont conservées. À recouper dans la presse.

### Point d'attention : clôture ajustée et indice

- `cloture_ajustee` (Adj Close) intègre dividendes et divisions : c'est une mesure de **rendement total** pour les actions.
- `^STOXX50E` est un **indice de prix** (dividendes non réinvestis). Comparer la performance d'une action à l'indice avantage donc mécaniquement l'action (environ 3 % de dividende par an). Le bêta et les corrélations, calculés sur les variations quotidiennes, ne sont presque pas affectés.
- Yahoo recalcule l'Adj Close à chaque nouveau dividende : des valeurs téléchargées un autre jour peuvent légèrement différer. Pour un contrôle à la main, comparer la colonne **Close** (non ajustée des dividendes).

## 3. Séries FRED

| Série | Description | Lignes depuis 2015 | Valeurs vides (brut) | Première obs. | Dernière obs. |
| --- | --- | --- | --- | --- | --- |
| DCOILBRENTEU | Brent Europe, spot FOB, USD/baril, quotidien | 3079 | 83 | 02/01/2015 | 20/10/2026 |
| DEXUSEU | Taux de change USD pour 1 EUR, quotidien | 3082 | 130 | 02/01/2015 | 23/10/2026 |
| PNGASEUUSDM | Gaz naturel UE (FMI), USD/MMBtu, mensuel | 141 | 0 | 01/01/2015 | 01/09/2026 |

- Les valeurs vides du Brent et du change correspondent aux jours fériés américains/britanniques (Thanksgiving, 4 juillet, Noël...). Sur les séances européennes, elles sont reportées : Brent reporté sur 39 séances, change sur 112 séances.
- **Conversion** : `brent_eur = brent_usd / usd_par_eur` (DEXUSEU = nombre de dollars pour 1 euro).
- **Gaz** : moyenne mensuelle FMI en USD/MMBtu, recopiée sur chaque séance du mois ; version en euros calculée avec le change moyen du mois. Une corrélation **quotidienne** avec le gaz n'a pas de sens (série mensuelle) : on utilise une corrélation mensuelle.
- Décalages de publication : le Brent (EIA) et le gaz (FMI) paraissent avec retard, la fin de période est donc vide pour ces colonnes.

## 4. Périodes (colonne `periode` de dim_date)

| Période | Début | Fin | Séances |
| --- | --- | --- | --- |
| Pré-Covid | 01/01/2015 | 19/02/2020 | 1314 |
| Covid | 20/02/2020 | 30/06/2021 | 348 |
| Crise énergétique | 01/07/2021 | 30/04/2023 | 472 |
| Post-crise | 01/05/2023 | aujourd'hui | 892 |

- Fin du Pré-Covid : 19/02/2020, plus haut de l'EURO STOXX 50 avant le krach.
- Début de la Crise énergétique : juillet 2021, premier mois où le gaz UE dépasse 12 $/MMBtu (plus de 3 fois sa moyenne 2015-2019) ; il culmine à 70 $ en août 2022.
- Début du Post-crise : mai 2023, gaz revenu vers 10 $/MMBtu.
- **Attention** : le Brent remonte au-dessus de 100 $ en 2026. Le groupe doit décider s'il faut créer une 5e période (bornes modifiables en tête de `nettoyage.py`).

## 5. Cinq valeurs à vérifier à la main

Ouvrir la page indiquée, onglet *Historical Data* (Yahoo) ou bouton *Edit Graph / table* (FRED), et comparer avec la valeur attendue. Tolérance : arrondi à 2 décimales.

| # | Site | Série | Date | Valeur attendue | Lien |
| --- | --- | --- | --- | --- | --- |
| 1 | Yahoo | TTE.PA - Close | 18/03/2020 (creux Covid) | 21.80 EUR | https://finance.yahoo.com/quote/TTE.PA/history/ |
| 2 | Yahoo | ENI.MI - Close | 08/03/2022 (pic du Brent) | 13.67 EUR | https://finance.yahoo.com/quote/ENI.MI/history/ |
| 3 | Yahoo | ^STOXX50E - Close | 19/02/2020 (pic pré-Covid) | 3865.18 points | https://finance.yahoo.com/quote/%5ESTOXX50E/history/ |
| 4 | FRED | DCOILBRENTEU | 08/03/2022 | 133.18 USD/baril | https://fred.stlouisfed.org/series/DCOILBRENTEU |
| 5 | FRED | PNGASEUUSDM | août 2022 | 69.98 USD/MMBtu | https://fred.stlouisfed.org/series/PNGASEUUSDM |

Bonus (conversion) : DEXUSEU au 28/09/2022 = 0.9681 USD pour 1 EUR (https://fred.stlouisfed.org/series/DEXUSEU) ; vérifier que `brent_eur` = `brent_usd` / `usd_par_eur` ce jour-là dans fact_matieres_premieres.csv.

Résultat du contrôle manuel : [À COMPLÉTER PAR LE GROUPE : OK / écart constaté]
