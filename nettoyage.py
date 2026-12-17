"""
Étape 2 - Nettoyage et modèle en étoile.

Entrée  : data/raw/ (fichiers listés dans data/raw/manifeste.json)
Sorties : data/clean/dim_date.csv, dim_entreprise.csv, fact_cours.csv,
          fact_matieres_premieres.csv  +  controles.md (contrôle qualité)

Choix de nettoyage (détaillés dans controles.md) :
  1. Calendrier commun = jours où au moins 3 des 5 actions ont coté.
     Le STOXX 50 de Yahoo n'est pas pris comme référence car il lui manque
     des jours où l'indice est pourtant calculé (Ascension, Pentecôte, 1er août).
  2. Fin des données = dernière séance où les 6 séries Yahoo ont une clôture
     valide, antérieure au jour du téléchargement (on écarte le cours intraday).
  3. Un cours manquant sur une séance commune est reporté depuis la veille
     (max. 5 séances) et signalé (valeur_reportee = 1). Le rendement du jour
     est alors laissé VIDE, ainsi que celui du lendemain, pour ne jamais
     comparer un rendement d'un jour avec un rendement de plusieurs jours.
  4. Brent et change USD/EUR (calendrier américain) : même règle de report.
     Brent en euros = Brent USD / (USD pour 1 EUR).
  5. Gaz (mensuel) : la valeur du mois est recopiée sur chaque séance du mois.
     Aucune valeur n'est prolongée au-delà de la dernière observation publiée.

Usage : python nettoyage.py   (après acquisition.py)
"""

import json
import sys
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=FutureWarning)

RACINE = Path(__file__).parent
DOSSIER_RAW = RACINE / "data" / "raw"
DOSSIER_CLEAN = RACINE / "data" / "clean"
DATE_DEBUT = pd.Timestamp("2015-01-01")
REPORT_MAX = 5          # nombre maximal de séances de report d'un cours manquant
SEUIL_COTATION = 3      # nb minimal d'actions cotées pour retenir une séance

# Bornes des périodes (date de début incluse). Justification dans controles.md.
PERIODES = [
    ("Pré-Covid", "2015-01-01"),          # jusqu'au pic du STOXX 50 du 19/02/2020
    ("Covid", "2020-02-20"),              # krach puis reprise, gaz encore bas
    ("Crise énergétique", "2021-07-01"),  # gaz UE > 12 $/MMBtu (x3 vs pré-Covid)
    ("Post-crise", "2023-05-01"),         # gaz revenu vers 10 $/MMBtu
]

ENTREPRISES = [
    # ticker, nom, pays, bourse, type, activité principale
    ("TTE.PA", "TotalEnergies", "France", "Euronext Paris", "Action",
     "Major intégrée pétrole et gaz (exploration-production, raffinage, GNL, électricité)"),
    ("ENGI.PA", "Engie", "France", "Euronext Paris", "Action",
     "Énergéticien : production d'électricité, réseaux et commercialisation de gaz"),
    ("ENI.MI", "Eni", "Italie", "Borsa Italiana (Milan)", "Action",
     "Major intégrée pétrole et gaz (exploration-production, raffinage, chimie)"),
    ("REP.MC", "Repsol", "Espagne", "BME (Madrid)", "Action",
     "Pétrolier intégré (exploration-production, raffinage, distribution)"),
    ("GALP.LS", "Galp Energia", "Portugal", "Euronext Lisbonne", "Action",
     "Pétrolier intégré (production au Brésil, raffinage, distribution)"),
    ("^STOXX50E", "EURO STOXX 50", "Zone euro", "STOXX", "Indice",
     "Indice de référence : 50 grandes capitalisations de la zone euro (indice de prix)"),
]
ACTIONS = [e[0] for e in ENTREPRISES if e[4] == "Action"]
INDICE = "^STOXX50E"


def lire_manifeste():
    with open(DOSSIER_RAW / "manifeste.json", encoding="utf-8") as f:
        return json.load(f)


def lire_yahoo(manifeste, ticker):
    df = pd.read_csv(DOSSIER_RAW / manifeste["fichiers"][ticker]["fichier"],
                     parse_dates=["date"], index_col="date")
    return df


