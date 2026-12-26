"""Le cœur du service : combien de clés pour chaque commune ?

Une clé = 1 logement sur 10 que l'on aurait pu acheter. « 7 clés » veut dire :
sur 10 logements comparables vendus dans la commune, 7 étaient dans le budget.
"""

from dataclasses import dataclass
from math import asin, ceil, cos, radians, sin, sqrt
from statistics import median

from ou_acheter import config

# Pour chaque (type de logement, code commune) : la liste des (surface, prix au m²).
VentesParCommune = dict[tuple[str, str], list[tuple[float, float]]]


@dataclass(frozen=True)
class Commune:
    """Une commune, ou un arrondissement de Paris, et sa position."""

    code: str
    nom: str
    latitude: float
    longitude: float


def verifier_logement(type_logement: str, surface: float) -> None:
    """Refuse un logement impossible, avec un message compréhensible."""
    if type_logement not in config.TYPES_LOGEMENT:
        raise ValueError("Choisissez un appartement ou une maison.")
    if not config.SURFACE_MIN <= surface <= config.SURFACE_MAX:
        raise ValueError("La surface doit être comprise entre 9 et 400 m².")


@dataclass(frozen=True)
class Recherche:
    """Ce que cherche l'utilisateur."""

    budget: float  # en euros, frais de notaire compris
    surface: float  # en m²
    type_logement: str

    def __post_init__(self) -> None:
        """Refuse une demande impossible, avec un message compréhensible."""
        verifier_logement(self.type_logement, self.surface)
        if not config.BUDGET_MIN <= self.budget <= config.BUDGET_MAX:
            raise ValueError("Le budget doit être compris entre 10 000 € et 10 000 000 €.")

    @property
    def prix_max(self) -> float:
        """Le prix du logement le plus cher possible, une fois les frais retirés."""
        return round(self.budget / (1 + config.TAUX_FRAIS_NOTAIRE), 2)


def compter_cles(dans_budget: int, total: int) -> int:
    """Transforme « 14 ventes sur 20 » en « 7 clés sur 10 ».

    0 clé veut dire « aucune vente » et 10 clés « toutes les ventes » : on
    n'arrondit donc jamais jusqu'à ces deux valeurs.
    """
    if dans_budget == 0:
        return 0
    if dans_budget == total:
        return 10
    return min(9, max(1, round(10 * dans_budget / total)))


def budget_conseille(prix: list[float]) -> int:
    """Calcule le budget total, frais compris, qui donne assez de clés dans la commune."""
    total = len(prix)
    necessaires = next(n for n in range(1, total + 1) if compter_cles(n, total) >= config.CLES_MIN)
    prix_a_payer = sorted(prix)[necessaires - 1]
    # Arrondi au millier d'euros supérieur : le conseil doit toujours suffire.
    return ceil(round(prix_a_payer * (1 + config.TAUX_FRAIS_NOTAIRE), 2) / 1_000) * 1_000


def distance_km(depart: Commune, arrivee: Commune) -> float:
    """Mesure la distance à vol d'oiseau (formule de haversine)."""
    rayon_terre = 6371
    lat1, lat2 = radians(depart.latitude), radians(arrivee.latitude)
    ecart_lat = lat2 - lat1
    ecart_lon = radians(arrivee.longitude - depart.longitude)
    a = sin(ecart_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(ecart_lon / 2) ** 2
    return 2 * rayon_terre * asin(sqrt(a))


def garder_comparables(ventes: list[tuple[float, float]], surface: float) -> list[float]:
    """Renvoie les prix au m² des logements de taille proche."""
    plus_petit = surface * (1 - config.ECART_SURFACE)
    plus_grand = surface * (1 + config.ECART_SURFACE)
    return [prix_m2 for taille, prix_m2 in ventes if plus_petit <= taille <= plus_grand]


def noter_commune(recherche: Recherche, ventes: list[tuple[float, float]]) -> dict:
    """Compte les clés d'une commune à partir de ses ventes."""
    # Chaque logement comparable est ramené à la surface voulue : un 55 m² à
    # 4 000 €/m² nous dit qu'un 60 m² aurait coûté environ 240 000 €. On arrondit au
    # centime : sinon 250 000,00000001 € dépasserait un budget de 250 000 €.
    prix = [
        round(prix_m2 * recherche.surface, 2)
        for prix_m2 in garder_comparables(ventes, recherche.surface)
    ]
    if len(prix) < config.VENTES_MIN_CLES:
        return {
            "cles": None,
            "dans_budget": None,
            "ventes": len(prix),
            "prix_median": None,
            "budget_conseille": None,
        }

    dans_budget = sum(p <= recherche.prix_max for p in prix)
    return {
        "cles": compter_cles(dans_budget, len(prix)),
        "dans_budget": dans_budget,
        "ventes": len(prix),
        "prix_median": round(median(prix)),
        "budget_conseille": budget_conseille(prix),
    }


def chercher(
    recherche: Recherche,
    ventes: VentesParCommune,
    communes: dict[str, Commune],
    code_depart: str,
) -> list[dict]:
    """Note toutes les communes, de la plus proche à la plus éloignée du départ."""
    if code_depart not in communes:
        raise ValueError("Choisissez une commune dans la liste proposée.")

    depart = communes[code_depart]
    resultats = [
        {
            "code": commune.code,
            "nom": commune.nom,
            "distance_km": round(distance_km(depart, commune), 1),
            **noter_commune(recherche, ventes.get((recherche.type_logement, commune.code), [])),
        }
        for commune in communes.values()
    ]
    return sorted(resultats, key=lambda resultat: resultat["distance_km"])
