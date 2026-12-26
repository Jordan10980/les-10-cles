"""Vérifie la version en ligne du site."""

import json
import re
import subprocess
import sys

import pytest

from ou_acheter import config
from ou_acheter.budget import Commune
from ou_acheter.en_ligne import FICHIERS_PYTHON, fabriquer_site
from ou_acheter.service import Service, importer

RECHERCHE = "/api/recherche?budget=300000&surface=60&type=Appartement&depart=77284"

ESTIMATION = "/api/estimation?commune=77284&type=Appartement&surface=60&prix=300000"
EVOLUTIONS = {
    "region": {"Appartement": {"pourcent": -4}},
    "communes": {"Appartement": {"77284": {"pourcent": -5}}},
}


@pytest.fixture
def service():
    """Un service avec une seule commune et douze ventes."""
    communes = {"77284": Commune("77284", "Meaux (77)", 48.96, 2.89)}
    prix = [199_999.99, 277_777, 277_778, 300_001, 415_000, 500_000]
    ventes = {("Appartement", "77284"): [(s, p / s) for s in (47, 53, 61, 73) for p in prix]}
    return Service(ventes, communes, [{"commune": "Meaux"}], EVOLUTIONS)


def test_les_donnees_exportees_donnent_les_memes_reponses(service):
    """Le site en ligne doit répondre exactement comme l'ordinateur."""
    copie = importer(service.exporter())
    assert copie.ventes == service.ventes
    for adresse in ("/api/accueil", RECHERCHE, ESTIMATION):
        assert copie.repondre(adresse) == service.repondre(adresse)


def test_fabriquer_site(service, tmp_path):
    """Le dossier contient la page, les données et le code Python."""
    fabriquer_site(service, {"features": []}, tmp_path / "site")
    page = (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert 'data-python="navigateur"' in page
    assert json.loads((tmp_path / "site/donnees/carte.json").read_text()) == {"features": []}

    # Le code copié doit marcher seul, sans pandas ni requests (option -S).
    programme = (
        "from pathlib import Path; from ou_acheter.service import importer;"
        "texte = Path('donnees/service.json').read_text(encoding='utf-8');"
        f"print(importer(texte).repondre({RECHERCHE!r})[0])"
    )
    resultat = subprocess.run(  # noqa: S603 (commande écrite ici, sans saisie extérieure)
        [sys.executable, "-S", "-c", programme],
        cwd=tmp_path / "site",
        capture_output=True,
        text=True,
        check=True,
    )
    assert resultat.stdout.strip() == "200"


def test_ne_remplace_pas_un_dossier_existant(service, tmp_path):
    """On n'écrase jamais les fichiers de l'utilisateur."""
    (tmp_path / "important.txt").touch()
    with pytest.raises(FileExistsError):
        fabriquer_site(service, {}, tmp_path)


def test_la_page_utilise_le_meme_seuil_de_cles():
    """Python et la page doivent être d'accord sur « à portée »."""
    script = (config.DOSSIER_SITE / "app.js").read_text(encoding="utf-8")
    assert f"const CLES_MIN_LISTE = {config.CLES_MIN};" in script


def test_la_page_charge_les_memes_fichiers_python():
    """La liste de app.js doit rester identique à celle de Python."""
    script = (config.DOSSIER_SITE / "app.js").read_text(encoding="utf-8")
    liste = re.search(r"FICHIERS_PYTHON = (\[.*?\]);", script).group(1)
    assert json.loads(liste) == list(FICHIERS_PYTHON)
