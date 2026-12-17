# Guide de construction du tableau de bord (Power BI Desktop)

Objectif : répondre à la question métier : *comment les valeurs énergétiques européennes réagissent-elles au Brent et au gaz, et lesquelles offrent le meilleur couple rendement/risque selon les périodes ?*

Le guide est écrit pour Power BI Desktop en français. Les libellés anglais sont donnés entre parenthèses quand ils aident.

> **Version générée** : le projet `dashboard_energie.pbip` contient déjà ce modèle et ces 4 pages (voir `a_lire.txt` pour l'ouvrir). Ce guide reste utile pour trois raisons :
> - comprendre et expliquer à l'oral chaque élément ;
> - modifier le tableau de bord ;
> - le reconstruire à la main si le projet généré ne s'ouvre pas.

---

## Partie A - Construire le modèle

### Étape 1. Régler le fichier AVANT d'importer (important)

1. **Fichier > Options et paramètres > Options**.
2. Section **Fichier actif > Paramètres régionaux** : *Paramètres régionaux pour l'importation* = **Anglais (États-Unis)**.
   > Pourquoi : nos CSV utilisent le point comme séparateur décimal (`61.25`). Avec des paramètres régionaux français, Power BI risque de lire `61250` ou de générer des erreurs.
3. Section **Fichier actif > Chargement des données** : décocher **Date/heure automatique** (*Auto date/time*).
   > Pourquoi : nous avons notre propre table de dates. Sinon Power BI crée des tables cachées et alourdit le fichier.
4. Valider avec OK.

### Étape 2. Importer les 4 CSV (mode Importation)

Pour chaque fichier de `data/clean/` : `dim_date.csv`, `dim_entreprise.csv`, `fact_cours.csv`, `fact_matieres_premieres.csv` :

1. **Accueil > Obtenir les données > Texte/CSV**, puis choisir le fichier.
2. Dans l'aperçu, vérifier : *Origine du fichier* = **65001 : Unicode (UTF-8)** (sinon les accents de « Pré-Covid » s'affichent mal), *Délimiteur* = **Virgule**.
3. Cliquer sur **Transformer les données** (pas « Charger ») pour contrôler les types.

> **Importées, pas liées** : un CSV est toujours chargé en mode *Importation*. Les données sont copiées **dans** le .pbix, donc le fichier s'ouvre sur n'importe quel poste sans les CSV. Seul le bouton *Actualiser* a besoin des CSV au chemin d'origine (voir étape 3 bis).

### Étape 3. Vérifier les types dans Power Query

| Table | Colonne | Type attendu |
| --- | --- | --- |
| toutes | `date` | **Date** (pas Date/Heure) |
| dim_date | `annee`, `mois_num`, `mois_index`, `jour_semaine_num`, `est_jour_cotation`, `periode_ordre` | Nombre entier |
| fact_cours | `cloture_ajustee`, `cloture`, `rendement_jour` | Nombre décimal |
| fact_cours | `volume`, `valeur_reportee` | Nombre entier |
| fact_matieres_premieres | `brent_*`, `usd_par_eur`, `gaz_*`, `rendement_*` | Nombre décimal |
| fact_matieres_premieres | `brent_reporte`, `change_reporte` | Nombre entier |
| dim_entreprise | toutes | Texte |

Contrôle rapide : dans `fact_cours`, la première ligne TTE.PA doit avoir `cloture` = **42.53** (et pas 42525). Les cellules vides de `rendement_jour` doivent apparaître comme `null` : **ne pas les remplacer par 0**, ce serait une fausse donnée.

Ensuite **Fermer et appliquer**.

### Étape 3 bis (conseillé). Rendre l'actualisation portable

