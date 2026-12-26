"""Vérifie la préparation de la carte."""

import json

from ou_acheter.contours import alleger, lire_contours


def contour(code, coordonnees, forme="Polygon"):
    """Fabrique le contour d'une commune."""
    return {
        "type": "Feature",
        "properties": {"code": code, "nom": f"Ville {code}", "codeDepartement": code[:2]},
        "geometry": {"type": forme, "coordinates": coordonnees},
    }


def test_alleger_arrondit_et_retire_les_points_repetes():
    """Deux points presque identiques n'en font plus qu'un."""
    assert alleger([[2.123411, 48.1], [2.123412, 48.1], [2.5, 48.2]]) == [
        [2.1234, 48.1],
        [2.5, 48.2],
    ]


def test_lire_contours(tmp_path):
    """Paris entier est retiré, et chaque commune est placée en son milieu."""
    carre = [[[2, 48], [4, 48], [4, 50], [2, 50], [2, 48]]]
    contours = [
        contour("75056", carre),
        contour("75101", carre),
        contour("77284", [carre], "MultiPolygon"),
    ]
    fichier = tmp_path / "contours.geojson"
    fichier.write_text(json.dumps({"features": contours}), encoding="utf-8")

    carte, communes = lire_contours(fichier)

    assert list(communes) == ["75101", "77284"]
    assert [f["properties"]["code"] for f in carte["features"]] == ["75101", "77284"]
    assert communes["77284"].nom == "Ville 77284 (77)"
    assert (communes["77284"].latitude, communes["77284"].longitude) == (49, 3)
