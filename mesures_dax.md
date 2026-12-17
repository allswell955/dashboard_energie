# Mesures DAX

Toutes les mesures se créent dans une table vide nommée **`Mesures`** (voir `guide_dashboard.md`, étape 5).
Chaque mesure est suivie de :
- **Pour qui / quand** : à qui elle sert et dans quelle situation (exigence du projet) ;
- **Format** : format d'affichage à régler dans *Outils de mesure*.

Pour vérifier les résultats, comparez avec `valeurs_reference.md`, calculé en Python avec les mêmes définitions.

## Principes communs (à savoir expliquer à l'oral)

1. **Une mesure = une entreprise.** Les indicateurs de risque n'ont de sens que pour un seul titre. Le test `HASONEVALUE ( dim_entreprise[ticker] )` renvoie *vide* si plusieurs entreprises sont dans le contexte. Pour comparer les entreprises, il faut donc les mettre en lignes d'une matrice, en légende d'un graphique ou en détail d'un nuage de points.
2. **La période sélectionnée** est définie par les segments posés sur `dim_date` (période, plage de dates, année). Les mesures s'adaptent toutes seules.
3. **Rendements quotidiens précalculés.** `fact_cours[rendement_jour]` et `fact_matieres_premieres[rendement_brent_eur]` sont calculés en Python. Ils sont **vides** quand la valeur du jour ou de la veille a été reportée (jour férié). Les fonctions DAX ignorent les vides, et les paires action/Brent ne retiennent que les jours où les deux rendements existent.
4. **Clôture ajustée** (dividendes réinvestis) = rendement total de l'actionnaire. Le STOXX 50 est un indice *de prix* (sans dividendes) : voir `controles.md`.
5. **Brent en euros** : nous gérons un fonds en euros, donc c'est la variation du Brent *en euros* qui compte pour nous.

---

## 0. Mesures de base (briques réutilisées)

```dax
Cours ajusté (dernier) =
-- Dernière clôture ajustée disponible dans le contexte (date, période...).
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    LASTNONBLANKVALUE ( dim_date[date], MAX ( fact_cours[cloture_ajustee] ) )
)
```

```dax
Cours ajusté (premier) =
-- Première clôture ajustée disponible dans le contexte.
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    FIRSTNONBLANKVALUE ( dim_date[date], MAX ( fact_cours[cloture_ajustee] ) )
)
```

```dax
Nombre de séances =
-- Nombre de jours de cotation réels de l'entreprise dans la sélection
-- (les jours dont la valeur a été reportée depuis la veille sont exclus).
CALCULATE ( COUNTROWS ( fact_cours ), fact_cours[valeur_reportee] = 0 )
```

- **Pour qui / quand** : briques techniques. *Nombre de séances* sert au gérant à vérifier qu'une statistique repose sur assez d'observations (par exemple moins de 60 séances : prudence).
- **Format** : `#,0.00` (cours), `#,0` (séances).

---

## 1. Rendement sur la période sélectionnée

```dax
Rendement période =
-- Variation de la clôture ajustée entre la première et la dernière séance
-- de la sélection : (dernier / premier) - 1. Dividendes inclus.
VAR CoursDebut = [Cours ajusté (premier)]
VAR CoursFin = [Cours ajusté (dernier)]
RETURN
    IF (
        NOT ISBLANK ( CoursDebut ) && NOT ISBLANK ( CoursFin ),
        DIVIDE ( CoursFin, CoursDebut ) - 1
    )
```

```dax
Rendement annualisé =
-- Ramène le rendement à une base annuelle, pour comparer des périodes
-- de durées différentes (Covid = 16 mois, Post-crise = plus de 3 ans).
VAR NbJours = DATEDIFF ( MIN ( fact_cours[date] ), MAX ( fact_cours[date] ), DAY )
VAR R = [Rendement période]
RETURN
    IF ( NbJours > 0 && NOT ISBLANK ( R ), ( 1 + R ) ^ ( 365 / NbJours ) - 1 )
```

- **Pour qui / quand** : le **gérant** et le **comité d'investissement**, en revue mensuelle ou en fin de période, pour juger ce qu'un titre a rapporté sur la fenêtre étudiée. La version annualisée sert à comparer équitablement Covid, crise énergétique et post-crise, qui n'ont pas la même durée.
- **Format** : pourcentage, 1 décimale.

