# Valeurs énergétiques européennes, pétrole et gaz (Power BI)

Tableau de bord Power BI qui compare TotalEnergies, Engie, Eni, Repsol et Galp à l'EURO STOXX 50, au Brent et au gaz européen, de 2015 à octobre 2026. L'analyse est découpée en quatre périodes : Pré-Covid, Covid, Crise énergétique et Post-crise.

## Ouvrir le tableau de bord

Prérequis : Power BI Desktop (janvier 2026 ou plus récent) et une connexion Internet.

1. Télécharger le dépôt : **Code > Download ZIP**, puis clic droit sur le ZIP > **Extraire tout** (ne pas ouvrir les fichiers depuis l'intérieur du ZIP). On peut aussi faire `git clone`.
2. Ouvrir `dashboard_energie.pbip` dans Power BI Desktop.
3. Cliquer sur **Accueil > Actualiser**. Les données sont lues directement dans ce dépôt (`data/clean/`).
   La première fois, choisir **Anonyme** puis **Se connecter**.
4. Pour obtenir un fichier autonome avec les données : **Fichier > Enregistrer sous > Fichier Power BI (*.pbix)**.

La page « 4. Fiche entreprise » s'ouvre par un clic droit sur une entreprise, puis **Extraire**.

En haut à droite de chaque page, une carte indique l'état des données : la plage de dates chargée, ou « Aucune donnée chargée » s'il faut actualiser.

## Dépannage : le tableau de bord est vide

| Symptôme | Cause | Solution |
|---|---|---|
| Erreur à l'ouverture, ou rapport introuvable | Le `.pbip` a été ouvert depuis l'intérieur du ZIP | Clic droit sur le ZIP > **Extraire tout**, puis ouvrir `dashboard_energie.pbip` dans le dossier extrait |
| « Aucune donnée chargée » en haut à droite | Le modèle n'a pas été actualisé | **Accueil > Actualiser** |
| Une fenêtre demande comment se connecter à `raw.githubusercontent.com` | Première connexion à GitHub | Choisir **Anonyme**, puis **Se connecter** (ne pas fermer la fenêtre) |
| Erreur d'accès pendant l'actualisation | Réseau qui bloque GitHub (école, entreprise) | Tester [ce lien](https://raw.githubusercontent.com/allswell955/dashboard_energie/main/data/clean/dim_entreprise.csv) dans un navigateur. S'il ne s'ouvre pas, passer en mode local : **Transformer les données > Modifier les paramètres > DossierDonnees** = chemin du dossier `data\clean\` extrait (terminé par `\`), puis **Actualiser** |
| Le fichier ne s'ouvre pas ou les pages restent blanches | Power BI Desktop trop ancien | Mettre à jour Power BI Desktop (version de janvier 2026 ou plus récente) depuis le Microsoft Store |

Pour voir l'erreur exacte : **Accueil > Transformer les données**, puis cliquer sur la requête `fact_cours`.

## Contenu

| Élément | Rôle |
|---|---|
| `acquisition.py` | Télécharge les données brutes (Yahoo Finance, FRED) dans `data/raw/` |
| `nettoyage.py` | Construit le modèle en étoile dans `data/clean/` et écrit `controles.md` |
| `verification_mesures.py` | Recalcule en Python les valeurs attendues des mesures (`valeurs_reference.md`) |
| `generer_pbip.py` | Génère le projet Power BI (`dashboard_energie.pbip`) |
| `data/clean/` | Les 4 tables lues par Power BI : `dim_date`, `dim_entreprise`, `fact_cours`, `fact_matieres_premieres` |
| `mesures_dax.md` | Mesures DAX commentées |
| `guide_dashboard.md` | Construction pas à pas du tableau de bord |
| `a_lire.txt` | Notice détaillée (relancer les scripts, travailler hors ligne) |

## Relancer la chaîne de données

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python acquisition.py
.venv\Scripts\python nettoyage.py
.venv\Scripts\python verification_mesures.py
.venv\Scripts\python generer_pbip.py
```

Les chiffres du rapport viennent du téléchargement du 27/10/2026 (données jusqu'au 26/10/2026). Une relance un autre jour donnera des valeurs légèrement différentes.

## Sources

Cours des actions et de l'indice : Yahoo Finance (clôture ajustée). Brent, taux de change EUR/USD et gaz naturel UE : FRED (Federal Reserve Bank of St. Louis). Projet réalisé dans un cadre pédagogique.