def lire_fred(manifeste, serie):
    df = pd.read_csv(DOSSIER_RAW / manifeste["fichiers"][serie]["fichier"],
                     parse_dates=["observation_date"], index_col="observation_date")
    s = pd.to_numeric(df[serie], errors="coerce")  # FRED code parfois les vides "."
    return s[s.index >= DATE_DEBUT]


def reporter(serie, calendrier):
    """Aligne une série sur le calendrier, reporte au plus REPORT_MAX séances,
    sans jamais prolonger au-delà de la dernière observation réelle."""
    observee = serie.dropna()
    alignee = observee.reindex(calendrier)
    reportee = alignee.ffill(limit=REPORT_MAX)
    reportee[reportee.index > observee.index.max()] = np.nan
    flag = alignee.isna() & reportee.notna()
    return reportee, flag


def rendement_propre(prix, flag):
    """Rendement simple jour/jour, vidé si le jour ou la veille est reporté/absent."""
    r = prix.pct_change(fill_method=None)
    invalide = flag | flag.shift(1, fill_value=False) | prix.isna() | prix.shift(1).isna()
    return r.mask(invalide)


def periode_de(d):
    nom = PERIODES[0][0]
    for libelle, debut in PERIODES:
        if d >= pd.Timestamp(debut):
            nom = libelle
    return nom


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    DOSSIER_CLEAN.mkdir(parents=True, exist_ok=True)
    manifeste = lire_manifeste()
    jour_telechargement = pd.Timestamp(manifeste["date_telechargement"][:10])

    # ---------- Cours ----------
    brut = {t: lire_yahoo(manifeste, t) for t in ACTIONS + [INDICE]}
    nb_cotees = pd.concat([brut[t]["cloture_ajustee"].dropna().rename(t) for t in ACTIONS],
                          axis=1, sort=True).notna().sum(axis=1)
    seances = nb_cotees[nb_cotees >= SEUIL_COTATION].index
    seances = seances[(seances >= DATE_DEBUT) & (seances < jour_telechargement)]
    # dernière séance où les 6 séries ont une clôture valide
    derniere_commune = min(brut[t]["cloture_ajustee"].dropna().index.max()
                           for t in brut)
    derniere_commune = max(d for d in seances if d <= derniere_commune and
                           all(d in brut[t]["cloture_ajustee"].dropna().index for t in brut))
    seances = seances[seances <= derniere_commune]

    lignes, stats_cours = [], {}
    for t in ACTIONS + [INDICE]:
        df = brut[t]
        prix, flag = reporter(df["cloture_ajustee"], seances)
        cloture, _ = reporter(df["cloture"], seances)
        volume = df["volume"].reindex(seances)
        r = rendement_propre(prix, flag)
        out = pd.DataFrame({
            "date": seances, "ticker": t,
            "cloture_ajustee": prix.values.round(6), "cloture": cloture.values.round(6),
            "volume": volume.astype("Int64").values, "rendement_jour": r.values.round(8),
            "valeur_reportee": flag.astype(int).values,
        })
        lignes.append(out)
        rr = df["cloture_ajustee"].pct_change(fill_method=None)
        stats_cours[t] = {
            "brut_lignes": len(df),
            "brut_cloture_vide": int(df["cloture_ajustee"].isna().sum()),
            "brut_volume_zero": int((df["volume"] == 0).sum()),
            "absentes_du_calendrier": int(flag.sum() + prix.isna().sum()),
            "reportees": int(flag.sum()),
            "dates_absentes": [d.strftime("%d/%m/%Y") for d in seances[flag.values | prix.isna().values]],
            "rendements_vides": int(r.isna().sum()),
            "gros_mouvements": {d.strftime("%d/%m/%Y"): round(v * 100, 1)
                                for d, v in rr[rr.abs() > 0.15].items()},
            "dividendes": int((df.get("dividende", pd.Series(dtype=float)) > 0).sum()),
        }
    fact_cours = pd.concat(lignes, ignore_index=True)
    fact_cours = fact_cours[fact_cours["cloture_ajustee"].notna()]

    # ---------- Matières premières ----------
    brent_usd_brut = lire_fred(manifeste, "DCOILBRENTEU")
    change_brut = lire_fred(manifeste, "DEXUSEU")
    gaz_brut = lire_fred(manifeste, "PNGASEUUSDM")

    brent_usd, flag_brent = reporter(brent_usd_brut, seances)
    usd_par_eur, flag_change = reporter(change_brut, seances)
    brent_eur = brent_usd / usd_par_eur
    flag_brent_eur = flag_brent | flag_change

    # gaz : moyenne mensuelle FMI en USD, convertie avec le change moyen du mois
    change_mensuel = change_brut.dropna().resample("MS").mean()
    gaz_eur_mensuel = (gaz_brut / change_mensuel.reindex(gaz_brut.index)).dropna()
    mois = seances.to_period("M").to_timestamp()
    gaz_usd = pd.Series(gaz_brut.reindex(mois).values, index=seances)
    gaz_eur = pd.Series(gaz_eur_mensuel.reindex(mois).values, index=seances)

    fact_mp = pd.DataFrame({
        "date": seances,
        "brent_usd": brent_usd.values.round(4),
        "brent_eur": brent_eur.values.round(4),
        "usd_par_eur": usd_par_eur.values.round(6),
        "gaz_usd_mmbtu": gaz_usd.values.round(4),
        "gaz_eur_mmbtu": gaz_eur.values.round(4),
        "rendement_brent_usd": rendement_propre(brent_usd, flag_brent).values.round(8),
        "rendement_brent_eur": rendement_propre(brent_eur, flag_brent_eur).values.round(8),
        "brent_reporte": flag_brent.astype(int).values,
        "change_reporte": flag_change.astype(int).values,
    })

    # ---------- Dimensions ----------
    fin_calendrier = pd.Timestamp(year=seances.max().year, month=12, day=31)
    jours = pd.date_range(DATE_DEBUT, fin_calendrier, freq="D")
    noms_mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
                 "août", "septembre", "octobre", "novembre", "décembre"]
    noms_jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    ordre_periode = {p[0]: i + 1 for i, p in enumerate(PERIODES)}
    dim_date = pd.DataFrame({"date": jours})
    dim_date["annee"] = jours.year
    dim_date["trimestre"] = "T" + jours.quarter.astype(str)
    dim_date["annee_trimestre"] = jours.year.astype(str) + "-T" + jours.quarter.astype(str)
    dim_date["mois_num"] = jours.month
    dim_date["mois_nom"] = [noms_mois[m - 1] for m in jours.month]
    dim_date["annee_mois"] = jours.strftime("%Y-%m")
    dim_date["mois_index"] = (jours.year - DATE_DEBUT.year) * 12 + jours.month
    dim_date["jour_semaine"] = [noms_jours[d] for d in jours.day_of_week]
    dim_date["jour_semaine_num"] = jours.day_of_week + 1
    dim_date["est_jour_cotation"] = jours.isin(seances).astype(int)
    dim_date["periode"] = [periode_de(d) for d in jours]
    dim_date["periode_ordre"] = dim_date["periode"].map(ordre_periode)

    dim_entreprise = pd.DataFrame(ENTREPRISES, columns=[
        "ticker", "nom", "pays", "bourse", "type", "activite_principale"])
    dim_entreprise["devise"] = [manifeste["fichiers"][t]["devise"] for t in dim_entreprise["ticker"]]

    # ---------- Écriture ----------
    def ecrire(df, nom):
        sortie = df.copy()
        if "date" in sortie:
            sortie["date"] = pd.to_datetime(sortie["date"]).dt.strftime("%Y-%m-%d")
        sortie.to_csv(DOSSIER_CLEAN / nom, index=False, encoding="utf-8")

    ecrire(dim_date, "dim_date.csv")
    ecrire(dim_entreprise, "dim_entreprise.csv")
    ecrire(fact_cours, "fact_cours.csv")
    ecrire(fact_mp, "fact_matieres_premieres.csv")

    ecrire_controles(manifeste, seances, dim_date, dim_entreprise, fact_cours, fact_mp,
                     stats_cours, brut, brent_usd_brut, change_brut, gaz_brut,
                     derniere_commune, jour_telechargement)
    print(f"OK : 4 tables dans {DOSSIER_CLEAN} et controles.md")
    print(f"  séances : {len(seances)} ({seances.min().date()} -> {seances.max().date()})")
    for nom, df in [("dim_date", dim_date), ("dim_entreprise", dim_entreprise),
                    ("fact_cours", fact_cours), ("fact_matieres_premieres", fact_mp)]:
        print(f"  {nom:<25} {len(df):>6} lignes")