---

## 2. Cours en base 100

```dax
Cours base 100 =
-- Chaque titre vaut 100 au premier jour de la sélection.
-- ALLSELECTED retire le filtre de l'axe du graphique mais garde les segments :
-- la base est donc toujours le début de la période choisie par l'utilisateur.
VAR CoursJour = [Cours ajusté (dernier)]
VAR CoursBase =
    CALCULATE ( [Cours ajusté (premier)], ALLSELECTED ( dim_date ) )
RETURN
    IF ( NOT ISBLANK ( CoursJour ), DIVIDE ( CoursJour, CoursBase ) * 100 )
```

```dax
Brent € base 100 =
-- Même logique pour le Brent converti en euros, à superposer aux actions.
VAR BrentJour =
    LASTNONBLANKVALUE ( dim_date[date], MAX ( fact_matieres_premieres[brent_eur] ) )
VAR BrentBase =
    CALCULATE (
        FIRSTNONBLANKVALUE ( dim_date[date], MAX ( fact_matieres_premieres[brent_eur] ) ),
        ALLSELECTED ( dim_date )
    )
RETURN
    IF ( NOT ISBLANK ( BrentJour ), DIVIDE ( BrentJour, BrentBase ) * 100 )
```

```dax
Gaz € base 100 =
-- Gaz UE en euros, base 100 au début de la sélection. Permet de comparer les chocs
-- du gaz et du pétrole sur UN SEUL axe (un graphique à deux axes induirait en erreur).
-- À afficher avec un axe mensuel (dim_date[annee_mois]) : la série est mensuelle.
VAR GazJour =
    LASTNONBLANKVALUE ( dim_date[date], MAX ( fact_matieres_premieres[gaz_eur_mmbtu] ) )
VAR GazBase =
    CALCULATE (
        FIRSTNONBLANKVALUE ( dim_date[date], MAX ( fact_matieres_premieres[gaz_eur_mmbtu] ) ),
        ALLSELECTED ( dim_date )
    )
RETURN
    IF ( NOT ISBLANK ( GazJour ), DIVIDE ( GazJour, GazBase ) * 100 )
```

```dax
Rendement Brent € période =
-- Variation du Brent en euros sur la sélection (comparable au rendement des actions).
VAR Debut = FIRSTNONBLANKVALUE ( dim_date[date], MAX ( fact_matieres_premieres[brent_eur] ) )
VAR Fin = LASTNONBLANKVALUE ( dim_date[date], MAX ( fact_matieres_premieres[brent_eur] ) )
RETURN
    IF ( NOT ISBLANK ( Debut ) && NOT ISBLANK ( Fin ), DIVIDE ( Fin, Debut ) - 1 )
```

- **Pour qui / quand** : le **gérant** en réunion de suivi de portefeuille, pour comparer visuellement des titres dont les prix n'ont pas la même échelle (Galp vers 15 €, TotalEnergies vers 60 €) et voir s'ils suivent le Brent. À utiliser dans un graphique en courbes, avec la date en axe et l'entreprise en légende.
- **Format** : `#,0.0` (sans %).

---

## 3. Volatilité annualisée

```dax
Volatilité annualisée =
-- Écart-type des rendements quotidiens x racine(252).
-- 252 = nombre usuel de séances de bourse par an.
-- Les rendements vides (jours reportés) sont ignorés par STDEV.S.
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    STDEV.S ( fact_cours[rendement_jour] ) * SQRT ( 252 )
)
```

```dax
Volatilité Brent € annualisée =
STDEV.S ( fact_matieres_premieres[rendement_brent_eur] ) * SQRT ( 252 )
```

- **Pour qui / quand** : le **contrôleur des risques** et le gérant, au moment de dimensionner une position (plus un titre est volatil, plus sa ligne doit être petite à risque égal). À suivre en période de crise, quand la volatilité change brutalement.
- **Format** : pourcentage, 1 décimale.

---

## 4. Drawdown maximal

