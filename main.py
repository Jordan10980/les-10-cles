"""Point d'entrée du projet : python main.py."""

import sys

import requests

from ou_acheter import config
from ou_acheter.classement import communes_les_plus_cheres
from ou_acheter.telechargement import telecharger_ventes
from ou_acheter.ventes import lire_ventes, nettoyer_ventes


def en_francais(nombre: float) -> str:
    """Écrit un nombre avec des espaces : 14288 devient « 14 288 »."""
    return f"{nombre:,.0f}".replace(",", " ")


def main() -> int:
    """Affiche les 10 communes les plus chères d'Île-de-France."""
    print(f"Chargement des ventes de {config.ANNEE} (téléchargement la première fois)...")
    try:
        fichiers = telecharger_ventes()
    except requests.RequestException as erreur:
        print("Impossible de télécharger les ventes. Vérifiez votre connexion internet,")
        print(f"puis relancez le programme. Détail : {erreur}")
        return 1

    ventes = nettoyer_ventes(lire_ventes(fichiers))
    print(f"{en_francais(len(ventes))} logements vendus seuls, prêts à être comparés.\n")

    print(f"Les 10 communes les plus chères d'Île-de-France en {config.ANNEE}")
    for rang, ligne in enumerate(communes_les_plus_cheres(ventes).itertuples(), start=1):
        prix = en_francais(ligne.prix_m2_median)
        nombre = en_francais(ligne.nombre_ventes)
        print(f"{rang:>2}. {ligne.commune:<26} {prix:>7} €/m²   ({nombre} ventes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
