"""
Étape 1 - Acquisition des données brutes.

Sources (publiques, sans clé API) :
  - Yahoo Finance via la bibliothèque yfinance : cours quotidiens depuis le 01/01/2015
  - FRED (Federal Reserve Bank of St. Louis) : export CSV public fredgraph.csv

Sortie : data/raw/<source>_<AAAAMMJJ>.csv  +  data/raw/manifeste.json
Le manifeste trace, pour chaque fichier : l'URL/ticker, la date et l'heure du
téléchargement, la devise annoncée par Yahoo et le nombre de lignes.

Le script s'arrête avec un message explicite si une source est introuvable ou
si une action n'est pas cotée en euros : on ne remplace jamais une donnée
manquante en silence.

Usage : python acquisition.py
"""

import io
import json
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)

DATE_DEBUT = "2015-01-01"
DOSSIER_RAW = Path(__file__).parent / "data" / "raw"

TICKERS = {
    "TTE.PA": "TotalEnergies",
    "ENGI.PA": "Engie",
    "ENI.MI": "Eni",
    "REP.MC": "Repsol",
    "GALP.LS": "Galp Energia",
    "^STOXX50E": "EURO STOXX 50",
}

SERIES_FRED = {
    "DCOILBRENTEU": "Brent Europe, spot FOB, USD/baril, quotidien",
    "DEXUSEU": "Taux de change USD pour 1 EUR, quotidien",
    "PNGASEUUSDM": "Gaz naturel UE (FMI), USD/MMBtu, mensuel",
}
URL_FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}"


def avec_relances(fonction, description, essais=3):
    """Relance un téléchargement en cas d'erreur réseau passagère."""
    for essai in range(1, essais + 1):
        try:
            return fonction()
        except Exception as erreur:  # noqa: BLE001 - on veut tout attraper ici
            print(f"  ! {description} : essai {essai}/{essais} échoué ({erreur})")
            if essai == essais:
                raise
            time.sleep(5 * essai)


def telecharger_yahoo(ticker):
    t = yf.Ticker(ticker)
    devise = t.fast_info.currency
    # auto_adjust=False : on garde à la fois la clôture brute (Close) et la
    # clôture ajustée des dividendes et divisions (Adj Close).
    histo = t.history(start=DATE_DEBUT, auto_adjust=False, actions=True)
    if histo.empty:
        raise ValueError(f"aucune donnée renvoyée pour {ticker}")
    histo.index = histo.index.tz_localize(None).normalize()
    histo.index.name = "date"
    histo = histo.rename(columns={
        "Open": "ouverture", "High": "plus_haut", "Low": "plus_bas",
        "Close": "cloture", "Adj Close": "cloture_ajustee", "Volume": "volume",
        "Dividends": "dividende", "Stock Splits": "division",
    })
    colonnes = ["ouverture", "plus_haut", "plus_bas", "cloture",
                "cloture_ajustee", "volume", "dividende", "division"]
    return histo[[c for c in colonnes if c in histo.columns]], devise


def telecharger_fred(serie):
    reponse = requests.get(URL_FRED.format(serie=serie), timeout=60)
    reponse.raise_for_status()
    df = pd.read_csv(io.StringIO(reponse.text))
    if serie not in df.columns:
        raise ValueError(f"série {serie} absente de la réponse FRED : {df.columns.tolist()}")
    return df


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    maintenant = datetime.now()
    suffixe = maintenant.strftime("%Y%m%d")
    manifeste = {"date_telechargement": maintenant.isoformat(timespec="seconds"),
                 "date_debut_demandee": DATE_DEBUT, "fichiers": {}}
    problemes = []

    print("Yahoo Finance")
    for ticker, nom in TICKERS.items():
        try:
            df, devise = avec_relances(lambda: telecharger_yahoo(ticker), ticker)
        except Exception as erreur:  # noqa: BLE001
            problemes.append(f"{ticker} ({nom}) : introuvable ou erreur - {erreur}")
            continue
        if devise != "EUR":
            problemes.append(f"{ticker} ({nom}) : devise {devise} au lieu de EUR")
        nom_fichier = f"yahoo_{ticker.replace('^', '').replace('.', '_')}_{suffixe}.csv"
        df.to_csv(DOSSIER_RAW / nom_fichier)
        manifeste["fichiers"][ticker] = {
            "source": "Yahoo Finance (yfinance)", "nom": nom, "fichier": nom_fichier,
            "devise": devise, "lignes": len(df),
            "date_min": str(df.index.min().date()), "date_max": str(df.index.max().date()),
        }
        print(f"  {ticker:<10} {nom:<15} devise={devise}  {len(df)} lignes  "
              f"{df.index.min().date()} -> {df.index.max().date()}")

    print("FRED")
    for serie, description in SERIES_FRED.items():
        try:
            df = avec_relances(lambda: telecharger_fred(serie), serie)
        except Exception as erreur:  # noqa: BLE001
            problemes.append(f"FRED {serie} : indisponible - {erreur}")
            continue
        nom_fichier = f"fred_{serie}_{suffixe}.csv"
        df.to_csv(DOSSIER_RAW / nom_fichier, index=False)
        manifeste["fichiers"][serie] = {
            "source": "FRED", "description": description,
            "url": URL_FRED.format(serie=serie), "fichier": nom_fichier,
            "lignes": len(df), "date_min": str(df.iloc[0, 0]), "date_max": str(df.iloc[-1, 0]),
        }
        print(f"  {serie:<13} {len(df)} lignes  {df.iloc[0, 0]} -> {df.iloc[-1, 0]}")

    manifeste["problemes"] = problemes
    with open(DOSSIER_RAW / "manifeste.json", "w", encoding="utf-8") as f:
        json.dump(manifeste, f, ensure_ascii=False, indent=2)

    if problemes:
        print("\nPROBLÈMES DÉTECTÉS (à traiter avant de continuer) :")
        for p in problemes:
            print("  -", p)
        sys.exit(1)
    print(f"\nOK : {len(manifeste['fichiers'])} fichiers bruts dans {DOSSIER_RAW}")


if __name__ == "__main__":
    main()
