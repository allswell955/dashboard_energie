"""
Calcul des indicateurs en Python, avec EXACTEMENT les mêmes définitions que les
mesures DAX de mesures_dax.md. Sert à vérifier les mesures dans Power BI :
mêmes filtres -> mêmes valeurs (aux arrondis près).

Sortie : valeurs_reference.md
Usage  : python verification_mesures.py   (après nettoyage.py)
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).parent
CLEAN = RACINE / "data" / "clean"
INDICE = "^STOXX50E"


def charger():
    cours = pd.read_csv(CLEAN / "fact_cours.csv", parse_dates=["date"])
    mp = pd.read_csv(CLEAN / "fact_matieres_premieres.csv", parse_dates=["date"])
    dates = pd.read_csv(CLEAN / "dim_date.csv", parse_dates=["date"])
    return cours, mp, dates


def correlation(x, y):
    paires = pd.concat([x, y], axis=1, sort=True).dropna()
    return paires.iloc[:, 0].corr(paires.iloc[:, 1]) if len(paires) >= 30 else np.nan


def beta(y, x):
    paires = pd.concat([y, x], axis=1, sort=True).dropna()
    if len(paires) < 30:  # même seuil que le DAX
        return np.nan
    yy, xx = paires.iloc[:, 0], paires.iloc[:, 1]
    return yy.cov(xx) / xx.var()


def indicateurs(cours, mp, dates, ticker, debut, fin):
    c = cours[(cours.ticker == ticker) & cours.date.between(debut, fin)].set_index("date")
    idx = cours[(cours.ticker == INDICE) & cours.date.between(debut, fin)].set_index("date")
    m = mp[mp.date.between(debut, fin)].set_index("date")
    prix = c.cloture_ajustee
    rendement = prix.iloc[-1] / prix.iloc[0] - 1
    jours = (prix.index[-1] - prix.index[0]).days
    rendement_annuel = (1 + rendement) ** (365 / jours) - 1
    vol = c.rendement_jour.std() * np.sqrt(252)
    drawdown = (prix / prix.cummax() - 1).min()

    # corrélation mensuelle avec le gaz : variation log des moyennes mensuelles
    d = dates.set_index("date")
    moy_c = cours[cours.ticker == ticker].set_index("date").cloture_ajustee \
        .groupby(d.mois_index).mean()
    moy_g = mp.set_index("date").gaz_eur_mmbtu.groupby(d.mois_index).mean()
    mois_sel = d.loc[debut:fin, "mois_index"].unique()
    var_c = np.log(moy_c / moy_c.shift(1)).reindex(mois_sel)
    var_g = np.log(moy_g / moy_g.shift(1)).reindex(mois_sel)
    paires_gaz = pd.concat([var_c, var_g], axis=1).dropna()
    corr_gaz = paires_gaz.iloc[:, 0].corr(paires_gaz.iloc[:, 1]) if len(paires_gaz) >= 12 else np.nan

    return {
        "Rendement période": rendement,
        "Rendement annualisé": rendement_annuel,
        "Volatilité annualisée": vol,
        "Drawdown max": drawdown,
        "Ratio rendement/vol": rendement_annuel / vol,
        "Bêta STOXX 50": beta(c.rendement_jour, idx.rendement_jour),
        "Corrélation Brent": correlation(c.rendement_jour, m.rendement_brent_eur),
        "Bêta Brent": beta(c.rendement_jour, m.rendement_brent_eur),
        "Corr. mensuelle gaz": corr_gaz,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cours, mp, dates = charger()
    fin_donnees = cours.date.max()
    selections = [("Toute la période", dates.date.min(), fin_donnees)]
    for p, g in dates.groupby("periode_ordre"):
        selections.append((g.periode.iloc[0], g.date.min(), min(g.date.max(), fin_donnees)))
    tickers = list(dict.fromkeys(cours.ticker))
    pourcent = {"Rendement période", "Rendement annualisé", "Volatilité annualisée", "Drawdown max"}

    L = ["# Valeurs de référence pour vérifier les mesures DAX\n",
         "Calculées par `verification_mesures.py` avec les mêmes définitions que "
         "`mesures_dax.md`. Dans Power BI, filtrez la même entreprise et la même période "
         "(segment `periode`) : vous devez retrouver ces valeurs aux arrondis près. "
         "Un écart signale une erreur de relation, de filtre ou de formule.\n"]
    for nom, debut, fin in selections:
        L.append(f"## {nom} ({debut:%d/%m/%Y} - {fin:%d/%m/%Y})\n")
        lignes = {t: indicateurs(cours, mp, dates, t, debut, fin) for t in tickers}
        colonnes = list(next(iter(lignes.values())).keys())
        L.append("| Ticker | " + " | ".join(colonnes) + " |")
        L.append("| --- " * (len(colonnes) + 1) + "|")
        for t, v in lignes.items():
            cellules = [(f"{v[c] * 100:.1f} %" if c in pourcent else f"{v[c]:.2f}")
                        if pd.notna(v[c]) else "-" for c in colonnes]
            L.append(f"| {t} | " + " | ".join(cellules) + " |")
        L.append("")

    # Points de la corrélation glissante (fenêtre de 3 mois calendaires)
    L.append("## Corrélation glissante 3 mois avec le Brent (€), quelques dates\n")
    L.append("| Date | " + " | ".join(tickers) + " |")
    L.append("| --- " * (len(tickers) + 1) + "|")
    mp_i = mp.set_index("date").rendement_brent_eur
    for d in ["2019-12-31", "2020-04-30", "2022-03-31", "2022-09-30", "2025-06-30"]:
        d = pd.Timestamp(d)
        debut = d - pd.DateOffset(months=3) + pd.Timedelta(days=1)
        valeurs = []
        for t in tickers:
            c = cours[(cours.ticker == t) & cours.date.between(debut, d)].set_index("date")
            r = correlation(c.rendement_jour, mp_i.loc[debut:d])
            valeurs.append(f"{r:.2f}" if pd.notna(r) else "-")
        L.append(f"| {d:%d/%m/%Y} | " + " | ".join(valeurs) + " |")
    L.append("\nLecture des unités : rendements, volatilité et drawdown en %, les autres "
             "indicateurs sans unité. Le STOXX 50 a un bêta de 1 par construction.\n")

    (RACINE / "valeurs_reference.md").write_text("\n".join(L), encoding="utf-8")
    print("OK : valeurs_reference.md")


if __name__ == "__main__":
    main()