def tableau_md(df):
    entete = "| " + " | ".join(df.columns) + " |"
    sep = "| " + " | ".join("---" for _ in df.columns) + " |"
    corps = ["| " + " | ".join(str(v) for v in ligne) + " |" for ligne in df.values]
    return "\n".join([entete, sep] + corps)


def fmt(d):
    return pd.Timestamp(d).strftime("%d/%m/%Y")


def ecrire_controles(manifeste, seances, dim_date, dim_entreprise, fact_cours, fact_mp,
                     stats_cours, brut, brent_usd_brut, change_brut, gaz_brut,
                     derniere_commune, jour_telechargement):
    L = []
    L.append("# Contrôle qualité des données\n")
    L.append(f"Généré automatiquement par `nettoyage.py` le {date.today():%d/%m/%Y}. "
             f"Données brutes téléchargées le {fmt(jour_telechargement)} "
             f"(`data/raw/manifeste.json`).\n")

    L.append("## 1. Tables produites (data/clean/)\n")
    resume = []
    for nom, df in [("dim_date", dim_date), ("dim_entreprise", dim_entreprise),
                    ("fact_cours", fact_cours), ("fact_matieres_premieres", fact_mp)]:
        d = pd.to_datetime(df["date"]) if "date" in df else None
        vides = int(df.isna().sum().sum())
        resume.append([nom, len(df), len(df.columns),
                       fmt(d.min()) if d is not None else "-",
                       fmt(d.max()) if d is not None else "-", vides])
    L.append(tableau_md(pd.DataFrame(resume, columns=[
        "Table", "Lignes", "Colonnes", "Date min", "Date max", "Cellules vides"])))
    L.append("")
    L.append(f"- Calendrier de séances retenu : **{len(seances)} séances** du "
             f"{fmt(seances.min())} au {fmt(seances.max())}.")
    L.append(f"- Dernière séance commune complète : {fmt(derniere_commune)}. Les lignes "
             f"postérieures (dont le cours intraday du {fmt(jour_telechargement)}) sont écartées.")
    L.append("- `dim_date` couvre tous les jours calendaires jusqu'au 31/12 de la dernière "
             "année (exigé par Power BI pour une table de dates continue).\n")

    L.append("### Valeurs vides par colonne\n")
    for nom, df in [("fact_cours", fact_cours), ("fact_matieres_premieres", fact_mp)]:
        v = df.isna().sum()
        v = v[v > 0]
        detail = ", ".join(f"`{c}` : {n}" for c, n in v.items()) or "aucune"
        L.append(f"- **{nom}** : {detail}")
    L.append("\nLes rendements vides sont **volontaires** (jour reporté, lendemain d'un "
             "report, première séance) : les mesures DAX les ignorent. Les cours du Brent "
             "et du gaz sont vides après leur dernière publication (pas d'extrapolation).\n")

    L.append("## 2. Cours Yahoo Finance\n")
    lignes = []
    for t, s in stats_cours.items():
        sous = fact_cours[fact_cours["ticker"] == t]
        lignes.append([t, manifeste["fichiers"][t]["devise"], s["brut_lignes"],
                       s["brut_cloture_vide"], s["brut_volume_zero"], s["reportees"],
                       s["rendements_vides"], len(sous),
                       fmt(sous["date"].min()), fmt(sous["date"].max())])
    L.append(tableau_md(pd.DataFrame(lignes, columns=[
        "Ticker", "Devise", "Lignes brutes", "Clôtures vides (brut)", "Volume = 0 (brut)",
        "Séances reportées", "Rendements vides", "Lignes finales", "Date min", "Date max"])))
    L.append("\n**Devise** : les 6 séries sont déclarées en EUR par Yahoo Finance "
             "(champ `currency`) ; le script d'acquisition s'arrête si ce n'est pas le cas.\n")
    L.append("### Séances absentes chez Yahoo (valeur reportée de la veille)\n")
    for t, s in stats_cours.items():
        if s["dates_absentes"]:
            L.append(f"- **{t}** ({len(s['dates_absentes'])}) : " + ", ".join(s["dates_absentes"]))
    L.append("\nLecture : pour Eni, il s'agit surtout du 15 août et des 24/31 décembre "
             "(Borsa Italiana fermée). Pour le **STOXX 50**, Yahoo n'a pas de données "
             "pour l'Ascension, le lundi de Pentecôte et le 1er août (fête nationale suisse), "
             "alors que l'indice est calculé ces jours-là : c'est une lacune de la source, "
             "neutralisée en laissant ces rendements vides.\n")
    L.append("### Variations journalières supérieures à 15 % (non modifiées)\n")
    for t, s in stats_cours.items():
        if s["gros_mouvements"]:
            L.append(f"- **{t}** : " + ", ".join(f"{d} ({v:+.1f} %)" for d, v in s["gros_mouvements"].items()))
    L.append("\nCes valeurs correspondent à des événements réels (krach Covid de mars 2020, "
             "annonce du vaccin Pfizer le 09/11/2020, découverte pétrolière de Galp en "
             "Namibie en avril 2024) : elles sont conservées. À recouper dans la presse.\n")
    L.append("### Point d'attention : clôture ajustée et indice\n")
    L.append("- `cloture_ajustee` (Adj Close) intègre dividendes et divisions : c'est une "
             "mesure de **rendement total** pour les actions.")
    L.append("- `^STOXX50E` est un **indice de prix** (dividendes non réinvestis). Comparer "
             "la performance d'une action à l'indice avantage donc mécaniquement l'action "
             "(environ 3 % de dividende par an). Le bêta et les corrélations, calculés sur "
             "les variations quotidiennes, ne sont presque pas affectés.")
    L.append("- Yahoo recalcule l'Adj Close à chaque nouveau dividende : des valeurs "
             "téléchargées un autre jour peuvent légèrement différer. Pour un contrôle à la "
             "main, comparer la colonne **Close** (non ajustée des dividendes).\n")

    L.append("## 3. Séries FRED\n")
    lignes = []
    for serie, s in [("DCOILBRENTEU", brent_usd_brut), ("DEXUSEU", change_brut),
                     ("PNGASEUUSDM", gaz_brut)]:
        lignes.append([serie, manifeste["fichiers"][serie]["description"], len(s),
                       int(s.isna().sum()), fmt(s.dropna().index.min()),
                       fmt(s.dropna().index.max())])
    L.append(tableau_md(pd.DataFrame(lignes, columns=[
        "Série", "Description", "Lignes depuis 2015", "Valeurs vides (brut)",
        "Première obs.", "Dernière obs."])))
    L.append("\n- Les valeurs vides du Brent et du change correspondent aux jours fériés "
             "américains/britanniques (Thanksgiving, 4 juillet, Noël...). Sur les séances "
             f"européennes, elles sont reportées : Brent reporté sur "
             f"{int(fact_mp['brent_reporte'].sum())} séances, change sur "
             f"{int(fact_mp['change_reporte'].sum())} séances.")
    L.append("- **Conversion** : `brent_eur = brent_usd / usd_par_eur` (DEXUSEU = nombre "
             "de dollars pour 1 euro).")
    L.append("- **Gaz** : moyenne mensuelle FMI en USD/MMBtu, recopiée sur chaque séance du "
             "mois ; version en euros calculée avec le change moyen du mois. Une corrélation "
             "**quotidienne** avec le gaz n'a pas de sens (série mensuelle) : on utilise une "
             "corrélation mensuelle.")
    L.append("- Décalages de publication : le Brent (EIA) et le gaz (FMI) paraissent avec "
             "retard, la fin de période est donc vide pour ces colonnes.\n")

    L.append("## 4. Périodes (colonne `periode` de dim_date)\n")
    bornes = []
    for i, (nom, debut) in enumerate(PERIODES):
        fin = (pd.Timestamp(PERIODES[i + 1][1]) - pd.Timedelta(days=1)) if i + 1 < len(PERIODES) else None
        nb = int(((dim_date["periode"] == nom) & (dim_date["est_jour_cotation"] == 1)).sum())
        bornes.append([nom, fmt(debut), fmt(fin) if fin is not None else "aujourd'hui", nb])
    L.append(tableau_md(pd.DataFrame(bornes, columns=["Période", "Début", "Fin", "Séances"])))
    L.append("\n- Fin du Pré-Covid : 19/02/2020, plus haut de l'EURO STOXX 50 avant le krach.")
    L.append("- Début de la Crise énergétique : juillet 2021, premier mois où le gaz UE dépasse "
             "12 $/MMBtu (plus de 3 fois sa moyenne 2015-2019) ; il culmine à 70 $ en août 2022.")
    L.append("- Début du Post-crise : mai 2023, gaz revenu vers 10 $/MMBtu.")
    L.append("- **Attention** : le Brent remonte au-dessus de 100 $ en 2026. Le groupe doit "
             "décider s'il faut créer une 5e période (bornes modifiables en tête de "
             "`nettoyage.py`).\n")

    L.append("## 5. Cinq valeurs à vérifier à la main\n")
    L.append("Ouvrir la page indiquée, onglet *Historical Data* (Yahoo) ou bouton *Edit "
             "Graph / table* (FRED), et comparer avec la valeur attendue. Tolérance : "
             "arrondi à 2 décimales.\n")
    verifs = []

    def cours(t, d, col="cloture"):
        return brut[t].loc[pd.Timestamp(d), col]

    verifs.append(["1", "Yahoo", "TTE.PA - Close", "18/03/2020 (creux Covid)",
                   f"{cours('TTE.PA', '2020-03-18'):.2f} EUR",
                   "https://finance.yahoo.com/quote/TTE.PA/history/"])
    verifs.append(["2", "Yahoo", "ENI.MI - Close", "08/03/2022 (pic du Brent)",
                   f"{cours('ENI.MI', '2022-03-08'):.2f} EUR",
                   "https://finance.yahoo.com/quote/ENI.MI/history/"])
    verifs.append(["3", "Yahoo", "^STOXX50E - Close", "19/02/2020 (pic pré-Covid)",
                   f"{cours(INDICE, '2020-02-19'):.2f} points",
                   "https://finance.yahoo.com/quote/%5ESTOXX50E/history/"])
    verifs.append(["4", "FRED", "DCOILBRENTEU", "08/03/2022",
                   f"{brent_usd_brut.loc['2022-03-08']:.2f} USD/baril",
                   "https://fred.stlouisfed.org/series/DCOILBRENTEU"])
    verifs.append(["5", "FRED", "PNGASEUUSDM", "août 2022",
                   f"{gaz_brut.loc['2022-08-01']:.2f} USD/MMBtu",
                   "https://fred.stlouisfed.org/series/PNGASEUUSDM"])
    L.append(tableau_md(pd.DataFrame(verifs, columns=[
        "#", "Site", "Série", "Date", "Valeur attendue", "Lien"])))
    L.append("\nBonus (conversion) : DEXUSEU au 28/09/2022 = "
             f"{change_brut.loc['2022-09-28']:.4f} USD pour 1 EUR "
             "(https://fred.stlouisfed.org/series/DEXUSEU) ; vérifier que "
             "`brent_eur` = `brent_usd` / `usd_par_eur` ce jour-là dans "
             "fact_matieres_premieres.csv.\n")
    L.append("Résultat du contrôle manuel : [À COMPLÉTER PAR LE GROUPE : OK / écart constaté]\n")

    (RACINE / "controles.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
