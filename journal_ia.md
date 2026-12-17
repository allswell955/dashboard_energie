# Journal d'usage de l'IA

Document de travail pour rédiger la **déclaration d'usage de l'IA** (annexe du rapport). Il liste précisément ce que l'IA a produit, les choix qu'elle a faits, et les contrôles que le groupe doit réaliser lui-même.

- **Outil** : Claude Code (modèle Claude Opus 5.5, Anthropic), assistant en ligne de commande qui peut écrire et exécuter des scripts sur le poste.
- **Date de la session** : 27/10/2026.
- **Consigne donnée par le groupe** : acquisition, nettoyage, mesures DAX, guide de construction et documentation, **sans** interprétation des résultats.
  - Dans un premier temps, le groupe ne voulait pas de fichier Power BI.
  - Dans un second temps, il a demandé à l'IA de générer aussi le tableau de bord : projet `dashboard_energie.pbip`, 4 pages et 36 visuels.
  - **À déclarer explicitement** : la structure du tableau de bord (choix des visuels, mise en page, couleurs) a été produite par l'IA.
- Au cours de la session, l'IA a lancé un second agent IA pour **relire de façon critique** les mesures DAX. Il a trouvé 2 erreurs, corrigées depuis (voir section 3).

---

## 1. Ce que l'IA a produit

| Fichier | Contenu | Exécuté et testé par l'IA ? |
| --- | --- | --- |
| `acquisition.py` | Téléchargement Yahoo Finance (6 tickers) et FRED (3 séries), contrôle de la devise, fichiers horodatés, `manifeste.json` | Oui, 2 exécutions réussies le 27/10/2026 |
| `nettoyage.py` | Calendrier commun, report des valeurs manquantes, rendements, conversion du Brent en €, gaz mensuel, périodes, modèle en étoile, `controles.md` | Oui |
| `verification_mesures.py` | Recalcul en Python des indicateurs, avec les mêmes définitions que le DAX | Oui |
| `data/raw/*`, `data/clean/*` | Données brutes et tables propres (générées par les scripts) | Oui |
| `controles.md` | Rapport de contrôle qualité (généré automatiquement) | Oui |
| `valeurs_reference.md` | Valeurs attendues des mesures (généré) | Oui |
| `mesures_dax.md` | 23 mesures DAX commentées, avec « pour qui / quand » | **Non** : le DAX n'a pas pu être exécuté hors de Power BI. Relu par un second agent, puis vérification prévue par comparaison avec `valeurs_reference.md` |
| `guide_dashboard.md` | Import, types, relations, 4 pages, interactions | **Non** : non testé dans Power BI Desktop |
| `generer_pbip.py` et `dashboard_energie.pbip` (+ dossiers `.SemanticModel`, `.Report`) | Projet Power BI : modèle (tables, relations, 23 mesures recopiées de `mesures_dax.md`) et rapport de 4 pages. Thème de base `ressources/CY25SU12.json` copié d'un exemple officiel Microsoft (dépôt `microsoft/fabric-samples`) | **Partiellement** : les 47 fichiers JSON sont conformes aux schémas officiels Microsoft et tous les champs référencés existent dans le modèle. Power BI Desktop n'étant pas installé sur le poste de l'IA, le projet **n'a jamais été ouvert** : à tester par le groupe |
| `rapport_squelette.md` | Structure du rapport, parties factuelles, questions à se poser | Sans objet |
| `a_lire.txt`, `requirements.txt` | Mode d'emploi, dépendances | Installation testée dans un environnement virtuel (Python 3.14) |

## 2. Choix faits par l'IA (que le groupe doit valider et savoir justifier)

1. **Bornes des périodes** (fondées sur les données, voir `controles.md` section 4) : Pré-Covid jusqu'au 19/02/2020 (plus haut du STOXX 50), Covid jusqu'au 30/06/2021, Crise énergétique du 01/07/2021 au 30/04/2023 (gaz UE au-dessus de 12 $/MMBtu), Post-crise ensuite. **Choix discutable** : le Brent dépasse à nouveau 100 $ en 2026.
2. **Calendrier** : une séance est retenue si au moins 3 des 5 actions ont coté. Le STOXX 50 de Yahoo n'est pas utilisé comme calendrier de référence, car il lui manque des jours.
3. **Valeurs manquantes** : report de la veille sur 5 séances au maximum. Le rendement est mis à **vide** le jour reporté et le lendemain.
4. **Coupure** à la dernière séance où les 6 séries ont une clôture, antérieure au jour du téléchargement (le cours intraday est écarté).
5. **Clôture ajustée** (dividendes inclus) pour les rendements.
6. **Brent en euros** pour les corrélations et les bêtas.
7. **Annualisation** sur 252 séances ; rendement annualisé sur 365 jours calendaires.
8. **Corrélation glissante** sur 3 mois calendaires, avec au moins 30 paires.
9. **Gaz** : corrélation mensuelle sur les moyennes mensuelles (et non quotidienne).
10. **Ratio rendement/volatilité** sans taux sans risque.
11. Choix des **colonnes descriptives** de `dim_entreprise` (pays, bourse, activité principale) : rédigées par l'IA à partir de ses connaissances générales, **à vérifier** (voir 4.3).