Dans Power Query : **Gérer les paramètres > Nouveau paramètre** `DossierDonnees` (Texte), valeur = le chemin du dossier `data\clean\` sur votre poste. Dans chaque requête, étape *Source*, remplacer le chemin écrit en dur par `DossierDonnees & "fact_cours.csv"` (etc.). Sur un autre PC, il suffira de changer la valeur du paramètre pour pouvoir actualiser.

### Étape 4. Relations (vue Modèle)

Créer, ou vérifier si Power BI les a détectées :

| De (côté 1) | Vers (côté *) | Cardinalité | Direction du filtre |
| --- | --- | --- | --- |
| `dim_date[date]` | `fact_cours[date]` | Un-à-plusieurs | Unique |
| `dim_date[date]` | `fact_matieres_premieres[date]` | Un-à-plusieurs | Unique |
| `dim_entreprise[ticker]` | `fact_cours[ticker]` | Un-à-plusieurs | Unique |

Supprimer toute autre relation créée automatiquement (par exemple entre les deux tables de faits).

Puis :
1. Sélectionner `dim_date` > **Outils de table > Marquer comme table de dates**, colonne `date`.
2. Tris : `dim_date[mois_nom]` trié par `mois_num` ; `dim_date[periode]` trié par `periode_ordre` ; `dim_date[jour_semaine]` trié par `jour_semaine_num` (**Outils de colonne > Trier par colonne**).
3. Masquer (clic droit > *Masquer dans la vue rapport*) les colonnes techniques : `fact_cours[date]`, `fact_cours[ticker]`, `fact_matieres_premieres[date]`, `periode_ordre`, `mois_index`. Les segments et axes doivent toujours utiliser **les colonnes des dimensions**.
4. Désactiver la synthèse automatique : `annee`, `mois_num`, etc. > *Synthèse* = **Ne pas synthétiser**.

> À dire à l'oral : c'est un **modèle en étoile**. Les deux tables de faits (cours, matières premières) sont filtrées par des dimensions communes, et `dim_date` sert de pont entre les actions et le Brent : filtrer une période filtre les deux en même temps.

### Étape 5. Créer les mesures

1. **Accueil > Entrer des données**, nommer la table `Mesures`, charger (une colonne vide).
2. Sélectionner `Mesures` > **Nouvelle mesure**, puis copier chaque mesure de `mesures_dax.md` **dans l'ordre** (les mesures de base d'abord).
3. Régler le format indiqué sous chaque mesure (**Outils de mesure > Format**).
4. Supprimer la colonne vide de `Mesures` : la table passe en tête de liste avec une icône de calculatrice.
5. **Vérifier** : créer une matrice provisoire (lignes = `dim_entreprise[ticker]`, colonnes = `dim_date[periode]`, valeurs = Rendement période, Volatilité annualisée) et comparer avec `valeurs_reference.md`.

---

## Partie B - Les pages du tableau de bord

Charte : une couleur fixe par entreprise, la même sur toutes les pages (**Format > Couleurs des données**). Palette vérifiée pour les daltonismes courants :

| Série | Couleur |
| --- | --- |
| TotalEnergies | `#2A78D6` (bleu) |
| Eni | `#EB6834` (orange) |
| Engie | `#1BAF7A` (vert d'eau) |
| Galp Energia | `#EDA100` (jaune) |
| Repsol | `#E87BA4` (rose) |
| EURO STOXX 50 | `#7A7974` (gris : c'est la référence, pas un concurrent) |
| Brent € | `#3D3D3A` (gris foncé) |
| Gaz € | `#6250D6` (violet) |

Les couleurs claires (jaune, rose, vert d'eau) contrastent peu avec le fond blanc. Gardez la légende visible et une matrice de chiffres sur chaque page. Pas de graphique à deux axes : comparez des séries d'unités différentes en base 100.

### Segments communs (synchronisés sur les pages 1 à 3)

| Segment | Champ | Style | Remarque |
| --- | --- | --- | --- |
| Période | `dim_date[periode]` | Mosaïque (boutons) | Sélection unique désactivée : on peut cumuler |
| Dates | `dim_date[date]` | Entre (curseur) | Affine à l'intérieur d'une période |
| Entreprise | `dim_entreprise[nom]` | Liste avec cases | Inclut l'EURO STOXX 50 comme point de comparaison |

**Affichage > Synchroniser les segments** : cocher *Synchroniser* et *Visible* pour les pages 1, 2 et 3.

### Page 1 - « Vue d'ensemble : performance »

Question : *qui a le plus rapporté, et le pétrole explique-t-il ces écarts ?*

| # | Visuel | Champs | Pourquoi |
| --- | --- | --- | --- |
| 1 | Graphique en courbes | Axe X : `dim_date[date]` ; Y : `Cours base 100` ; Légende : `dim_entreprise[nom]` | Compare les trajectoires depuis le début de la sélection |
| 2 | Graphique en courbes (sous le 1, même largeur) | Axe X : `dim_date[date]` ; Y : `Brent € base 100` | Met en regard le pétrole, sur la même échelle base 100 |
| 3 | Matrice | Lignes : `dim_entreprise[nom]` ; Valeurs : Rendement période, Rendement annualisé, Volatilité annualisée, Drawdown max, Ratio rendement/volatilité | Tableau de synthèse ; mise en forme conditionnelle (échelle de couleurs) sur le ratio |
| 4 | 4 cartes | `Rendement Brent € période`, `Volatilité Brent € annualisée`, `Meilleur ratio (entreprise)`, `Brent € (moyenne)` | Chiffres clés lisibles en 3 secondes |

Interactions :
- Cliquer sur une entreprise dans la matrice met sa courbe en surbrillance dans le visuel 1 (comportement par défaut).
- **Format > Modifier les interactions** : depuis la matrice, mettre *Aucune* sur les cartes Brent (elles ne dépendent pas de l'entreprise).
- Visuel 1 : activer **Analyse > Ligne constante = 100** (repère de départ).

### Page 2 - « Sensibilité au pétrole et au gaz »

Question : *quels titres suivent le Brent, de combien, et est-ce stable dans le temps ?*

| # | Visuel | Champs | Pourquoi |
| --- | --- | --- | --- |
| 1 | Graphique en courbes | X : `dim_date[date]` ; Y : `Corrélation Brent glissante 3 mois` ; Légende : `dim_entreprise[nom]` | Montre si le lien avec le pétrole se renforce ou se casse selon les crises. Ligne constante à 0 |
| 2 | Graphique en courbes | X : `dim_date[annee_mois]` ; Y : `Brent € base 100` et `Gaz € base 100` | Contexte : les deux chocs (gaz 2021-2022, pétrole 2022 et 2026) sur **un seul axe**, en base 100. Pas de graphique à deux axes, qui fausserait la comparaison |
| 3 | Histogramme groupé | X : `dim_entreprise[nom]` ; Y : `Bêta Brent` ; Légende : `dim_date[periode]` | De combien chaque titre bouge pour 1 % de Brent, période par période |
| 4 | Matrice (carte de chaleur) | Lignes : `dim_entreprise[nom]` ; Colonnes : `dim_date[periode]` ; Valeur : `Corrélation Brent (période)` puis `Corrélation mensuelle gaz` | Vue compacte ; couleurs divergentes (rouge négatif, blanc 0, vert positif) |

Interactions :
- Pour les visuels 3 et 4, qui ont déjà la période en axe, **Modifier les interactions** : segment *Période* -> *Aucune*. Le segment *Dates* reste actif.
- Cliquer sur une période dans la légende du visuel 3 filtre le visuel 1.
- Info-bulle du visuel 1 : ajouter `Nombre de séances` pour signaler les fenêtres trop courtes.

### Page 3 - « Rendement / risque par période »

Question : *quel titre offre le meilleur couple rendement/risque, et cela dépend-il de la période ?*

| # | Visuel | Champs | Pourquoi |
| --- | --- | --- | --- |
| 1 | Nuage de points | Détails : `dim_entreprise[nom]` ; X : `Volatilité annualisée` ; Y : `Rendement annualisé` ; Taille : `Drawdown max` (en valeur absolue, voir note) | Le graphique central : en haut à gauche = meilleur couple. Changer de période avec le segment fait bouger les points |
| 2 | Graphique en aires | X : `dim_date[date]` ; Y : `Drawdown courant` ; Légende : `dim_entreprise[nom]` | Courbe « sous l'eau » : profondeur et durée des pertes |
| 3 | Histogramme groupé | X : `dim_entreprise[nom]` ; Y : `Bêta STOXX 50`, `Bêta Brent` | Risque de marché ou risque pétrole ? Ligne constante à 1 |
| 4 | Matrice | Lignes : `dim_entreprise[nom]` ; Colonnes : `dim_date[periode]` ; Valeur : `Ratio rendement/volatilité` | Classement par période ; icônes ou barres de données |

Notes :
- Taille du nuage : mesure `Drawdown max (abs)`, car une taille ne peut pas être négative.
- Nuage de points : **Analyse > Ligne de tendance** (facultatif), et étiquettes de catégorie activées.
- Visuel 4 : segment *Période* -> *Aucune* (comme en page 2).

### Page 4 - « Fiche entreprise » (page d'extraction / drillthrough)

Question : *que retenir pour un titre précis ?*

1. Créer la page, puis dans **Visualisations > Extraction (Drillthrough)** déposer `dim_entreprise[nom]`. Laisser *Conserver tous les filtres* activé : la période choisie ailleurs est conservée.
2. Contenu :
   - Carte multiligne : `nom`, `pays`, `bourse`, `activite_principale` (depuis `dim_entreprise`).
   - Cartes (ou visuel *Carte (nouveau)*) : Rendement période, Volatilité annualisée, Drawdown max, Ratio, Bêta STOXX 50, Bêta Brent, Corrélation Brent (période).
   - Courbe `Cours base 100` + `Brent € base 100` sur le même axe (graphique en courbes à 2 mesures, sans légende).
   - Courbe `Corrélation Brent glissante 3 mois`.
3. Utilisation : sur les pages 1 à 3, **clic droit sur une entreprise > Extraire > Fiche entreprise**. Le bouton *Retour* est ajouté automatiquement.

### Fonctionnalités d'interactivité à montrer (et à citer dans le rapport)

- Segments synchronisés entre pages ; segment de dates « Entre ».
- Filtrage et surbrillance croisés, interactions modifiées volontairement (page 2, page 3).
- Extraction (drillthrough) vers la fiche entreprise.
- **Signets + boutons** (facultatif) : un signet par période (« Covid », « Crise énergétique »...), et des boutons de navigation en haut de chaque page (**Insérer > Boutons > Navigateur > Navigateur de pages**).
- Info-bulles enrichies (`Nombre de séances`).
- Page d'accueil ou zone de texte « Comment lire ce tableau de bord » (facultatif mais apprécié).

---

## Partie C - Avant de rendre le fichier

- [ ] Les mesures de la matrice provisoire correspondent à `valeurs_reference.md`.
- [ ] Les accents s'affichent correctement (Pré-Covid, Crise énergétique).
- [ ] Le fichier s'ouvre sur un autre PC **sans les CSV** (les visuels s'affichent ; seul *Actualiser* échouerait sans le paramètre `DossierDonnees`).
- [ ] Chaque visuel a un titre qui pose une question ou donne l'unité (« Base 100 au début de la sélection »).
- [ ] La source est indiquée en bas de chaque page : « Sources : Yahoo Finance, FRED (EIA, Fed, FMI) ; données au 26/10/2026 ».
- [ ] Taille du .pbix raisonnable (quelques Mo) : on n'importe pas `data/raw/`.
