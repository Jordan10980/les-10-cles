"""Mesure la qualité de l'estimation sur des ventes qu'elle n'a jamais vues.

C'est l'examen final : on cache une vente sur cinq, on estime son prix avec les
autres, puis on compare au vrai prix.
"""

from random import Random
from statistics import median

from ou_acheter import config
from ou_acheter.budget import Commune, VentesParCommune
from ou_acheter.estimation import Bien, estimer


def cacher_des_ventes(
    ventes: VentesParCommune, hasard: Random
) -> tuple[VentesParCommune, list[tuple[Bien, float]]]:
    """Sépare les ventes connues des ventes cachées (avec leur vrai prix)."""
    connues: VentesParCommune = {}
    cachees = []
    for (type_logement, code), liste in ventes.items():
        connues[type_logement, code] = []
        for surface, prix_m2 in liste:
            if hasard.random() < config.PART_CACHEE and surface <= config.SURFACE_MAX:
                cachees.append((Bien(code, type_logement, surface), surface * prix_m2))
            else:
                connues[type_logement, code].append((surface, prix_m2))
    return connues, cachees


def evaluer(
    ventes: VentesParCommune, communes: dict[str, Commune], nombre: int = 3_000
) -> dict[str, float]:
    """Renvoie l'erreur médiane et la part de vrais prix dans la fourchette, en %."""
    # Toujours le même tirage : on obtient le même résultat à chaque lancement.
    hasard = Random(2024)  # noqa: S311 (tirage statistique, rien de secret)
    connues, cachees = cacher_des_ventes(ventes, hasard)
    examen = hasard.sample(cachees, min(nombre, len(cachees)))

    erreurs, dedans = [], 0
    for bien, vrai_prix in examen:
        try:
            estimation = estimer(bien, connues, communes)
        except ValueError:
            continue  # pas assez de ventes : le programme ne répond pas
        erreurs.append(abs(estimation["milieu"] - vrai_prix) / vrai_prix)
        dedans += estimation["bas"] <= vrai_prix <= estimation["haut"]
    return {
        "estimations": len(erreurs),
        "sans_reponse": len(examen) - len(erreurs),
        "erreur_mediane": round(100 * median(erreurs), 1),
        "dans_la_fourchette": round(100 * dedans / len(erreurs), 1),
    }
