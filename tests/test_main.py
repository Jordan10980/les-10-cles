"""Vérifie ce que voit l'utilisateur dans le terminal."""

import pandas as pd
import pytest
import requests

import main


class FauxServeur:
    """Imite un serveur que l'utilisateur arrête aussitôt."""

    server_port = 8000

    def __enter__(self):
        """Ouvre le serveur."""
        return self

    def __exit__(self, *details):
        """Ferme le serveur."""

    def serve_forever(self):
        """Simule Ctrl + C."""
        raise KeyboardInterrupt


def test_affiche_le_classement(monkeypatch, capsys):
    """Le classement montre la commune, son prix et son nombre de ventes."""
    ventes = pd.DataFrame(
        {
            "code_commune": "75106",
            "commune": "Paris 6e",
            "type": "Appartement",
            "surface": 50.0,
            "prix_m2": [14_288.0] * 20,
        }
    )
    monkeypatch.setattr(main, "telecharger_ventes", lambda: [])
    monkeypatch.setattr(main, "telecharger_contours", lambda: None)
    monkeypatch.setattr(main, "lire_contours", lambda fichier: ({}, {}))
    monkeypatch.setattr(main, "lire_ventes", lambda fichiers: None)
    monkeypatch.setattr(main, "nettoyer_ventes", lambda brut: ventes)

    service, _ = main.preparer_service()

    assert "Paris 6e" in (affichage := capsys.readouterr().out)
    assert "14 288 €/m²" in affichage
    assert service.ventes == {("Appartement", "75106"): [(50, 14_288)] * 20}


@pytest.mark.parametrize(("options", "ouvertures"), [([], 1), (["--sans-navigateur"], 0)])
def test_ouvre_le_site_puis_s_arrete(monkeypatch, capsys, options, ouvertures):
    """Le navigateur s'ouvre, sauf si l'on demande le contraire."""
    pages = []
    monkeypatch.setattr(main, "preparer_service", lambda: (None, {}))
    monkeypatch.setattr(main, "creer_serveur", lambda service, carte, port: FauxServeur())
    monkeypatch.setattr(main.webbrowser, "open", pages.append)
    assert main.main(options) == 0
    assert pages == ["http://127.0.0.1:8000"] * ouvertures
    assert "À bientôt" in capsys.readouterr().out


def test_fabrique_le_site_en_ligne(monkeypatch, tmp_path):
    """Avec --fabriquer-site, on écrit le site sans lancer de serveur."""
    appels = []
    monkeypatch.setattr(main, "preparer_service", lambda: ("service", "carte"))
    monkeypatch.setattr(main, "fabriquer_site", lambda *details: appels.append(details))
    assert main.main(["--fabriquer-site", str(tmp_path)]) == 0
    assert appels == [("service", "carte", tmp_path)]


def test_explique_une_panne_internet(monkeypatch, capsys):
    """Sans internet, un message clair remplace une erreur technique."""

    def panne():
        raise requests.ConnectionError("hors ligne")

    monkeypatch.setattr(main, "telecharger_ventes", panne)
    assert main.main([]) == 1
    assert "connexion internet" in capsys.readouterr().out
