"""Vérifie les conseils donnés à l'utilisateur."""

from ou_acheter.budget import Commune, Recherche, chercher
from ou_acheter.conseils import conseiller

COMMUNES = {
    "A": Commune("A", "Départ", 48.85, 2.35),
    "B": Commune("B", "Proche", 48.90, 2.35),
    "C": Commune("C", "Loin", 49.10, 2.35),
}


def demander(ventes, budget=108_000, surface=50, type_logement="Appartement"):
    """Cherche puis demande des conseils, rangés par champ à changer."""
    recherche = Recherche(budget, surface, type_logement)
    resultats = chercher(recherche, ventes, COMMUNES, "A")
    conseils = conseiller(recherche, resultats, ventes, COMMUNES, "A")
    return {conseil["champ"]: conseil for conseil in conseils}


def test_propose_le_plus_petit_effort_et_la_commune_la_plus_proche():
    """À 2 200 €/m² il manque un peu : 5 m² de moins ou 20 000 euros de plus."""
    ventes = {("Appartement", code): [(48, 2_200)] * 10 for code in ("B", "C")}
    conseils = demander(ventes)
    assert conseils["surface"] == {
        "champ": "surface",
        "valeur": 45,
        "communes_en_plus": 2,
        "exemple": "Proche",
        "distance_km": 5.6,
    }
    # Il faut 110 000 € + 8 % de frais = 118 800 €. Les ajouts essayés : 5 000, 10 000, 20 000.
    assert conseils["budget"]["valeur"] == 128_000


def test_va_plus_loin_si_le_premier_effort_ne_suffit_pas():
    """À 2 450 €/m², 5 m² de moins ne changent rien : on propose 10 m²."""
    conseils = demander({("Appartement", "B"): [(45, 2_450)] * 10})
    assert conseils["surface"]["valeur"] == 40


def test_propose_un_autre_type_de_bien():
    """Une maison peut coûter moins cher qu'un appartement."""
    conseils = demander({("Maison", "B"): [(50, 1_500)] * 10})
    assert conseils["type"]["valeur"] == "Maison"
    assert list(conseils) == ["type"]


def test_ne_dit_rien_quand_rien_ne_change():
    """Pas de conseil inutile si tout est déjà à portée."""
    assert demander({("Appartement", "B"): [(50, 1_500)] * 10}) == {}


def test_reste_dans_les_limites():
    """On ne propose jamais une surface sous 9 m² ni un budget hors limites."""
    ventes = {("Appartement", "B"): [(10, 30_000)] * 10}
    assert demander(ventes, budget=10_000, surface=10) == {}
    assert demander(ventes, budget=10_000_000, surface=400) == {}