## 3. Problèmes de données signalés par l'IA (aucun n'a été contourné en silence)

- Les 6 tickers existent et sont en EUR. Les 3 séries FRED sont téléchargeables sans clé API.
- ^STOXX50E (Yahoo) : 57 séances absentes (Ascension, Pentecôte, 1er août, 24 et 31/12), alors que l'indice est calculé ces jours-là. Les rendements correspondants sont laissés vides.
- ENI.MI : 22 séances absentes (15 août, 24 et 31/12).
- GALP.LS : une clôture vide le 26/10/2026 au premier téléchargement. Lors du premier passage, la séance du 26/10 manquait pour 4 titres ; elle était disponible au second.
- Galp : -10,8 % le 26/10/2026 (cause non vérifiée par l'IA).
- Brent publié jusqu'au 20/10/2026 seulement, gaz jusqu'en septembre 2026.
- Le STOXX 50 est un indice de prix, alors que les actions sont en clôture ajustée : la comparaison de performance est biaisée en faveur des actions.
- Mesures DAX corrigées après relecture : la fenêtre de la corrélation glissante est désormais calée sur la dernière séance, et non sur le calendrier ; *Nombre de séances* exclut maintenant les jours reportés.

## 4. Contrôles que le groupe DOIT faire

### 4.1 Données
- [ ] Faire les **5 vérifications manuelles** de `controles.md` (section 5) sur Yahoo Finance et FRED, et noter le résultat.
- [ ] Ouvrir 2 ou 3 CSV de `data/raw/` et comparer quelques lignes au hasard avec le site.
- [ ] Vérifier que les mouvements de plus de 15 % (`controles.md`) correspondent bien à des événements réels (presse), ainsi que la baisse de Galp du 26/10/2026.
- [ ] Vérifier les définitions des séries sur les pages FRED (unités, source d'origine EIA, Fed, FMI).

### 4.2 Mesures et tableau de bord
- [ ] Après création des mesures, comparer **au moins 10 valeurs** avec `valeurs_reference.md` (plusieurs entreprises, plusieurs périodes, dont les bêtas et les corrélations).
- [ ] Vérifier qu'une courbe en base 100 démarre bien à 100 quand on change de période.
- [ ] Recalculer à la main (Excel) au moins un indicateur simple, par exemple le rendement de TotalEnergies sur la période Covid, à partir de `fact_cours.csv`.
- [ ] Vérifier le temps de calcul des mesures lourdes (drawdown, corrélation glissante).

- [ ] Ouvrir `dashboard_energie.pbip`, actualiser, et vérifier **chaque visuel** : il s'affiche, le titre correspond au contenu, les couleurs sont cohérentes d'une page à l'autre.
- [ ] Tester les interactions : segments synchronisés entre les pages 1 à 3, extraction vers la fiche entreprise (clic droit > Extraire), et segment Période sans effet sur les matrices par période.
- [ ] Enregistrer en `.pbix`, fermer, puis rouvrir le `.pbix` **sur un autre poste** sans les CSV.
- [ ] Modifier ou compléter le tableau de bord vous-mêmes là où c'est pertinent, et le déclarer.

### 4.3 Contenu rédactionnel
- [ ] Vérifier les descriptions d'activité des 5 entreprises (rapports annuels ou sites officiels).
- [ ] Relire et reformuler les définitions des indicateurs avec vos propres mots, et ajouter les références de cours.
- [ ] Discuter et valider (ou modifier) les bornes des périodes.
- [ ] **Rédiger vous-mêmes** toutes les parties `[À RÉDIGER PAR LE GROUPE]` : interprétations, conclusion, recommandations. L'IA n'a écrit aucune conclusion sur les résultats.

### 4.4 Compréhension (pour l'oral)
- [ ] Chaque membre sait expliquer : le modèle en étoile, pourquoi la clôture ajustée, pourquoi le Brent en euros, le traitement des jours fériés, la différence entre corrélation et bêta, et ce que fait `ALLSELECTED` dans la base 100.

## 5. Proposition de déclaration (à adapter)

> Nous avons utilisé l'assistant Claude Code (Anthropic) pour :
> - écrire les scripts Python d'acquisition et de nettoyage des données ;
> - écrire les mesures DAX ;
> - générer une première version du tableau de bord Power BI (modèle et 4 pages), au format projet Power BI.
>
> Nous avons :
> - exécuté et vérifié les scripts ;
> - contrôlé manuellement [N] valeurs par rapport aux sites sources ;
> - comparé les mesures DAX à des valeurs de référence calculées indépendamment ;
> - ouvert et testé le tableau de bord dans Power BI Desktop, puis [modifications apportées par le groupe].
>
> Les interprétations, l'analyse et les conclusions de ce rapport sont rédigées par le groupe.