```dax
Drawdown max =
-- Pire baisse entre un plus haut et un plus bas ultérieur, dans la sélection.
-- Pour chaque séance : cours / plus haut atteint depuis le début de la sélection - 1.
-- On garde le minimum. (Calcul en n² : quelques secondes sur 12 ans, acceptable.)
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    VAR Cours =
        SELECTCOLUMNS (
            fact_cours,
            "Jour", fact_cours[date],
            "Prix", fact_cours[cloture_ajustee]
        )
    VAR CoursAvecPic =
        ADDCOLUMNS (
            Cours,
            "Pic",
                VAR JourCourant = [Jour]
                RETURN MAXX ( FILTER ( Cours, [Jour] <= JourCourant ), [Prix] )
        )
    RETURN
        MINX ( CoursAvecPic, DIVIDE ( [Prix], [Pic] ) - 1 )
)
```

```dax
Drawdown courant =
-- Pour un graphique dans le temps (courbe « sous l'eau ») : écart du cours du jour
-- avec le plus haut atteint depuis le début de la sélection.
-- KEEPFILTERS conserve aussi le filtre d'un segment de dates.
VAR JourCourant = MAX ( dim_date[date] )
VAR CoursJour = [Cours ajusté (dernier)]
VAR Pic =
    CALCULATE (
        MAX ( fact_cours[cloture_ajustee] ),
        ALLSELECTED ( dim_date ),
        KEEPFILTERS ( dim_date[date] <= JourCourant )
    )
RETURN
    IF ( NOT ISBLANK ( CoursJour ), DIVIDE ( CoursJour, Pic ) - 1 )
```

```dax
Drawdown max (abs) =
-- Valeur absolue, pour la taille des bulles du nuage de points (une taille ne peut être négative).
ABS ( [Drawdown max] )
```

- **Pour qui / quand** : le **gérant** et les **clients du fonds**, pour répondre à la question « combien aurais-je pu perdre au pire moment ? ». C'est la mesure de risque la plus parlante en crise (mars 2020). Elle complète la volatilité, qui ne distingue pas hausses et baisses.
- **Format** : pourcentage, 1 décimale.

---

## 5. Ratio rendement / volatilité

```dax
Ratio rendement/volatilité =
-- Rendement annualisé par unité de risque (proche d'un ratio de Sharpe
-- sans taux sans risque, choix assumé pour rester simple et lisible).
DIVIDE ( [Rendement annualisé], [Volatilité annualisée] )
```

```dax
Meilleur ratio (entreprise) =
-- Nom de l'action au meilleur ratio parmi celles sélectionnées (indice exclu).
VAR Classement =
    ADDCOLUMNS (
        CALCULATETABLE (
            VALUES ( dim_entreprise[nom] ),
            KEEPFILTERS ( dim_entreprise[type] = "Action" )
        ),
        "@Ratio", [Ratio rendement/volatilité]
    )
VAR ClassementValide = FILTER ( Classement, NOT ISBLANK ( [@Ratio] ) )
RETURN
    MAXX ( TOPN ( 1, ClassementValide, [@Ratio], DESC ), dim_entreprise[nom] )
```

- **Pour qui / quand** : le **comité d'investissement**, au moment d'arbitrer entre deux titres. Il répond directement à la question « quel est le meilleur couple rendement/risque sur cette période ? ». À lire par période, car le classement change d'une crise à l'autre.
- **Format** : `0.00` (ratio) ; texte (meilleur ratio).

---

## 6. Corrélation glissante avec le Brent

