"""Télécharge les ventes et les contours des communes (sites publics)."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from ou_acheter import config

DELAI_MAX = 60  # secondes sans réponse avant d'abandonner


def telecharger_fichier(url: str, destination: Path) -> Path:
    """Télécharge un fichier, sauf s'il est déjà sur l'ordinateur."""
    if destination.exists():
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    reponse = requests.get(url, timeout=DELAI_MAX)
    reponse.raise_for_status()

    # On écrit d'abord dans un fichier provisoire : si le programme est coupé
    # au milieu, on ne garde jamais un fichier abîmé.
    provisoire = destination.with_name(destination.name + ".part")
    provisoire.write_bytes(reponse.content)
    provisoire.replace(destination)
    return destination


def telecharger_ventes(annee: int = config.ANNEE) -> list[Path]:
    """Télécharge en parallèle les ventes de chaque département."""

    def telecharger_departement(departement: str) -> Path:
        url = config.URL_VENTES.format(annee=annee, departement=departement)
        destination = config.DOSSIER_DONNEES / f"ventes_{annee}_{departement}.csv.gz"
        return telecharger_fichier(url, destination)

    with ThreadPoolExecutor(max_workers=4) as equipe:
        return list(equipe.map(telecharger_departement, config.DEPARTEMENTS))


def telecharger_contours() -> Path:
    """Télécharge les contours des communes d'Île-de-France."""
    return telecharger_fichier(config.URL_CONTOURS, config.DOSSIER_DONNEES / "contours.geojson")
