"""Vérifie le téléchargement, sans jamais toucher à internet."""

import pytest
import requests

from ou_acheter import config, telechargement


class FausseReponse:
    """Imite la réponse d'un site web."""

    content = b"contenu"

    def __init__(self, erreur=None):
        """Prépare une réponse, réussie ou en erreur."""
        self.erreur = erreur

    def raise_for_status(self):
        """Signale l'erreur, s'il y en a une."""
        if self.erreur:
            raise self.erreur


def test_telecharge_une_seule_fois(monkeypatch, tmp_path):
    """Au deuxième lancement, on relit le fichier déjà présent."""
    appels = []
    monkeypatch.setattr(requests, "get", lambda url, timeout: appels.append(url) or FausseReponse())
    fichier = tmp_path / "dossier" / "ventes.csv.gz"
    for _ in range(2):
        telechargement.telecharger_fichier("https://exemple.test", fichier)
    assert fichier.read_bytes() == b"contenu"
    assert len(appels) == 1


def test_une_erreur_ne_laisse_aucun_fichier(monkeypatch, tmp_path):
    """Si le site répond mal, on ne garde pas de fichier abîmé."""
    erreur = requests.HTTPError("404")
    monkeypatch.setattr(requests, "get", lambda url, timeout: FausseReponse(erreur))
    with pytest.raises(requests.HTTPError):
        telechargement.telecharger_fichier("https://exemple.test", tmp_path / "ventes.csv.gz")
    assert list(tmp_path.iterdir()) == []


def test_telecharge_les_huit_departements(monkeypatch, tmp_path):
    """L'Île-de-France compte huit départements."""
    monkeypatch.setattr(config, "DOSSIER_DONNEES", tmp_path)
    monkeypatch.setattr(requests, "get", lambda url, timeout: FausseReponse())
    noms = [fichier.name for fichier in telechargement.telecharger_ventes(2024)]
    assert noms == [f"ventes_2024_{code}.csv.gz" for code in config.DEPARTEMENTS]


def test_telecharge_les_contours(monkeypatch, tmp_path):
    """Les contours sont rangés avec les ventes."""
    monkeypatch.setattr(config, "DOSSIER_DONNEES", tmp_path)
    monkeypatch.setattr(requests, "get", lambda url, timeout: FausseReponse())
    assert telechargement.telecharger_contours() == tmp_path / "contours.geojson"
