"""Vérifie le site, avec de vraies demandes envoyées à un vrai serveur."""

from threading import Thread

import pytest
import requests

from ou_acheter.budget import Commune
from ou_acheter.serveur import creer_serveur
from ou_acheter.service import Service

CARTE = {"type": "FeatureCollection", "features": []}
DEMANDE = {"budget": 324_000, "surface": 60, "type": "Appartement", "depart": "77284"}


@pytest.fixture(scope="module")
def service():
    """Un service avec une seule commune et dix ventes."""
    communes = {"77284": Commune("77284", "Meaux (77)", 48.96, 2.89)}
    ventes = {("Appartement", "77284"): [(60, 3_000)] * 10}
    return Service(ventes, communes, [], {"region": {}, "communes": {}})


@pytest.fixture(scope="module")
def site(service):
    """Lance le site sur un port libre pendant les tests."""
    with creer_serveur(service, CARTE, port=0) as serveur:
        Thread(target=serveur.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        yield f"http://127.0.0.1:{serveur.server_port}"
        serveur.shutdown()


def lire(adresse, **demande):
    """Envoie une demande au site."""
    return requests.get(adresse, params=demande, timeout=5)


def test_la_page_s_affiche(site):
    """L'adresse principale montre la page, avec ses protections."""
    reponse = lire(site)
    assert "Les 10 clés" in reponse.content.decode()
    assert reponse.headers["X-Content-Type-Options"] == "nosniff"


def test_une_recherche(site):
    """Une bonne demande renvoie les clés de chaque commune."""
    reponse = lire(f"{site}/api/recherche", **DEMANDE).json()
    assert (reponse["prix_max"], reponse["frais"]) == (300_000, 24_000)
    assert reponse["communes"][0]["cles"] == 10


@pytest.mark.parametrize("erreur", [{"budget": "abc"}, {"surface": ""}, {"depart": "?"}])
def test_une_mauvaise_demande_est_expliquee(site, erreur):
    """L'utilisateur reçoit un message, pas une panne."""
    reponse = lire(f"{site}/api/recherche", **DEMANDE | erreur)
    assert reponse.status_code == 400
    assert reponse.json()["erreur"]


def test_une_estimation(site):
    """L'estimation passe aussi par le site, avec ou sans prix demandé."""
    bien = {"commune": "77284", "type": "Appartement", "surface": 60}
    adresse = f"{site}/api/estimation"
    assert lire(adresse, **bien).json()["milieu"] == 180_000
    assert lire(adresse, **bien, prix=198_000).json()["avis"]["ecart_pourcent"] == 10
    assert lire(adresse, **bien, prix="cher").status_code == 400
    assert lire(adresse, **bien | {"commune": "?"}).status_code == 400


def test_accueil_carte_et_adresse_inconnue(site):
    """Les autres adresses répondent comme prévu."""
    assert lire(f"{site}/api/accueil").json()["communes"][0]["nom"] == "Meaux (77)"
    assert lire(f"{site}/donnees/carte.json").json() == CARTE
    assert lire(f"{site}/api/inconnue").status_code == 404


def test_les_autres_fichiers_du_projet_sont_inaccessibles(site):
    """On ne peut pas remonter hors du dossier « site »."""
    assert lire(f"{site}/%2e%2e/main.py").status_code == 404


def test_un_port_impossible_n_empeche_pas_de_demarrer(service):
    """99999 n'existe pas : on prend un port libre."""
    with creer_serveur(service, CARTE, 99_999) as serveur:
        assert serveur.server_port != 99_999


def test_un_port_deja_pris_n_empeche_pas_de_demarrer(service):
    """Le programme choisit alors un autre port tout seul."""
    with creer_serveur(service, CARTE, 0) as premier:
        port = premier.server_port
        with creer_serveur(service, CARTE, port) as autre:
            assert autre.server_port != port
