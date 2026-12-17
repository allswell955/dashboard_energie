# [TITRE DU RAPPORT - À RÉDIGER PAR LE GROUPE]

*Sous-titre proposé : Les valeurs énergétiques européennes face au pétrole et au gaz (2015-2026) : sensibilité et couple rendement/risque*

Cours : Systèmes d'Information & Data Analytics - Grenoble École de Management
Groupe : [NOMS]  Date : [DATE]

---

## 1. Introduction

### 1.1 Contexte et rôle

Nous nous plaçons dans le rôle de **gérants de portefeuille d'un fonds actions européen**. Le secteur de l'énergie représente une part importante des grands indices de la zone euro, et ses performances dépendent fortement de matières premières que l'entreprise ne contrôle pas : le pétrole et le gaz. Entre 2015 et 2026, ces matières premières ont connu des chocs majeurs : effondrement de la demande en 2020 (Covid), crise du gaz en Europe en 2021-2022 (reprise post-Covid, puis invasion de l'Ukraine en février 2022), et nouvelle hausse du Brent en 2026.

[À RÉDIGER PAR LE GROUPE : pourquoi cette question est utile pour un gérant ; ce que le tableau de bord doit permettre de décider (surpondérer / sous-pondérer, couvrir)]

### 1.2 Question métier