```dax
Corrélation Brent glissante 3 mois =
-- Corrélation de Pearson entre rendements quotidiens de l'action et du Brent en euros,
-- sur les 3 mois calendaires (environ 63 séances) qui précèdent chaque date de l'axe.
-- La fenêtre ignore volontairement les segments de dates : au début d'une période,
-- elle regarde les 3 mois précédents, sinon les premiers points seraient faux.
-- DateFin = dernière SÉANCE du titre dans le contexte (et non dernier jour du
-- calendrier) : rien les week-ends ni après la fin des données, et une carte
-- « Post-crise » donne la corrélation des 3 derniers mois de données.
VAR DateFin = CALCULATE ( MAX ( fact_cours[date] ) )
RETURN
IF (
    HASONEVALUE ( dim_entreprise[ticker] ) && NOT ISBLANK ( DateFin ),
    VAR Paires =
        CALCULATETABLE (
            FILTER (
                ADDCOLUMNS (
                    VALUES ( dim_date[date] ),
                    "@x", CALCULATE ( SUM ( fact_cours[rendement_jour] ) ),
                    "@y", CALCULATE ( SUM ( fact_matieres_premieres[rendement_brent_eur] ) )
                ),
                NOT ISBLANK ( [@x] ) && NOT ISBLANK ( [@y] )
            ),
            REMOVEFILTERS ( dim_date ),
            FILTER (
                ALL ( dim_date[date] ),
                dim_date[date] > EDATE ( DateFin, -3 ) && dim_date[date] <= DateFin
            )
        )
    VAR N = COUNTROWS ( Paires )
    VAR Sx = SUMX ( Paires, [@x] )
    VAR Sy = SUMX ( Paires, [@y] )
    VAR Sxy = SUMX ( Paires, [@x] * [@y] )
    VAR Sxx = SUMX ( Paires, [@x] ^ 2 )
    VAR Syy = SUMX ( Paires, [@y] ^ 2 )
    RETURN
        IF (
            N >= 30,
            DIVIDE ( N * Sxy - Sx * Sy, SQRT ( ( N * Sxx - Sx ^ 2 ) * ( N * Syy - Sy ^ 2 ) ) )
        )
)
```

```dax
Corrélation Brent (période) =
-- Même calcul, mais sur toutes les séances de la sélection (une valeur par case).
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    VAR Paires =
        FILTER (
            ADDCOLUMNS (
                VALUES ( dim_date[date] ),
                "@x", CALCULATE ( SUM ( fact_cours[rendement_jour] ) ),
                "@y", CALCULATE ( SUM ( fact_matieres_premieres[rendement_brent_eur] ) )
            ),
            NOT ISBLANK ( [@x] ) && NOT ISBLANK ( [@y] )
        )
    VAR N = COUNTROWS ( Paires )
    VAR Sx = SUMX ( Paires, [@x] )
    VAR Sy = SUMX ( Paires, [@y] )
    VAR Sxy = SUMX ( Paires, [@x] * [@y] )
    VAR Sxx = SUMX ( Paires, [@x] ^ 2 )
    VAR Syy = SUMX ( Paires, [@y] ^ 2 )
    RETURN
        IF (
            N >= 30,
            DIVIDE ( N * Sxy - Sx * Sy, SQRT ( ( N * Sxx - Sx ^ 2 ) * ( N * Syy - Sy ^ 2 ) ) )
        )
)
```

```dax
Bêta Brent =
-- Sensibilité au pétrole : de combien (en %) l'action bouge en moyenne quand le Brent
-- en euros bouge de 1 %. Pente de la régression rendement action / rendement Brent.
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    VAR Paires =
        FILTER (
            ADDCOLUMNS (
                VALUES ( dim_date[date] ),
                "@x", CALCULATE ( SUM ( fact_matieres_premieres[rendement_brent_eur] ) ),
                "@y", CALCULATE ( SUM ( fact_cours[rendement_jour] ) )
            ),
            NOT ISBLANK ( [@x] ) && NOT ISBLANK ( [@y] )
        )
    VAR N = COUNTROWS ( Paires )
    VAR Sx = SUMX ( Paires, [@x] )
    VAR Sy = SUMX ( Paires, [@y] )
    VAR Sxy = SUMX ( Paires, [@x] * [@y] )
    VAR Sxx = SUMX ( Paires, [@x] ^ 2 )
    RETURN
        IF ( N >= 30, DIVIDE ( N * Sxy - Sx * Sy, N * Sxx - Sx ^ 2 ) )
)
```

- **Pour qui / quand** :
  - *Corrélation glissante* : le **gérant**, chaque semaine, pour savoir si un titre se comporte encore comme un « proxy pétrole » ou s'il s'en est décroché (par exemple pendant la crise du gaz). Elle se lit sur une courbe dans le temps.
  - *Corrélation (période)* et *Bêta Brent* : le **comité d'investissement**, pour choisir quel titre acheter si l'on anticipe une hausse du pétrole (le bêta le plus élevé) ou pour se couvrir (bêta faible). La corrélation dit *si* le titre suit le Brent, le bêta dit *de combien*.
