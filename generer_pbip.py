"""
Génère le projet Power BI (format PBIP : modèle TMDL + rapport PBIR) à partir de :
  - data/clean/*.csv        (tables importées)
  - mesures_dax.md          (les mesures DAX : source unique, copiées telles quelles)

Sortie : dashboard_energie.pbip, dashboard_energie.SemanticModel/, dashboard_energie.Report/

Ouvrir dashboard_energie.pbip dans Power BI Desktop (janvier 2026 ou plus récent),
cliquer sur Actualiser, puis Fichier > Enregistrer sous > .pbix pour obtenir un
fichier autonome (données importées dans le fichier).

Usage : python generer_pbip.py
"""

import hashlib
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

RACINE = Path(__file__).parent
NOM = "dashboard_energie"
DOSSIER_MODELE = RACINE / f"{NOM}.SemanticModel"
DOSSIER_RAPPORT = RACINE / f"{NOM}.Report"
THEME_BASE = RACINE / "ressources" / "CY25SU12.json"

# Adresse des CSV sur GitHub (dépôt public) : Power BI les télécharge à chaque actualisation,
# sans cloner le dépôt. Laisser vide ("") pour lire le dossier local data/clean/.
URL_DONNEES_GITHUB = "https://raw.githubusercontent.com/allswell955/dashboard_energie/main/data/clean/"

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
V_VISUEL, V_PAGE, V_RAPPORT = "2.5.0", "2.0.0", "3.1.0"

COULEURS = {
    "TotalEnergies": "#2A78D6", "Eni": "#EB6834", "Engie": "#1BAF7A",
    "Galp Energia": "#EDA100", "Repsol": "#E87BA4", "EURO STOXX 50": "#7A7974",
}
COULEURS_PERIODES = {  # rampe ordinale d'une seule teinte : l'ordre du temps
    "Pré-Covid": "#86B6EF", "Covid": "#5A96E0", "Crise énergétique": "#2A78D6",
    "Post-crise": "#184F95",
}
COULEUR_BRENT, COULEUR_GAZ = "#3D3D3A", "#6250D6"


def identifiant(*parties, longueur=20):
    """Identifiant stable (même résultat à chaque génération)."""
    return hashlib.md5("|".join(parties).encode("utf-8")).hexdigest()[:longueur]


def guid(*parties):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "energie/" + "/".join(parties)))


def ecrire(chemin, contenu):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(contenu, str):
        contenu = json.dumps(contenu, ensure_ascii=False, indent=2)
    chemin.write_text(contenu, encoding="utf-8", newline="\n")


# =====================================================================
# 1. Modèle sémantique (TMDL)
# =====================================================================

# (colonne, type TMDL, options) ; options : hidden, key, sort=<colonne>
TABLES = {
    "dim_date": [
        ("date", "dateTime", {"key": True}), ("annee", "int64", {}),
        ("trimestre", "string", {}), ("annee_trimestre", "string", {}),
        ("mois_num", "int64", {}), ("mois_nom", "string", {"sort": "mois_num"}),
        ("annee_mois", "string", {}), ("mois_index", "int64", {"hidden": True}),
        ("jour_semaine", "string", {"sort": "jour_semaine_num"}),
        ("jour_semaine_num", "int64", {}), ("est_jour_cotation", "int64", {}),
        ("periode", "string", {"sort": "periode_ordre"}),
        ("periode_ordre", "int64", {"hidden": True}),
    ],
    "dim_entreprise": [
        ("ticker", "string", {}), ("nom", "string", {}), ("pays", "string", {}),
        ("bourse", "string", {}), ("type", "string", {}),
        ("activite_principale", "string", {}), ("devise", "string", {}),
    ],
    "fact_cours": [
        ("date", "dateTime", {"hidden": True}), ("ticker", "string", {"hidden": True}),
        ("cloture_ajustee", "double", {}), ("cloture", "double", {}),
        ("volume", "int64", {}), ("rendement_jour", "double", {}),
        ("valeur_reportee", "int64", {}),
    ],
    "fact_matieres_premieres": [
        ("date", "dateTime", {"hidden": True}), ("brent_usd", "double", {}),
        ("brent_eur", "double", {}), ("usd_par_eur", "double", {}),
        ("gaz_usd_mmbtu", "double", {}), ("gaz_eur_mmbtu", "double", {}),
        ("rendement_brent_usd", "double", {}), ("rendement_brent_eur", "double", {}),
        ("brent_reporte", "int64", {}), ("change_reporte", "int64", {}),
    ],
}
TYPES_M = {"dateTime": "type date", "string": "type text",
           "int64": "Int64.Type", "double": "type number"}
