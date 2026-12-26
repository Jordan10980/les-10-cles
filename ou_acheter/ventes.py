"""Transforme les fichiers bruts en une liste propre : une ligne = un logement vendu.

Le piège : dans les fichiers, une vente (un « id_mutation ») occupe souvent
plusieurs lignes, et chaque ligne répète le prix TOTAL de la vente. Si un
immeuble de 50 appartements est vendu 10 millions, on lit 50 fois « 10 millions ».
"""

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from ou_acheter import config
from ou_acheter.budget import VentesParCommune

LOCAL_COMMERCIAL = "Local industriel. commercial ou assimilé"

# Ce qui permet de reconnaître un logement.
COLONNES_LOGEMENT = [
    "id_mutation",
    "id_parcelle",
    "adresse_numero",
    "adresse_suffixe",
    "adresse_code_voie",
    "lot1_numero",
    "lot2_numero",
    "lot3_numero",
    "lot4_numero",
    "lot5_numero",
    "type_local",
    "surface_reelle_bati",
    "nombre_pieces_principales",
]
# Ce qui décrit le terrain : une maison est répétée pour chacun de ses terrains.
COLONNES_TERRAIN = ["code_nature_culture", "code_nature_culture_speciale", "surface_terrain"]
AUTRES_COLONNES = ["nature_mutation", "valeur_fonciere", "code_commune", "nom_commune"]

COLONNES_NOMBRES = {
    "valeur_fonciere",
    "surface_reelle_bati",
    "nombre_pieces_principales",
    "surface_terrain",
}
COLONNES_LUES = COLONNES_LOGEMENT + COLONNES_TERRAIN + AUTRES_COLONNES
# Les codes restent du texte, sinon « 01 » deviendrait « 1 ».
TYPES_COLONNES = {
    colonne: "float64" if colonne in COLONNES_NOMBRES else "str" for colonne in COLONNES_LUES
}


def lire_ventes(fichiers: Iterable[Path]) -> pd.DataFrame:
    """Lit les fichiers de ventes et les réunit dans un seul tableau."""
    tableaux = [
        pd.read_csv(fichier, usecols=COLONNES_LUES, dtype=TYPES_COLONNES) for fichier in fichiers
    ]
    return pd.concat(tableaux, ignore_index=True)


def retirer_lignes_repetees(lignes: pd.DataFrame) -> pd.DataFrame:
    """Garde une seule ligne par logement.

    Une maison avec cour et jardin apparaît deux fois (un terrain par ligne) :
    on n'en garde qu'une. Mais deux appartements jumeaux ont des lignes
    identiques, terrain compris : ce sont bien deux logements, on garde les deux.
    """
    numero_jumeau = lignes.groupby(COLONNES_LOGEMENT + COLONNES_TERRAIN, dropna=False).cumcount()
    repetees = lignes.assign(numero_jumeau=numero_jumeau).duplicated(
        [*COLONNES_LOGEMENT, "numero_jumeau"]
    )
    return lignes[~repetees]


def garder_logements_vendus_seuls(ventes: pd.DataFrame) -> pd.DataFrame:
    """Garde les ventes d'un seul logement, les seules dont on connaît le vrai prix.

    Une cave ou un parking vendu avec le logement ne pose pas de problème. Un
    second logement ou une boutique, si : on ne sait pas comment partager le prix.
    """
    logements = retirer_lignes_repetees(ventes[ventes["type_local"].isin(config.TYPES_LOGEMENT)])
    avec_boutique = ventes.loc[ventes["type_local"] == LOCAL_COMMERCIAL, "id_mutation"]

    vendu_seul = ~logements["id_mutation"].duplicated(keep=False)
    sans_boutique = ~logements["id_mutation"].isin(avec_boutique)
    return logements[vendu_seul & sans_boutique]


def nettoyer_ventes(brut: pd.DataFrame) -> pd.DataFrame:
    """Applique toutes les règles et calcule le prix au m²."""
    ventes = brut[brut["nature_mutation"] == "Vente"]
    logements = garder_logements_vendus_seuls(ventes)

    logements = logements[logements["surface_reelle_bati"] >= config.SURFACE_MIN]
    prix_m2 = logements["valeur_fonciere"] / logements["surface_reelle_bati"]
    logements = logements.assign(prix_m2=prix_m2)
    logements = logements[prix_m2.between(config.PRIX_M2_MIN, config.PRIX_M2_MAX)]

    propre = pd.DataFrame(
        {
            "code_commune": logements["code_commune"],
            "commune": logements["nom_commune"],
            "type": logements["type_local"],
            "surface": logements["surface_reelle_bati"],
            "pieces": logements["nombre_pieces_principales"],
            "prix": logements["valeur_fonciere"],
            "prix_m2": logements["prix_m2"],
        }
    ).reset_index(drop=True)
    return rattacher_communes_fusionnees(propre)


def rattacher_communes_fusionnees(ventes: pd.DataFrame) -> pd.DataFrame:
    """Range les ventes des anciennes communes dans leur commune actuelle."""
    ventes = ventes.copy()
    for ancien_code, (nouveau_code, nouveau_nom) in config.COMMUNES_FUSIONNEES.items():
        concernees = ventes["code_commune"] == ancien_code
        ventes.loc[concernees, ["code_commune", "commune"]] = [nouveau_code, nouveau_nom]
    return ventes


def ranger_par_commune(ventes: pd.DataFrame) -> VentesParCommune:
    """Range les ventes par type et par commune, pour chercher très vite."""
    return {
        cle: list(zip(groupe["surface"].tolist(), groupe["prix_m2"].tolist(), strict=True))
        for cle, groupe in ventes.groupby(["type", "code_commune"])
    }
