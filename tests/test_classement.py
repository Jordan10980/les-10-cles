"""Vérifie le classement des communes."""

import pandas as pd

from ou_acheter.classement import communes_les_plus_cheres


def ventes(**prix_par_commune):
    """Fabrique des ventes à partir des prix au m² de chaque commune."""
    return pd.DataFrame(
        [
            {"code_commune": nom, "commune": nom, "prix_m2": prix}
            for nom, liste in prix_par_commune.items()
            for prix in liste
        ]
    )


def test_classe_de_la_plus_chere_a_la_moins_chere():
    """La commune la plus chère arrive en premier, et on respecte le nombre demandé."""
    donnees = ventes(A=[3_000], B=[9_000], C=[5_000])
    assert communes_les_plus_cheres(donnees, 2, ventes_min=1)["commune"].tolist() == ["B", "C"]


def test_un_chateau_ne_fausse_pas_le_classement():
    """Le prix médian résiste à une vente hors norme."""
    donnees = ventes(A=[3_000, 3_000, 29_000], B=[5_000, 5_000, 5_000])
    assert communes_les_plus_cheres(donnees, 1, ventes_min=1)["commune"].tolist() == ["B"]


def test_ignore_les_communes_avec_trop_peu_de_ventes():
    """Une seule vente ne suffit pas pour classer une commune."""
    donnees = ventes(A=[20_000], B=[5_000, 5_000])
    assert communes_les_plus_cheres(donnees, ventes_min=2)["commune"].tolist() == ["B"]
