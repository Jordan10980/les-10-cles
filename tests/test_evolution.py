"""Vérifie la comparaison entre deux années."""

import pandas as pd

from ou_acheter.evolution import calculer_evolutions


def ventes(**prix):
    """Fabrique des ventes d'appartements : commune=[prix au m²]."""
    return pd.DataFrame(
        [
            {"code_commune": code, "type": "Appartement", "prix_m2": p}
            for code, liste in prix.items()
            for p in liste
        ]
    )


def test_calculer_evolutions():
    """On garde les communes avec assez de ventes les deux années."""
    avant = ventes(A=[4_000, 4_000], B=[5_000], C=[1_000, 1_000])
    apres = ventes(A=[3_000, 3_000], B=[5_000, 5_000], D=[2_000, 2_000])
    evolutions = calculer_evolutions(avant, apres, ventes_min=2)
    assert evolutions["communes"] == {
        "Appartement": {
            "A": {
                "prix_avant": 4_000,
                "prix_apres": 3_000,
                "ventes_avant": 2,
                "ventes_apres": 2,
                "pourcent": -25,
            }
        }
    }
    assert evolutions["region"]["Appartement"]["ventes_avant"] == 5
    assert "Maison" not in evolutions["region"]
