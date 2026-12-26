"""Compare les prix de deux années."""

import pandas as pd

from ou_acheter import config


def comparer(avant: pd.Series, apres: pd.Series) -> dict:
    """Compare le prix médian au m² et le nombre de ventes."""
    prix_avant, prix_apres = avant.median(), apres.median()
    return {
        "prix_avant": round(prix_avant),
        "prix_apres": round(prix_apres),
        "ventes_avant": len(avant),
        "ventes_apres": len(apres),
        "pourcent": round(100 * (prix_apres / prix_avant - 1)),
    }


def calculer_evolutions(
    avant: pd.DataFrame,
    apres: pd.DataFrame,
    ventes_min: int = config.VENTES_MIN_EVOLUTION,
) -> dict:
    """Mesure l'évolution de la région et de chaque commune, par type de logement.

    Les communes avec trop peu de ventes sont écartées : leur prix médian bouge
    au hasard d'une année à l'autre.
    """
    evolutions: dict[str, dict] = {"region": {}, "communes": {}}
    for type_logement in config.TYPES_LOGEMENT:
        ventes_avant = avant[avant["type"] == type_logement]
        ventes_apres = apres[apres["type"] == type_logement]
        if ventes_avant.empty or ventes_apres.empty:
            continue
        evolutions["region"][type_logement] = comparer(
            ventes_avant["prix_m2"], ventes_apres["prix_m2"]
        )
        communes_avant = dict(list(ventes_avant.groupby("code_commune")["prix_m2"]))
        communes_apres = dict(list(ventes_apres.groupby("code_commune")["prix_m2"]))
        evolutions["communes"][type_logement] = {
            code: comparer(communes_avant[code], prix)
            for code, prix in communes_apres.items()
            if len(prix) >= ventes_min and len(communes_avant.get(code, ())) >= ventes_min
        }
    return evolutions
