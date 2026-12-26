"""Classe les communes selon leur prix au m²."""

import pandas as pd

from ou_acheter import config


def communes_les_plus_cheres(
    ventes: pd.DataFrame,
    nombre: int = 10,
    ventes_min: int = config.VENTES_MIN_CLASSEMENT,
) -> pd.DataFrame:
    """Renvoie les communes au prix médian le plus élevé.

    Le prix médian est celui du milieu : la moitié des logements coûte moins, la
    moitié coûte plus. Un château à 20 millions ne le change pas, alors qu'il
    ferait grimper une moyenne.
    """
    communes = (
        ventes.groupby(["code_commune", "commune"])["prix_m2"]
        .agg(prix_m2_median="median", nombre_ventes="size")
        .reset_index()
    )
    assez_de_ventes = communes[communes["nombre_ventes"] >= ventes_min]
    classement = assez_de_ventes.sort_values("prix_m2_median", ascending=False).head(nombre)
    return classement.reset_index(drop=True)