RELATIONS = [("fact_cours", "date", "dim_date", "date"),
             ("fact_matieres_premieres", "date", "dim_date", "date"),
             ("fact_cours", "ticker", "dim_entreprise", "ticker")]

POURCENT, RATIO, INDICE, COURS = "0.0%;-0.0%;0.0%", "0.00", "#,0.0", "#,0.00"
FORMATS = {  # mesure : (format, dossier d'affichage)
    "Cours ajusté (dernier)": (COURS, "0. Base"),
    "Cours ajusté (premier)": (COURS, "0. Base"),
    "Nombre de séances": ("#,0", "0. Base"),
    "Rendement période": (POURCENT, "1. Performance"),
    "Rendement annualisé": (POURCENT, "1. Performance"),
    "Cours base 100": (INDICE, "1. Performance"),
    "Brent € base 100": (INDICE, "3. Pétrole et gaz"),
    "Gaz € base 100": (INDICE, "3. Pétrole et gaz"),
    "Rendement Brent € période": (POURCENT, "3. Pétrole et gaz"),
    "Volatilité annualisée": (POURCENT, "2. Risque"),
    "Volatilité Brent € annualisée": (POURCENT, "3. Pétrole et gaz"),
    "Drawdown max": (POURCENT, "2. Risque"),
    "Drawdown max (abs)": (POURCENT, "2. Risque"),
    "Drawdown courant": (POURCENT, "2. Risque"),
    "Ratio rendement/volatilité": (RATIO, "1. Performance"),
    "Meilleur ratio (entreprise)": (None, "1. Performance"),
    "Corrélation Brent glissante 3 mois": (RATIO, "3. Pétrole et gaz"),
    "Corrélation Brent (période)": (RATIO, "3. Pétrole et gaz"),
    "Bêta Brent": (RATIO, "3. Pétrole et gaz"),
    "Bêta STOXX 50": (RATIO, "2. Risque"),
    "Corrélation mensuelle gaz": (RATIO, "3. Pétrole et gaz"),
    "Gaz € (moyenne)": (COURS, "3. Pétrole et gaz"),
    "Brent € (moyenne)": (COURS, "3. Pétrole et gaz"),
    "État des données": (None, "0. Base"),
}


def lire_mesures():
    """Extrait les mesures des blocs ```dax de mesures_dax.md (ordre conservé)."""
    texte = (RACINE / "mesures_dax.md").read_text(encoding="utf-8")
    mesures = []
    for bloc in re.findall(r"```dax\n(.*?)```", texte, flags=re.S):
        premiere, _, corps = bloc.partition("\n")
        nom = premiere.rstrip().removesuffix("=").strip()
        lignes = [l.rstrip() for l in corps.rstrip().splitlines() if l.strip()]
        mesures.append((nom, lignes))
    noms = [m[0] for m in mesures]
    manquantes = set(FORMATS) - set(noms)
    inconnues = set(noms) - set(FORMATS)
    if manquantes or inconnues:
        sys.exit(f"Mesures incohérentes avec FORMATS : manquantes={manquantes}, inconnues={inconnues}")
    return mesures


def nom_tmdl(nom):
    """Nom d'objet TMDL : entre apostrophes s'il contient autre chose que [A-Za-z0-9_]."""
    return nom if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nom) else "'" + nom.replace("'", "''") + "'"


