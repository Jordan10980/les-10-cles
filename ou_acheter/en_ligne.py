"""Fabrique la version en ligne du site, qui fonctionne sans serveur.

La page, les données et le code Python du calcul sont copiés dans un dossier.
Le navigateur exécute ensuite ce même code Python grâce à Pyodide.
"""

import json
import shutil
from pathlib import Path

from ou_acheter import config
from ou_acheter.service import Service

# Les seuls fichiers Python dont le navigateur a besoin (la même liste est dans app.js).
FICHIERS_PYTHON = (
    "__init__.py",
    "config.py",
    "budget.py",
    "conseils.py",
    "estimation.py",
    "service.py",
)


def fabriquer_site(service: Service, carte: dict, destination: Path) -> None:
    """Écrit le site complet dans le dossier demandé."""
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError(f"Le dossier « {destination} » n'est pas vide.")

    shutil.copytree(config.DOSSIER_SITE, destination, dirs_exist_ok=True)
    page = destination / "index.html"
    contenu = page.read_text(encoding="utf-8")
    page.write_text(
        contenu.replace('data-python="serveur"', 'data-python="navigateur"'), encoding="utf-8"
    )

    dossier_python = destination / "ou_acheter"
    dossier_python.mkdir()
    for nom in FICHIERS_PYTHON:
        shutil.copy(Path(__file__).with_name(nom), dossier_python / nom)

    dossier_donnees = destination / "donnees"
    dossier_donnees.mkdir()
    (dossier_donnees / "service.json").write_text(service.exporter(), encoding="utf-8")
    (dossier_donnees / "carte.json").write_text(
        json.dumps(carte, separators=(",", ":")), encoding="utf-8"
    )
