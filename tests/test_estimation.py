"""Vérifie l'estimation d'un bien et son évaluation."""

import pytest

from ou_acheter.budget import Commune
from ou_acheter.estimation import Bien, donner_avis, estimer
from ou_acheter.evaluation import evaluer

COMMUNES = {
    "A": Commune("A", "Ici", 48.80, 2.30),
    "B": Commune("B", "Voisine", 48.85, 2.30),  # à 5,6 km
    "C": Commune("C", "Trop loin", 49.30, 2.30),  # à 56 km
}


def test_estime_avec_les_ventes_de_la_commune():
    """Le dixième le moins cher et le dixième le plus cher sont écartés."""
    ventes = {("Maison", "A"): [(100, 1_000 * i) for i in range(1, 12)]}
    estimation = estimer(Bien("A", "Maison", 100), ventes, COMMUNES)
    assert (estimation["bas"], estimation["milieu"], estimation["haut"]) == (
        200_000,
        600_000,
        1_000_000,
    )
    assert (estimation["ventes"], estimation["distance_km"], estimation["avis"]) == (11, 0, None)


def test_elargit_aux_communes_voisines():
    """S'il manque des ventes, on va chercher la commune d'à côté."""
    ventes = {("Maison", "A"): [(100, 2_000)] * 4, ("Maison", "B"): [(100, 3_000)] * 8}
    estimation = estimer(Bien("A", "Maison", 100), ventes, COMMUNES)
    assert (estimation["ventes"], estimation["nombre_communes"]) == (12, 2)
    assert estimation["distance_km"] == 5.6


def test_refuse_d_estimer_sans_ventes_proches():
    """Des ventes à 56 km ne nous apprennent rien."""
    with pytest.raises(ValueError, match="Trop peu"):
        estimer(Bien("A", "Maison", 100), {("Maison", "C"): [(100, 2_000)] * 50}, COMMUNES)


@pytest.mark.parametrize(
    ("prix", "position", "ecart"),
    [(100, "en dessous", -50), (150, "dedans", -25), (300, "dedans", 50), (400, "au-dessus", 100)],
)
def test_donner_avis(prix, position, ecart):
    """L'annonce est comparée à la fourchette et au prix du milieu."""
    avis = donner_avis(prix, bas=150, milieu=200, haut=300)
    assert (avis["position"], avis["ecart_pourcent"]) == (position, ecart)


@pytest.mark.parametrize(
    "erreur",
    [{"surface": 3}, {"type_logement": "Château"}, {"prix_demande": 1}, {"prix_demande": -5}],
)
def test_un_bien_impossible_est_refuse(erreur):
    """Chaque valeur est vérifiée avant le calcul."""
    bien = {"code_commune": "A", "type_logement": "Maison", "surface": 100}
    with pytest.raises(ValueError, match="doit être|Choisissez"):
        Bien(**bien | erreur)


def test_evaluer_compare_aux_vrais_prix():
    """Des prix tous égaux sont devinés parfaitement ; une commune isolée est ignorée."""
    ventes = {("Maison", "A"): [(100, 2_000)] * 200, ("Maison", "C"): [(100, 2_000)] * 9}
    resultat = evaluer(ventes, COMMUNES)
    assert (resultat["erreur_mediane"], resultat["dans_la_fourchette"]) == (0, 100)
    assert resultat["sans_reponse"] >= 1
    assert resultat == evaluer(ventes, COMMUNES)  # même tirage à chaque fois