- **Format** : `0.00`.

---

## 7. Bêta par rapport au STOXX 50

```dax
Bêta STOXX 50 =
-- Sensibilité au marché : pente de la régression des rendements quotidiens de l'action
-- sur ceux de l'EURO STOXX 50, soit cov(action, indice) / var(indice).
-- REMOVEFILTERS(dim_entreprise) + filtre sur l'indice : on va chercher le rendement
-- de l'indice le même jour, quelle que soit l'entreprise affichée.
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    VAR Paires =
        FILTER (
            ADDCOLUMNS (
                VALUES ( dim_date[date] ),
                "@x",
                    CALCULATE (
                        SUM ( fact_cours[rendement_jour] ),
                        REMOVEFILTERS ( dim_entreprise ),
                        dim_entreprise[ticker] = "^STOXX50E"
                    ),
                "@y", CALCULATE ( SUM ( fact_cours[rendement_jour] ) )
            ),
            NOT ISBLANK ( [@x] ) && NOT ISBLANK ( [@y] )
        )
    VAR N = COUNTROWS ( Paires )
    VAR Sx = SUMX ( Paires, [@x] )
    VAR Sy = SUMX ( Paires, [@y] )
    VAR Sxy = SUMX ( Paires, [@x] * [@y] )
    VAR Sxx = SUMX ( Paires, [@x] ^ 2 )
    RETURN
        IF ( N >= 30, DIVIDE ( N * Sxy - Sx * Sy, N * Sxx - Sx ^ 2 ) )
)
```

- **Pour qui / quand** : le **gérant** et le **contrôleur des risques**, quand ils construisent le portefeuille par rapport à son indice de référence. Un bêta inférieur à 1 signifie que le titre amortit les mouvements du marché (titre défensif), un bêta supérieur à 1 qu'il les amplifie. Ils s'en servent pour savoir si une position énergie ajoute du risque de marché ou un risque propre (pétrole).
- **Format** : `0.00`.

---

## 8. Bonus : corrélation mensuelle avec le gaz

Le gaz (PNGASEUUSDM) est **mensuel**, donc une corrélation quotidienne serait fausse. On compare la variation (en log) de la **moyenne mensuelle** du cours avec celle du prix du gaz en euros. Les deux sont des moyennes de mois, ce qui les rend comparables.

```dax
Corrélation mensuelle gaz =
-- Pour chaque mois de la sélection : variation log de la moyenne mensuelle du cours
-- et du gaz par rapport au mois précédent. Mois toujours pris en entier
-- (REMOVEFILTERS), même si la sélection commence en milieu de mois.
IF (
    HASONEVALUE ( dim_entreprise[ticker] ),
    VAR Mois =
        ADDCOLUMNS (
            VALUES ( dim_date[mois_index] ),
            "@x",
                VAR M = dim_date[mois_index]
                VAR C1 = CALCULATE ( AVERAGE ( fact_cours[cloture_ajustee] ), REMOVEFILTERS ( dim_date ), dim_date[mois_index] = M )
                VAR C0 = CALCULATE ( AVERAGE ( fact_cours[cloture_ajustee] ), REMOVEFILTERS ( dim_date ), dim_date[mois_index] = M - 1 )
                RETURN IF ( C1 > 0 && C0 > 0, LN ( C1 / C0 ) ),
            "@y",
                VAR M = dim_date[mois_index]
                VAR G1 = CALCULATE ( AVERAGE ( fact_matieres_premieres[gaz_eur_mmbtu] ), REMOVEFILTERS ( dim_date ), dim_date[mois_index] = M )
                VAR G0 = CALCULATE ( AVERAGE ( fact_matieres_premieres[gaz_eur_mmbtu] ), REMOVEFILTERS ( dim_date ), dim_date[mois_index] = M - 1 )
                RETURN IF ( G1 > 0 && G0 > 0, LN ( G1 / G0 ) )
        )
    VAR Paires = FILTER ( Mois, NOT ISBLANK ( [@x] ) && NOT ISBLANK ( [@y] ) )
    VAR N = COUNTROWS ( Paires )
    VAR Sx = SUMX ( Paires, [@x] )
    VAR Sy = SUMX ( Paires, [@y] )
    VAR Sxy = SUMX ( Paires, [@x] * [@y] )
    VAR Sxx = SUMX ( Paires, [@x] ^ 2 )
    VAR Syy = SUMX ( Paires, [@y] ^ 2 )
    RETURN
        IF (
            N >= 12,
            DIVIDE ( N * Sxy - Sx * Sy, SQRT ( ( N * Sxx - Sx ^ 2 ) * ( N * Syy - Sy ^ 2 ) ) )
        )
)
```