> Comment les valeurs énergétiques européennes réagissent-elles aux variations du prix du pétrole (Brent) et du gaz, et lesquelles offrent le meilleur couple rendement/risque selon les périodes (Covid 2020, crise énergétique 2022, aujourd'hui) ?

Sous-questions qui structurent le tableau de bord :
1. Quelle performance chaque titre a-t-il réalisée, comparée au marché (EURO STOXX 50) et au Brent ? (page 1)
2. Quelle est la sensibilité de chaque titre au Brent et au gaz, et est-elle stable dans le temps ? (page 2)
3. Quel titre offre le meilleur rendement par unité de risque, période par période ? (page 3)

### 1.3 Sources de données

Toutes les données sont publiques, réelles et téléchargées automatiquement par `acquisition.py` le **27/10/2026**. Données utilisées jusqu'au **26/10/2026** (Brent : 20/10, change : 23/10, gaz : septembre 2026).

| Source | Série | Contenu | Fréquence | Unité | Période |
| --- | --- | --- | --- | --- | --- |
| Yahoo Finance (bibliothèque `yfinance`) | TTE.PA, ENGI.PA, ENI.MI, REP.MC, GALP.LS | Cours de clôture, clôture ajustée (dividendes et divisions), volume | Quotidienne (séances) | EUR | 02/01/2015 - 26/10/2026 |
| Yahoo Finance | ^STOXX50E | EURO STOXX 50, indice de prix | Quotidienne | points | 05/01/2015 - 26/10/2026 |
| FRED (Fed de Saint-Louis), d'après l'EIA (U.S. Energy Information Administration) | DCOILBRENTEU | Prix spot du Brent Europe (FOB) | Quotidienne | USD/baril | jusqu'au 20/10/2026 |
| FRED, d'après la Réserve fédérale (H.10) | DEXUSEU | Taux de change : dollars US pour 1 euro | Quotidienne | USD/EUR | jusqu'au 23/10/2026 |
| FRED, d'après le FMI (Primary Commodity Prices) | PNGASEUUSDM | Prix mondial du gaz naturel, UE | Mensuelle | USD/MMBtu | jusqu'à sept. 2026 |

La **source financière** exigée est Yahoo Finance (cours boursiers) ; la **seconde source** est FRED (matières premières et change).

Entreprises étudiées :

| Entreprise | Ticker | Pays | Activité principale |
| --- | --- | --- | --- |
| TotalEnergies | TTE.PA | France | Major intégrée pétrole et gaz (exploration-production, raffinage, GNL, électricité) |
| Engie | ENGI.PA | France | Énergéticien : électricité, réseaux et commercialisation de gaz |
| Eni | ENI.MI | Italie | Major intégrée pétrole et gaz |
| Repsol | REP.MC | Espagne | Pétrolier intégré (exploration-production, raffinage, distribution) |
| Galp Energia | GALP.LS | Portugal | Pétrolier intégré (production au Brésil, raffinage) |

[À RÉDIGER PAR LE GROUPE : pourquoi ces 5 entreprises (4 pétroliers intégrés et 1 énergéticien gaz/électricité, qui sert de point de contraste) ; à vérifier : Engie n'est pas un producteur de pétrole]

---

## 2. Outils théoriques

### 2.1 Modélisation des données : le modèle en étoile

- **Tables de faits** : `fact_cours` (1 ligne = 1 titre x 1 séance, 18 155 lignes) et `fact_matieres_premieres` (1 ligne = 1 séance, 3 026 lignes).
- **Dimensions** : `dim_date` (1 ligne = 1 jour calendaire, 4 383 lignes, avec année, trimestre, mois et **période**) et `dim_entreprise` (6 lignes : 5 actions et l'indice).
- Relations un-à-plusieurs, filtrage unidirectionnel. `dim_date` est commune aux deux tables de faits : c'est elle qui permet de croiser les actions et le Brent.
- [À RÉDIGER PAR LE GROUPE : intérêt du modèle en étoile par rapport à une table unique (pas de doublons, filtres cohérents, performance)]

### 2.2 Indicateurs financiers

| Indicateur | Définition retenue | Formule |
| --- | --- | --- |
| Rendement de la période | Variation de la clôture ajustée, dividendes inclus | P_fin / P_début - 1 |
| Rendement annualisé | Rendement ramené à un an | (1 + R)^(365 / nb de jours) - 1 |
| Cours base 100 | Cours rapporté au premier jour de la sélection | 100 x P_t / P_début |
| Volatilité annualisée | Dispersion des rendements quotidiens | écart-type(r_jour) x racine(252) |
| Drawdown maximal | Pire perte depuis un plus haut | min_t ( P_t / max_{s<=t} P_s - 1 ) |
| Ratio rendement/volatilité | Rendement par unité de risque (Sharpe sans taux sans risque) | R_annualisé / volatilité |
| Corrélation avec le Brent | Corrélation de Pearson des rendements quotidiens action / Brent en € ; glissante sur 3 mois ou sur la période | cov(r_a, r_b) / (σ_a σ_b) |
| Bêta Brent | Sensibilité de l'action au Brent | cov(r_a, r_b) / var(r_b) |
| Bêta STOXX 50 | Sensibilité de l'action au marché | cov(r_a, r_m) / var(r_m) |
| Corrélation mensuelle gaz | Corrélation des variations log des moyennes mensuelles du cours et du gaz en € | - |

[À RÉDIGER PAR LE GROUPE : expliquer avec vos mots la différence entre corrélation et bêta, et entre volatilité et drawdown. Citer 1 ou 2 références de cours ou de manuel.]

### 2.3 Choix méthodologiques (à savoir défendre)

1. **Clôture ajustée** plutôt que clôture brute : elle intègre les dividendes, élevés dans ce secteur. Sans eux, on sous-estimerait la performance des pétroliers. [À CHIFFRER PAR LE GROUPE : comparer `cloture` et `cloture_ajustee` sur la période.]
2. **Brent converti en euros** (Brent USD / taux USD pour 1 EUR) : le fonds est en euros, et une partie des variations du Brent en dollars est compensée par le change.
3. **Rendements simples quotidiens** pour la volatilité, les corrélations et les bêtas ; **annualisation** avec 252 séances.
4. **Jours fériés** : calendrier commun = jours où au moins 3 des 5 actions ont coté. Un cours absent est reporté depuis la veille, mais le rendement correspondant est laissé **vide**, ainsi que celui du lendemain, pour ne jamais apparier un rendement d'un jour avec un rendement de plusieurs jours.
5. **Gaz mensuel** : pas de corrélation quotidienne, qui serait artificielle ; on compare des moyennes mensuelles.
6. **Périodes** (définies à partir des données, voir `controles.md`) :

| Période | Dates | Critère |
| --- | --- | --- |
| Pré-Covid | 01/01/2015 - 19/02/2020 | Fin : plus haut de l'EURO STOXX 50 avant le krach |
| Covid | 20/02/2020 - 30/06/2021 | Krach puis reprise, gaz encore bas |
| Crise énergétique | 01/07/2021 - 30/04/2023 | Gaz UE au-dessus de 12 $/MMBtu (plus de 3 fois la moyenne 2015-2019), pic à 70 $ en août 2022 |
| Post-crise | 01/05/2023 - 26/10/2026 | Gaz revenu vers 10 $/MMBtu |

[À RÉDIGER PAR LE GROUPE : discuter les bornes, qui sont un choix. Le Brent dépasse 100 $ en 2026 : faut-il une 5e période ? Si vous changez les bornes, modifiez `PERIODES` en tête de `nettoyage.py` et relancez les scripts.]

---

## 3. Outils pratiques

| Étape | Outil | Rôle |
| --- | --- | --- |
| Acquisition | Python 3, `yfinance`, `requests` | Téléchargement reproductible, horodaté (`data/raw/manifeste.json`), vérification de la devise |
| Nettoyage, modélisation | Python, `pandas` | Calendrier, valeurs manquantes, conversion en euros, modèle en étoile en CSV |
| Contrôle qualité | `controles.md`, `valeurs_reference.md` | Comptages, valeurs vides, 5 vérifications manuelles, valeurs de référence des mesures |
| Visualisation | Power BI Desktop, langage DAX | Modèle, mesures, tableau de bord interactif |

[À RÉDIGER PAR LE GROUPE : pourquoi automatiser l'acquisition en Python plutôt que des téléchargements manuels (reproductibilité, traçabilité, mise à jour)]

---

## 4. Qualité des données

Éléments factuels (détail dans `controles.md`) :
- 3 026 séances retenues, du 02/01/2015 au 26/10/2026. Les 6 séries Yahoo sont bien en EUR.
- Le cours du 27/10/2026 (jour du téléchargement) était intraday : il est écarté. Lors d'un premier téléchargement plus tôt le même jour, la séance du 26/10 manquait encore chez Yahoo pour 4 titres, ce qui montre que la fin de période dépend de l'heure du téléchargement.
- Galp recule de 10,8 % le 26/10/2026, avec un volume environ 3 fois supérieur à la normale et sans dividende détaché. Ce mouvement change nettement son rendement « toute période » : [À VÉRIFIER PAR LE GROUPE : cause de cette baisse (actualité de l'entreprise)].
- 57 séances sans donnée pour le STOXX 50 chez Yahoo (Ascension, Pentecôte, 1er août), 22 pour Eni (15 août, 24 et 31 décembre).
- Variations supérieures à 15 % conservées car réelles (09/03/2020, 09/11/2020, Galp le 22/04/2024).
- Brent disponible jusqu'au 20/10/2026, gaz jusqu'en septembre 2026 (délais de publication).
- Limite : le STOXX 50 est un indice de prix, alors que les actions sont en clôture ajustée (dividendes) ; la comparaison de performance favorise les actions.

Résultat des 5 vérifications manuelles : [À COMPLÉTER PAR LE GROUPE]

---

## 5. Analyse visuel par visuel

Pour chaque visuel : capture d'écran, ce qu'il montre (factuel), interprétation (à rédiger), et décision de gestion qui en découle.

### 5.1 Page 1 - Vue d'ensemble : performance

**Visuel 1.1 - Cours en base 100 (toutes entreprises + STOXX 50)**
[CAPTURE]
Questions à se poser :
- Quels titres font mieux que l'indice sur toute la période ? Et dans chaque période ?
- Les trajectoires des 4 pétroliers sont-elles proches entre elles ? Engie se distingue-t-elle ?
- À quels moments les courbes divergent-elles le plus ? Correspondent-elles à des événements identifiables ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 1.2 - Brent € en base 100**
Questions : le Brent en euros et les actions évoluent-ils dans le même sens ? Y a-t-il des périodes où les actions montent alors que le Brent baisse (ou l'inverse) ? Quel est l'effet du change (comparer avec le Brent en USD) ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 1.3 - Matrice de synthèse**
Questions : le titre le plus rentable est-il aussi le plus risqué ? Le classement par ratio est-il le même que le classement par rendement ?
[À RÉDIGER PAR LE GROUPE]

### 5.2 Page 2 - Sensibilité au pétrole et au gaz

**Visuel 2.1 - Corrélation glissante 3 mois avec le Brent**
Questions : la corrélation est-elle stable ? Comment évolue-t-elle pendant le krach de mars 2020 (tous les actifs chutent ensemble) et pendant la crise du gaz ? Engie a-t-elle une corrélation différente des pétroliers ? Quelles conséquences pour un gérant qui utiliserait ces titres comme « pari sur le pétrole » ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 2.2 - Brent € et gaz € en base 100 (mensuel)**
Questions : les deux chocs sont-ils simultanés ? Lequel est le plus violent en proportion ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 2.3 - Bêta Brent par période**
Questions : quel titre réagit le plus au pétrole ? Le bêta change-t-il de signe ou d'ampleur selon la période ? Un bêta faible signifie-t-il un titre « sans risque » ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 2.4 - Carte de chaleur : corrélations Brent et gaz**
Questions : la corrélation au gaz est-elle significative, alors que l'on dispose de peu de mois ? Pourquoi un énergéticien pourrait-il souffrir d'une hausse du gaz ?
[À RÉDIGER PAR LE GROUPE]

### 5.3 Page 3 - Rendement / risque par période

**Visuel 3.1 - Nuage rendement annualisé / volatilité**
Questions : quels titres sont en haut à gauche (meilleur couple) ? Les points se déplacent-ils beaucoup d'une période à l'autre ? Le STOXX 50 est-il dominé ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 3.2 - Drawdown courant**
Questions : quelle a été la perte maximale de chaque titre ? Combien de temps a-t-il fallu pour revenir au plus haut ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 3.3 - Bêta STOXX 50 et bêta Brent**
Questions : ces titres sont-ils plutôt exposés au marché ou au pétrole ? Ajouter un titre énergie au portefeuille augmente-t-il ou réduit-il son risque de marché ?
[À RÉDIGER PAR LE GROUPE]

**Visuel 3.4 - Ratio rendement/volatilité par période**
Questions : un même titre est-il le meilleur dans toutes les périodes ? Que choisir « aujourd'hui » ?
[À RÉDIGER PAR LE GROUPE]

### 5.4 Page 4 - Fiche entreprise (extraction)

[CAPTURE d'une fiche] Montrer un exemple d'usage : [À RÉDIGER PAR LE GROUPE]

---

## 6. Fonctionnalités du tableau de bord

| Fonctionnalité | Où | Ce qu'elle apporte |
| --- | --- | --- |
| Segments Période / Dates / Entreprise synchronisés | Pages 1 à 3 | Toutes les mesures se recalculent sur la sélection |
| Mesures dynamiques (base 100, drawdown, corrélations) | Partout | La base 100 et le drawdown repartent du début de la période choisie |
| Filtrage croisé et interactions modifiées | Pages 2 et 3 | Les matrices par période restent complètes |
| Extraction (drillthrough) | Page 4 | Détail d'un titre en conservant les filtres |
| Info-bulles | Page 2 | Nombre de séances derrière chaque corrélation |
| Signets / navigation | [si réalisé] | [À COMPLÉTER] |

---

## 7. Limites et pistes d'amélioration

Limites factuelles :
- 5 titres seulement, sans BP ni Shell (cotés à Londres en GBP, ce qui aurait demandé une conversion de devise de plus).
- Indice de prix contre actions en rendement total.
- Gaz : prix mondial UE du FMI, mensuel, et non le TTF néerlandais quotidien (non disponible gratuitement en série longue sur FRED).
- Corrélation et bêta ne sont pas des liens de causalité. Ils sont instables et sensibles à la fenêtre choisie (3 mois).
- Pas de taux sans risque dans le ratio rendement/volatilité.
- Décalage horaire : le prix spot du Brent est relevé à Londres et les clôtures sont continentales ; l'écart est faible mais non nul.

[À RÉDIGER PAR LE GROUPE : pistes (ajout de BP/Shell, TTF, données de résultats d'entreprises, prévisions...)]

---

## 8. Conclusion

[À RÉDIGER PAR LE GROUPE : réponse argumentée à la question métier, recommandation de gestion par période, avec les chiffres du tableau de bord]

---

## Annexe A - Déclaration d'usage de l'IA

[À RÉDIGER PAR LE GROUPE à partir de `journal_ia.md` : outil utilisé, ce qui a été produit par l'IA, ce que le groupe a vérifié, modifié et rédigé lui-même]

## Annexe B - Rapport de contrôle qualité

Reprendre `controles.md`.

## Annexe C - Mesures DAX

Reprendre `mesures_dax.md` (ou les principales mesures).

## Annexe D - Arborescence du projet et reproductibilité

Voir `a_lire.txt`.
