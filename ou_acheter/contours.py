"""Prépare les contours des communes pour la carte."""

import json
from pathlib import Path

from ou_acheter.budget import Commune

# L'API renvoie Paris entier EN PLUS de ses 20 arrondissements.
CODE_PARIS_ENTIER = "75056"
# 4 chiffres après la virgule = environ 10 mètres : invisible sur la carte,
# mais le fichier est plus léger.
PRECISION = 4


def alleger(coordonnees: list) -> list:
    """Arrondit les points d'un contour et retire ceux qui se répètent."""
    if isinstance(coordonnees[0], int | float):
        return [round(valeur, PRECISION) for valeur in coordonnees]
    allegees = [alleger(element) for element in coordonnees]
    return [e for i, e in enumerate(allegees) if i == 0 or e != allegees[i - 1]]


def lister_points(coordonnees: list) -> list:
    """Met tous les points d'un contour dans une seule liste."""
    if isinstance(coordonnees[0], int | float):
        return [coordonnees]
    return [point for element in coordonnees for point in lister_points(element)]


def situer_commune(contour: dict) -> Commune:
    """Place la commune au milieu de son contour."""
    points = lister_points(contour["geometry"]["coordinates"])
    longitudes = [point[0] for point in points]
    latitudes = [point[1] for point in points]
    proprietes = contour["properties"]
    return Commune(
        code=proprietes["code"],
        nom=f"{proprietes['nom']} ({proprietes['codeDepartement']})",
        latitude=(min(latitudes) + max(latitudes)) / 2,
        longitude=(min(longitudes) + max(longitudes)) / 2,
    )


def lire_contours(fichier: Path) -> tuple[dict, dict[str, Commune]]:
    """Renvoie la carte allégée et les communes, rangées par code."""
    brut = json.loads(fichier.read_text(encoding="utf-8"))
    contours = [
        {
            "type": "Feature",
            "properties": {"code": contour["properties"]["code"]},
            "geometry": {
                "type": contour["geometry"]["type"],
                "coordinates": alleger(contour["geometry"]["coordinates"]),
            },
        }
        for contour in brut["features"]
        if contour["properties"]["code"] != CODE_PARIS_ENTIER
    ]
    communes = [
        situer_commune(contour)
        for contour in brut["features"]
        if contour["properties"]["code"] != CODE_PARIS_ENTIER
    ]
    carte = {"type": "FeatureCollection", "features": contours}
    return carte, {commune.code: commune for commune in communes}