```dax
Gaz € (moyenne) =
-- Prix moyen du gaz UE en euros par MMBtu sur le contexte (mois, période...).
AVERAGE ( fact_matieres_premieres[gaz_eur_mmbtu] )
```

```dax
Brent € (moyenne) =
AVERAGE ( fact_matieres_premieres[brent_eur] )
```

- **Pour qui / quand** : le **gérant** qui suit un énergéticien exposé au gaz (Engie notamment), lors des revues trimestrielles, pour voir si le titre profite ou souffre d'une hausse du gaz. Il faut l'interpréter avec prudence : 12 à 40 mois par période, c'est peu d'observations.
- **Format** : `0.00` (corrélation), `#,0.00 €` (prix).

---

## 9. État des données (contrôle d'affichage)

```dax
État des données =
-- Affiché en haut de chaque page. Modèle vide (jamais actualisé, ou actualisation
-- en échec) : message d'aide au lieu de visuels vides sans explication.
-- ALL : ignore les segments, on décrit ce qui est chargé, pas la sélection.
VAR NbLignes = COUNTROWS ( ALL ( fact_cours ) )
RETURN
    IF (
        ISBLANK ( NbLignes ),
        "⚠ Aucune donnée chargée : cliquez sur Accueil > Actualiser",
        "Données chargées du "
            & FORMAT ( CALCULATE ( MIN ( fact_cours[date] ), ALL ( fact_cours ) ), "dd/mm/yyyy" )
            & " au "
            & FORMAT ( CALCULATE ( MAX ( fact_cours[date] ), ALL ( fact_cours ) ), "dd/mm/yyyy" )
    )
```

- **Pour qui / quand** : toute personne qui ouvre le projet sur un autre poste. Si l'actualisation n'a pas été faite ou a échoué, le message le dit au lieu de laisser des visuels vides.

---

## Pièges connus et vérifications

| Symptôme | Cause probable | Solution |
| --- | --- | --- |
| Toutes les mesures sont vides | Plusieurs entreprises dans le contexte | Mettre `dim_entreprise[nom]` en ligne, en légende ou en détail |
| Base 100 qui ne démarre pas à 100 | La base doit être recalculée au début de la sélection : vérifier `ALLSELECTED ( dim_date )` | Vérifier que l'axe utilise `dim_date[date]`, pas `fact_cours[date]` |
| Valeurs 1000 fois trop grandes | CSV importé avec des paramètres régionaux français (le point lu comme séparateur de milliers) | Étape 1 du guide : paramètres régionaux Anglais (États-Unis) |
| Bêta STOXX vide | Le ticker `^STOXX50E` a été exclu au chargement | Garder l'indice dans `dim_entreprise` et filtrer avec un segment, pas dans Power Query |
| Les mesures Brent/gaz affichent la même valeur sur chaque ligne d'entreprise | Normal : `fact_matieres_premieres` n'est pas reliée à `dim_entreprise` | Les placer dans des cartes ou des graphiques sans entreprise |
| Volatilité vide ou en erreur sur un graphique jour par jour | Un seul rendement par jour : un écart-type n'a pas de sens | Utiliser la volatilité dans des cartes et des matrices, pas sur un axe journalier |
| Drawdown max lent | Calcul en n² (environ 3 000 x 3 000 comparaisons par case) | Le garder en matrice ; sur un axe de dates, utiliser `Drawdown courant` |
| Corrélation glissante lente sur 12 ans | Environ 90 jours recalculés par point | Réduire la plage de dates ou afficher l'axe au niveau semaine ou mois |
| Écart léger avec `valeurs_reference.md` | Arrondis ou une borne de fenêtre différente d'un jour | Écart inférieur à 0,01 : normal |