def tmdl_table(table, colonnes):
    L = [f"table {table}", f"\tlineageTag: {guid('table', table)}"]
    if table == "dim_date":
        L.append("\tdataCategory: Time")  # marquée comme table de dates
    L.append("")
    for col, typ, opt in colonnes:
        L.append(f"\tcolumn {col}")
        L.append(f"\t\tdataType: {typ}")
        if opt.get("key"):
            L.append("\t\tisKey")
        if typ == "dateTime":
            L.append("\t\tformatString: Short Date")
        if opt.get("hidden"):
            L.append("\t\tisHidden")
        if opt.get("sort"):
            L.append(f"\t\tsortByColumn: {opt['sort']}")
        L.append(f"\t\tlineageTag: {guid('col', table, col)}")
        L.append("\t\tsummarizeBy: none")
        L.append(f"\t\tsourceColumn: {col}")
        L.append("")
        L.append("\t\tannotation SummarizationSetBy = User")
        if typ == "dateTime":
            L.append("")
            L.append("\t\tannotation UnderlyingDateTimeDataType = Date")
        L.append("")
    types = ", ".join(f'{{"{c}", {TYPES_M[t]}}}' for c, t, _ in colonnes)
    m = [
        "let",
        "    // DossierDonnees = adresse web (dépôt GitHub public) ou dossier local",
        '    Fichier = if Text.StartsWith(DossierDonnees, "http")',
        f'        then Web.Contents(DossierDonnees, [RelativePath = "{table}.csv"])',
        f'        else File.Contents(DossierDonnees & "{table}.csv"),',
        '    Source = Csv.Document(Fichier, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        "    // cellule vide du CSV = valeur manquante (null), jamais 0",
        '    Vides = Table.ReplaceValue(EnTetes, "", null, Replacer.ReplaceValue, Table.ColumnNames(EnTetes)),',
        "    // \"en-US\" : le point est le séparateur décimal des CSV, quel que soit le poste",
        f'    Types = Table.TransformColumnTypes(Vides, {{{types}}}, "en-US")',
        "in",
        "    Types",
    ]
    L.append(f"\tpartition {table} = m")
    L.append("\t\tmode: import")
    L.append("\t\tsource =")
    L += ["\t\t\t\t" + ligne for ligne in m]
    L.append("")
    L.append("\tannotation PBI_ResultType = Table")
    L.append("")
    return "\n".join(L)


def tmdl_mesures(mesures):
    L = ["table Mesures", f"\tlineageTag: {guid('table', 'Mesures')}", ""]
    for nom, lignes in mesures:
        fmt, dossier = FORMATS[nom]
        L.append(f"\tmeasure {nom_tmdl(nom)} =")
        L += ["\t\t\t" + l for l in lignes]
        if fmt:
            L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tdisplayFolder: {dossier}")
        L.append(f"\t\tlineageTag: {guid('measure', nom)}")
        L.append("")
    L += [
        "\tcolumn Colonne",
        "\t\tdataType: string",
        "\t\tisHidden",
        f"\t\tlineageTag: {guid('col', 'Mesures', 'Colonne')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: Colonne",
        "",
        "\t\tannotation SummarizationSetBy = Automatic",
        "",
        "\tpartition Mesures = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Source = #table(type table [Colonne = text], {})",
        "\t\t\t\tin",
        "\t\t\t\t    Source",
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    return "\n".join(L)


def generer_modele(mesures):
    d = DOSSIER_MODELE
    dossier_donnees = URL_DONNEES_GITHUB or str((RACINE / "data" / "clean").resolve()) + "\\"
    ecrire(d / ".platform", {
        "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NOM},
        "config": {"version": "2.0", "logicalId": guid("logical", "model")},
    })
    ecrire(d / "definition.pbism", {
        "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {},
    })
    ecrire(d / ".pbi" / "editorSettings.json", {
        "$schema": f"{SCHEMA}/item/semanticModel/editorSettings/1.0.0/schema.json",
        "autodetectRelationships": False, "relationshipImportEnabled": False,
    })
    ecrire(d / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n\n")
    ordre = ["DossierDonnees"] + list(TABLES) + ["Mesures"]
    ecrire(d / "definition" / "model.tmdl", "\n".join([
        "model Model",
        "\tculture: fr-FR",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: fr-FR",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        "annotation PBI_QueryOrder = " + json.dumps(ordre, ensure_ascii=False),
        "",
    ] + [f"ref table {t}" for t in list(TABLES) + ["Mesures"]] + [""]))
    chemin_m = dossier_donnees.replace('"', '""')
    ecrire(d / "definition" / "expressions.tmdl", "\n".join([
        f'expression DossierDonnees = "{chemin_m}" meta [IsParameterQuery=true, '
        'Type="Text", IsParameterQueryRequired=true]',
        f"\tlineageTag: {guid('expr', 'DossierDonnees')}",
        "",
        "\tannotation PBI_ResultType = Text",
        "",
    ]))
    rel = []
    for de_t, de_c, vers_t, vers_c in RELATIONS:
        rel += [f"relationship {guid('rel', de_t, de_c, vers_t)}",
                f"\tfromColumn: {de_t}.{de_c}", f"\ttoColumn: {vers_t}.{vers_c}", ""]
    ecrire(d / "definition" / "relationships.tmdl", "\n".join(rel))
    for table, colonnes in TABLES.items():
        ecrire(d / "definition" / "tables" / f"{table}.tmdl", tmdl_table(table, colonnes))
    ecrire(d / "definition" / "tables" / "Mesures.tmdl", tmdl_mesures(mesures))


# =====================================================================
# 2. Rapport (PBIR)
# =====================================================================

def litteral(valeur):
    if isinstance(valeur, bool):
        v = "true" if valeur else "false"
    elif isinstance(valeur, int):
        v = f"{valeur}L"
    elif isinstance(valeur, float):
        v = f"{valeur}D"
    else:
        v = "'" + str(valeur).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def couleur(hexa):
    return {"solid": {"color": litteral(hexa)}}


def colonne(table, nom):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}}


