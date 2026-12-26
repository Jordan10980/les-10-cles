"""Estime le prix d'un logement, et dit si une annonce est au bon prix.

On fait comme un agent immobilier : on regarde à combien se sont vendus des
logements comparables. S'il y en a trop peu dans la commune, on élargit petit à
petit aux communes voisines.
"""

from dataclasses import dataclass
from statistics import median, quantiles

from ou_acheter import config
from ou_acheter.budget import (
    Commune,
    VentesParCommune,
    distance_km,
    garder_comparables,
    verifier_logement,
)


@dataclass(frozen=True)
class Bien:
    """Le logement à estimer."""

    code_commune: str
    type_logement: str
    surface: float  # en m²
    prix_demande: float | None = None  # le prix de l'annonce, s'il y en a une

    def __post_init__(self) -> None:
        """Refuse un logement impossible, avec un message compréhensible."""
        verifier_logement(self.type_logement, self.surface)
        prix = self.prix_demande
        if prix is not None and not config.BUDGET_MIN <= prix <= config.BUDGET_MAX:
            raise ValueError("Le prix demandé doit être compris entre 10 000 € et 10 000 000 €.")


def trouver_comparables(
    bien: Bien, ventes: VentesParCommune, communes: dict[str, Commune]
) -> tuple[list[float], int, float]:
    """Renvoie les prix au m² comparables, le nombre de communes et la distance utilisée."""
    depart = communes[bien.code_commune]
    distances = sorted((distance_km(depart, c), code) for code, c in communes.items())

    prix_m2: list[float] = []
    nombre_communes = 0
    for distance, code in distances:
        if distance > config.DISTANCE_MAX_ESTIMATION:
            break
        trouvees = garder_comparables(ventes.get((bien.type_logement, code), []), bien.surface)
        if trouvees:
            prix_m2 += trouvees
            nombre_communes += 1
        if len(prix_m2) >= config.VENTES_MIN_CLES:
            return prix_m2, nombre_communes, distance
    raise ValueError("Trop peu de ventes comparables dans ce secteur pour estimer ce bien.")


def donner_avis(prix_demande: float, bas: float, milieu: float, haut: float) -> dict:
    """Compare le prix de l'annonce aux ventes comparables."""
    if prix_demande < bas:
        position = "en dessous"
    elif prix_demande > haut:
        position = "au-dessus"
    else:
        position = "dedans"
    return {
        "prix_demande": prix_demande,
        "position": position,
        "ecart_pourcent": round(100 * (prix_demande / milieu - 1)),
    }


def estimer(bien: Bien, ventes: VentesParCommune, communes: dict[str, Commune]) -> dict:
    """Estime un prix et une fourchette, hors frais de notaire."""
    if bien.code_commune not in communes:
        raise ValueError("Choisissez une commune dans la liste proposée.")
    prix_m2, nombre_communes, distance = trouver_comparables(bien, ventes, communes)

    # On retire le dixième le moins cher et le dixième le plus cher.
    dixiemes = quantiles(prix_m2, n=10, method="inclusive")
    bas, milieu, haut = (
        round(prix * bien.surface, -3) for prix in (dixiemes[0], median(prix_m2), dixiemes[-1])
    )
    return {
        "bas": bas,
        "milieu": milieu,
        "haut": haut,
        "ventes": len(prix_m2),
        "nombre_communes": nombre_communes,
        "distance_km": round(distance, 1),
        "avis": donner_avis(bien.prix_demande, bas, milieu, haut) if bien.prix_demande else None,
    }
