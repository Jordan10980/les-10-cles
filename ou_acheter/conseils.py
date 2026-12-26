"""Donne des conseils : que changer dans sa recherche pour avoir plus de choix ?

Pour chaque idée (moins de m², plus de budget, un autre type de bien), on refait
la recherche et on garde le plus petit effort qui apporte de nouvelles communes.
"""

from collections.abc import Iterable
from dataclasses import replace

from ou_acheter import config
from ou_acheter.budget import Commune, Recherche, VentesParCommune, chercher


def garder_a_portee(resultats: list[dict]) -> list[dict]:
    """Garde les communes qui ont assez de clés."""
    return [r for r in resultats if r["cles"] is not None and r["cles"] >= config.CLES_MIN]


def imaginer_surfaces(recherche: Recherche) -> Iterable[Recherche]:
    """Propose un logement un peu plus petit."""
    for ecart in config.CONSEILS_SURFACE:
        if recherche.surface - ecart >= config.SURFACE_MIN:
            yield replace(recherche, surface=recherche.surface - ecart)


def imaginer_budgets(recherche: Recherche) -> Iterable[Recherche]:
    """Propose un budget un peu plus grand, arrondi à un montant facile à lire."""
    for part in config.CONSEILS_BUDGET:
        arrondi = config.ARRONDI_BUDGET
        ajout = max(1, round(recherche.budget * part / arrondi)) * arrondi
        if recherche.budget + ajout <= config.BUDGET_MAX:
            yield replace(recherche, budget=recherche.budget + ajout)


def imaginer_types(recherche: Recherche) -> Iterable[Recherche]:
    """Propose une maison à la place d'un appartement, ou l'inverse."""
    for type_logement in config.TYPES_LOGEMENT:
        if type_logement != recherche.type_logement:
            yield replace(recherche, type_logement=type_logement)


def conseiller(
    recherche: Recherche,
    resultats: list[dict],
    ventes: VentesParCommune,
    communes: dict[str, Commune],
    code_depart: str,
) -> list[dict]:
    """Renvoie au plus un conseil par idée, avec les communes gagnées."""
    actuelles = garder_a_portee(resultats)
    codes_actuels = {commune["code"] for commune in actuelles}
    idees = {
        "surface": imaginer_surfaces(recherche),
        "budget": imaginer_budgets(recherche),
        "type": imaginer_types(recherche),
    }

    conseils = []
    for champ, essais in idees.items():
        for essai in essais:
            possibles = garder_a_portee(chercher(essai, ventes, communes, code_depart))
            gain = len(possibles) - len(actuelles)
            if gain <= 0:
                continue
            # Les résultats sont triés par distance : la première est la plus proche.
            exemple = next(c for c in possibles if c["code"] not in codes_actuels)
            conseils.append(
                {
                    "champ": champ,
                    "valeur": essai.type_logement if champ == "type" else getattr(essai, champ),
                    "communes_en_plus": gain,
                    "exemple": exemple["nom"],
                    "distance_km": exemple["distance_km"],
                }
            )
            break
    return conseils