def mesure(nom):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Mesures"}}, "Property": nom}}


def ref(champ):
    c = next(iter(champ.values()))
    return f"{c['Expression']['SourceRef']['Entity']}.{c['Property']}"


def projections(*champs):
    return {"projections": [{"field": c, "queryRef": ref(c), "nativeQueryRef": ref(c).split(".", 1)[1]}
                            for c in champs]}


def couleurs_series(table, col, palette):
    """Couleur fixe par valeur de série (la couleur suit l'entité, pas son rang)."""
    return [{
        "properties": {"fill": couleur(hexa)},
        "selector": {"data": [{"scopeId": {"Comparison": {
            "ComparisonKind": 0, "Left": colonne(table, col), "Right": litteral(val)["expr"]}}}]},
    } for val, hexa in palette.items()]


def couleurs_mesures(palette):
    return [{"properties": {"fill": couleur(hexa)}, "selector": {"metadata": f"Mesures.{m}"}}
            for m, hexa in palette.items()]


ENTREPRISE = colonne("dim_entreprise", "nom")
DATE = colonne("dim_date", "date")
PERIODE = colonne("dim_date", "periode")


class Page:
    def __init__(self, cle, titre, sous_titre):
        self.cle, self.titre = cle, titre
        self.nom = identifiant("page", cle)
        self.visuels, self.interactions = [], []
        self.binding = self.filtres = None
        self.texte("titre", 16, 8, 880, 44, [(titre, True, "18pt"), ("  " + sous_titre, False, "11pt")])
        # état du chargement : message d'aide si le modèle est vide (voir mesures_dax.md, partie 9)
        self.ajouter("etat", "card", 904, 10, 360, 40, {"Values": projections(mesure("État des données"))},
                     objets={"labels": [{"properties": {"fontSize": litteral(10.0)}}],
                             "categoryLabels": [{"properties": {"show": litteral(False)}}]})
        self.texte("source", 16, 690, 1248, 26, [(
            "Sources : Yahoo Finance (cours ajustés des dividendes), FRED (Brent : EIA ; change : Fed ; "
            "gaz : FMI). Données au 26/10/2026. Brent et gaz convertis en euros.", False, "8pt")])

    def ajouter(self, cle, type_visuel, x, y, l, h, roles=None, titre=None, objets=None, extra=None, tri=None):
        nom = identifiant("visuel", self.cle, cle)
        visuel = {"visualType": type_visuel}
        if roles is not None:
            visuel["query"] = {"queryState": roles}
            if tri:
                visuel["query"]["sortDefinition"] = {"sort": [{"field": tri, "direction": "Ascending"}]}
        if objets:
            visuel["objects"] = objets
        if titre:
            visuel["visualContainerObjects"] = {"title": [{"properties": {
                "show": litteral(True), "text": litteral(titre)}}]}
        if extra:
            visuel.update(extra)
        self.visuels.append({
            "$schema": f"{SCHEMA}/item/report/definition/visualContainer/{V_VISUEL}/schema.json",
            "name": nom,
            "position": {"x": x, "y": y, "z": len(self.visuels) * 1000,
                         "width": l, "height": h, "tabOrder": len(self.visuels) * 1000},
            "visual": visuel,
        })
        return nom

    def texte(self, cle, x, y, l, h, morceaux):
        runs = [{"value": t, "textStyle": {"fontWeight": "bold" if gras else "normal", "fontSize": taille}}
                for t, gras, taille in morceaux]
        return self.ajouter(cle, "textbox", x, y, l, h, objets={
            "general": [{"properties": {"paragraphs": [{"textRuns": runs}]}}]})

    def segments(self):
        """Les 3 segments communs, synchronisés entre les pages 1 à 3."""
        def objets(mode):  # en-tête du segment masqué : le titre du conteneur suffit
            return {"data": [{"properties": {"mode": litteral(mode)}}],
                    "header": [{"properties": {"show": litteral(False)}}]}

        def synchro(groupe):
            return {"syncGroup": {"groupName": groupe, "fieldChanges": True, "filterChanges": True}}

        s_periode = self.ajouter("seg_periode", "slicer", 16, 56, 300, 64, {"Values": projections(PERIODE)},
                                 "Période", objets("Dropdown"), synchro("periode"))
        self.ajouter("seg_dates", "slicer", 332, 56, 460, 64, {"Values": projections(DATE)},
                     "Dates", objets("Between"), synchro("dates"))
        self.ajouter("seg_entreprise", "slicer", 808, 56, 456, 64, {"Values": projections(ENTREPRISE)},
                     "Entreprise", objets("Dropdown"), synchro("entreprise"))
        return s_periode

    def sans_filtre(self, source, *cibles):
        self.interactions += [{"source": source, "target": c, "type": "NoFilter"} for c in cibles]

    def json_page(self):
        p = {"$schema": f"{SCHEMA}/item/report/definition/page/{V_PAGE}/schema.json",
             "name": self.nom, "displayName": self.titre, "displayOption": "FitToPage",
             "height": 720, "width": 1280}
        if self.interactions:
            p["visualInteractions"] = self.interactions
        if self.binding:
            p["pageBinding"] = self.binding
            p["type"] = "Drillthrough"
            p["visibility"] = "HiddenInViewMode"  # vide si ouverte seule : on y arrive par Extraire
        if self.filtres:
            p["filterConfig"] = {"filters": self.filtres}
        return p


