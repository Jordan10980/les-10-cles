"""Vérifie le calcul des 10 clés."""

import pytest

from ou_acheter.budget import (
    Commune,
    Recherche,
    chercher,
    compter_cles,
    distance_km,
    noter_commune,
)

PARIS = Commune("75101", "Paris 1er", 48.8626, 2.3363)
MEAUX = Commune("77284", "Meaux", 48.9573, 2.8883)
# 324 000 euros en tout = 300 000 euros pour le logement + 8 % de frais.
RECHERCHE = Recherche(budget=324_000, surface=60, type_logement="Appartement")


def test_les_frais_de_notaire_sont_retires_du_budget():
    """Le budget est le total que l'on paie, frais compris."""
    assert RECHERCHE.prix_max == pytest.approx(300_000)


@pytest.mark.parametrize(
    ("dans_budget", "total", "cles"),
    [(0, 20, 0), (14, 20, 7), (20, 20, 10), (1, 200, 1), (199, 200, 9)],
)
def test_compter_cles(dans_budget, total, cles):
    """0 et 10 sont réservés à « aucune vente » et « toutes les ventes »."""
    assert compter_cles(dans_budget, total) == cles


def test_noter_une_commune():
    """7 logements à 4 000 €/m² sont possibles, 3 à 6 000 €/m² ne le sont pas."""
    note = noter_commune(RECHERCHE, [(60, 4_000)] * 7 + [(60, 6_000)] * 3)
    assert note == {
        "cles": 7,
        "dans_budget": 7,
        "ventes": 10,
        "prix_median": 240_000,
        "budget_conseille": 260_000,
    }


def test_le_budget_conseille_suffit_tout_juste():
    """Avec ce budget on obtient 5 clés, et avec un peu moins on ne les a plus."""
    ventes = [(60, 4_000 + 100 * i) for i in range(11)]
    budget = noter_commune(RECHERCHE, ventes)["budget_conseille"]
    assez = Recherche(budget, 60, "Appartement")
    trop_peu = Recherche(budget - 1_001, 60, "Appartement")
    assert noter_commune(assez, ventes)["cles"] == 5
    assert noter_commune(trop_peu, ventes)["cles"] == 4


@pytest.mark.parametrize("prix", [125_000, 250_000, 500_000])
def test_le_budget_conseille_suffit_malgre_les_decimales(prix):
    """37 x (250 000 / 37) donne 250 000,00000001 : ce n'est pas « trop cher »."""
    ventes = [(37, prix / 37)] * 10
    budget = noter_commune(Recherche(100_000, 37, "Maison"), ventes)["budget_conseille"]
    assert budget == prix * 1.08
    assert noter_commune(Recherche(budget, 37, "Maison"), ventes)["cles"] == 10


def test_seules_les_surfaces_proches_comptent():
    """Pour 60 m², on compare de 45 à 75 m²."""
    ventes = [(45, 4_000)] * 5 + [(75, 4_000)] * 5 + [(44, 4_000), (76, 4_000)]
    assert noter_commune(RECHERCHE, ventes)["ventes"] == 10


def test_trop_peu_de_ventes_ne_donne_pas_de_cles():
    """Avec 9 ventes, on préfère dire que l'on ne sait pas."""
    assert noter_commune(RECHERCHE, [(60, 4_000)] * 9)["cles"] is None


@pytest.mark.parametrize(
    "erreur",
    [
        {"budget": 0},
        {"budget": float("nan")},
        {"budget": float("inf")},
        {"surface": 2},
        {"surface": 5_000},
        {"type_logement": "Château"},
    ],
)
def test_une_demande_impossible_est_refusee(erreur):
    """Chaque valeur est vérifiée avant le calcul."""
    demande = {"budget": 300_000, "surface": 60, "type_logement": "Maison"}
    with pytest.raises(ValueError, match="doit être|Choisissez"):
        Recherche(**demande | erreur)


def test_distance_entre_paris_et_meaux():
    """Environ 42 km à vol d'oiseau."""
    assert distance_km(PARIS, MEAUX) == pytest.approx(42, abs=1)


def test_chercher_classe_par_distance():
    """La commune de départ vient en premier, et on ne mélange pas les types."""
    communes = {c.code: c for c in (PARIS, MEAUX)}
    ventes = {
        ("Appartement", "77284"): [(60, 3_000)] * 10,
        ("Maison", "75101"): [(60, 3_000)] * 10,
    }
    paris, meaux = chercher(RECHERCHE, ventes, communes, "75101")
    assert (paris["nom"], paris["distance_km"], paris["cles"]) == ("Paris 1er", 0, None)
    assert (meaux["nom"], meaux["cles"]) == ("Meaux", 10)


def test_chercher_refuse_une_commune_inconnue():
    """Le point de départ doit exister."""
    with pytest.raises(ValueError, match="liste"):
        chercher(RECHERCHE, {}, {}, "99999")
