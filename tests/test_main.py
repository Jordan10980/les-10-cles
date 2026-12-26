"""Vérifie ce que voit l'utilisateur."""

import pandas as pd
import requests

import main


def test_affiche_le_classement(monkeypatch, capsys):
    """Le classement montre la commune, son prix et son nombre de ventes."""
    ventes = pd.DataFrame(
        {"code_commune": "75106", "commune": "Paris 6e", "prix_m2": [14_288.0] * 20}
    )
    monkeypatch.setattr(main, "telecharger_ventes", lambda: [])
    monkeypatch.setattr(main, "lire_ventes", lambda fichiers: None)
    monkeypatch.setattr(main, "nettoyer_ventes", lambda brut: ventes)
    assert main.main() == 0
    affichage = capsys.readouterr().out
    assert "Paris 6e" in affichage
    assert "14 288 €/m²" in affichage


def test_explique_une_panne_internet(monkeypatch, capsys):
    """Sans internet, un message clair remplace une erreur technique."""

    def panne():
        raise requests.ConnectionError("hors ligne")

    monkeypatch.setattr(main, "telecharger_ventes", panne)
    assert main.main() == 1
    assert "connexion internet" in capsys.readouterr().out