def sans_sous_totaux():
    return {"subTotals": [{"properties": {"rowSubtotals": litteral(False),
                                          "columnSubtotals": litteral(False)}}]}


def construire_pages():
    pages = []
    series_entreprises = {"dataPoint": couleurs_series("dim_entreprise", "nom", COULEURS)}

    # ---- Page 1 : performance ----
    p = Page("perf", "1. Performance", "Qui a le plus rapporté, et le pétrole explique-t-il les écarts ?")
    p.segments()
    p.ajouter("base100", "lineChart", 16, 128, 820, 330,
              {"Category": projections(DATE), "Y": projections(mesure("Cours base 100")),
               "Series": projections(ENTREPRISE)},
              "Cours en base 100 au début de la sélection (dividendes réinvestis)", series_entreprises)
    p.ajouter("brent100", "lineChart", 16, 466, 820, 216,
              {"Category": projections(DATE), "Y": projections(mesure("Brent € base 100"))},
              "Brent en euros, base 100 au début de la sélection",
              {"dataPoint": couleurs_mesures({"Brent € base 100": COULEUR_BRENT})})
    p.ajouter("synthese", "pivotTable", 848, 128, 416, 330,
              {"Rows": projections(ENTREPRISE),
               "Values": projections(*[mesure(m) for m in (
                   "Rendement période", "Rendement annualisé", "Volatilité annualisée",
                   "Drawdown max", "Ratio rendement/volatilité")])},
              "Synthèse rendement / risque sur la sélection", sans_sous_totaux())
    meilleur = None
    for i, (m, t) in enumerate([("Rendement Brent € période", "Brent € sur la période"),
                                ("Volatilité Brent € annualisée", "Volatilité du Brent €"),
                                ("Meilleur ratio (entreprise)", "Meilleur ratio rendement/risque"),
                                ("Brent € (moyenne)", "Brent moyen (€/baril)")]):
        nom = p.ajouter(f"carte{i}", "card", 848 + (i % 2) * 212, 466 + (i // 2) * 110, 204, 102,
                        {"Values": projections(mesure(m))}, t)
        if m == "Meilleur ratio (entreprise)":
            meilleur = nom
    p.sans_filtre(identifiant("visuel", "perf", "synthese"), meilleur)
    pages.append(p)

    # ---- Page 2 : pétrole et gaz ----
    p = Page("petrole", "2. Pétrole et gaz", "Quels titres suivent le Brent, de combien, et est-ce stable ?")
    s_periode = p.segments()
    p.ajouter("corr_gliss", "lineChart", 16, 128, 820, 300,
              {"Category": projections(DATE), "Y": projections(mesure("Corrélation Brent glissante 3 mois")),
               "Series": projections(ENTREPRISE)},
              "Corrélation glissante 3 mois avec le Brent € (rendements quotidiens)", series_entreprises)
    p.ajouter("chocs", "lineChart", 16, 436, 820, 246,
              {"Category": projections(colonne("dim_date", "annee_mois")),
               "Y": projections(mesure("Brent € base 100"), mesure("Gaz € base 100"))},
              "Brent € et gaz € en base 100 (mensuel, un seul axe)",
              {"dataPoint": couleurs_mesures({"Brent € base 100": COULEUR_BRENT, "Gaz € base 100": COULEUR_GAZ})},
              tri=colonne("dim_date", "annee_mois"))
    beta = p.ajouter("beta_brent", "clusteredColumnChart", 848, 128, 416, 300,
                     {"Category": projections(ENTREPRISE), "Y": projections(mesure("Bêta Brent")),
                      "Series": projections(PERIODE)},
                     "Bêta Brent par période (% de variation pour 1 % de Brent)",
                     {"dataPoint": couleurs_series("dim_date", "periode", COULEURS_PERIODES)}, tri=ENTREPRISE)
    chaleur = p.ajouter("chaleur", "pivotTable", 848, 436, 416, 246,
                        {"Rows": projections(ENTREPRISE), "Columns": projections(PERIODE),
                         "Values": projections(mesure("Corrélation Brent (période)"),
                                               mesure("Corrélation mensuelle gaz"))},
                        "Corrélations Brent (quotidienne) et gaz (mensuelle) par période", sans_sous_totaux())
    p.sans_filtre(s_periode, beta, chaleur)
    pages.append(p)

    # ---- Page 3 : rendement / risque ----
    p = Page("risque", "3. Rendement / risque", "Quel titre offre le meilleur couple rendement/risque selon la période ?")
    s_periode = p.segments()
    p.ajouter("nuage", "scatterChart", 16, 128, 620, 330,
              {"Category": projections(ENTREPRISE), "Series": projections(ENTREPRISE),
               "X": projections(mesure("Volatilité annualisée")), "Y": projections(mesure("Rendement annualisé")),
               "Size": projections(mesure("Drawdown max (abs)"))},
              "Rendement annualisé vs volatilité (taille = drawdown max) : en haut à gauche = mieux",
              series_entreprises)
    p.ajouter("sous_eau", "lineChart", 648, 128, 616, 330,
              {"Category": projections(DATE), "Y": projections(mesure("Drawdown courant")),
               "Series": projections(ENTREPRISE)},
              "Drawdown courant : écart au plus haut depuis le début de la sélection", series_entreprises)
    p.ajouter("betas", "clusteredColumnChart", 16, 466, 620, 216,
              {"Category": projections(ENTREPRISE),
               "Y": projections(mesure("Bêta STOXX 50"), mesure("Bêta Brent"))},
              "Risque de marché (bêta STOXX 50) ou risque pétrole (bêta Brent) ?",
              {"dataPoint": couleurs_mesures({"Bêta STOXX 50": "#7A7974", "Bêta Brent": COULEUR_BRENT})},
              tri=ENTREPRISE)
    ratio = p.ajouter("ratio_periodes", "pivotTable", 648, 466, 616, 216,
                      {"Rows": projections(ENTREPRISE), "Columns": projections(PERIODE),
                       "Values": projections(mesure("Ratio rendement/volatilité"))},
                      "Ratio rendement/volatilité par période", sans_sous_totaux())
    p.sans_filtre(s_periode, ratio)
    pages.append(p)

    # ---- Page 4 : fiche entreprise (extraction / drillthrough) ----
    p = Page("fiche", "4. Fiche entreprise",
             "Page d'extraction : clic droit sur une entreprise > Extraire > 4. Fiche entreprise")
    nom_filtre = identifiant("filtre", "drill")
    p.filtres = [{"name": nom_filtre, "field": ENTREPRISE, "type": "Categorical", "howCreated": "Drillthrough"}]
    p.binding = {"name": identifiant("binding", "drill"), "type": "Drillthrough",
                 "parameters": [{"name": identifiant("param", "drill"), "boundFilter": nom_filtre,
                                 "fieldExpr": ENTREPRISE}]}
    p.ajouter("identite", "tableEx", 16, 56, 520, 200,
              {"Values": projections(*[colonne("dim_entreprise", c) for c in (
                  "nom", "pays", "bourse", "activite_principale")])}, "Identité")
    p.ajouter("chiffres", "tableEx", 548, 56, 716, 200,
              {"Values": projections(ENTREPRISE, *[mesure(m) for m in (
                  "Rendement période", "Volatilité annualisée", "Drawdown max", "Ratio rendement/volatilité",
                  "Bêta STOXX 50", "Bêta Brent", "Corrélation Brent (période)")])},
              "Indicateurs sur la période sélectionnée")
    p.ajouter("titre_vs_brent", "lineChart", 16, 266, 620, 416,
              {"Category": projections(DATE),
               "Y": projections(mesure("Cours base 100"), mesure("Brent € base 100"))},
              "Le titre et le Brent €, base 100",
              {"dataPoint": couleurs_mesures({"Cours base 100": "#2A78D6", "Brent € base 100": COULEUR_BRENT})})
    p.ajouter("corr_fiche", "lineChart", 648, 266, 616, 416,
              {"Category": projections(DATE), "Y": projections(mesure("Corrélation Brent glissante 3 mois"))},
              "Corrélation glissante 3 mois avec le Brent €",
              {"dataPoint": couleurs_mesures({"Corrélation Brent glissante 3 mois": "#2A78D6"})})
    pages.append(p)
    return pages


def generer_rapport():
    d = DOSSIER_RAPPORT
    ecrire(d / ".platform", {
        "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOM},
        "config": {"version": "2.0", "logicalId": guid("logical", "report")},
    })
    ecrire(d / "definition.pbir", {
        "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NOM}.SemanticModel"}},
    })
    ecrire(d / "definition" / "version.json", {
        "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    })
    ecrire(d / "definition" / "report.json", {
        "$schema": f"{SCHEMA}/item/report/definition/report/{V_RAPPORT}/schema.json",
        "themeCollection": {"baseTheme": {
            "name": "CY25SU12",
            "reportVersionAtImport": {"visual": V_VISUEL, "report": V_RAPPORT, "page": V_PAGE},
            "type": "SharedResources"}},
        "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [
            {"name": "CY25SU12", "path": "BaseThemes/CY25SU12.json", "type": "BaseTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "useEnhancedTooltips": True},
    })
    dossier_themes = d / "StaticResources" / "SharedResources" / "BaseThemes"
    dossier_themes.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(THEME_BASE, dossier_themes / "CY25SU12.json")
    pages = construire_pages()
    ecrire(d / "definition" / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.nom for p in pages], "activePageName": pages[0].nom,
    })
    for p in pages:
        ecrire(d / "definition" / "pages" / p.nom / "page.json", p.json_page())
        for v in p.visuels:
            ecrire(d / "definition" / "pages" / p.nom / "visuals" / v["name"] / "visual.json", v)
    return pages


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if not (RACINE / "data" / "clean" / "fact_cours.csv").exists():
        sys.exit("Lancer d'abord acquisition.py puis nettoyage.py")
    mesures = lire_mesures()
    # régénération propre : on vide les dossiers générés (sans supprimer le dossier
    # lui-même, qui peut être ouvert dans l'explorateur ou un éditeur)
    for dossier in (DOSSIER_MODELE / "definition", DOSSIER_RAPPORT / "definition"):
        for element in dossier.glob("*") if dossier.exists() else []:
            shutil.rmtree(element) if element.is_dir() else element.unlink()
    generer_modele(mesures)
    pages = generer_rapport()
    ecrire(RACINE / f"{NOM}.pbip", {
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NOM}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    print(f"OK : {NOM}.pbip")
    print(f"  modèle  : {len(TABLES) + 1} tables, {len(RELATIONS)} relations, {len(mesures)} mesures")
    print(f"  rapport : {len(pages)} pages, {sum(len(p.visuels) for p in pages)} visuels")


if __name__ == "__main__":
    main()
