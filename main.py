"""Point d'entrée du projet : python main.py."""

import argparse
import sys
import webbrowser

import requests

from ou_acheter import config
from ou_acheter.classement import communes_les_plus_cheres
from ou_acheter.contours import lire_contours
from ou_acheter.serveur import Service, creer_serveur
from ou_acheter.telechargement import telecharger_contours, telecharger_ventes
from ou_acheter.ventes import lire_ventes, nettoyer_ventes, ranger_par_commune


def en_francais(nombre: float) -> str:
    """Écrit un nombre avec des espaces : 14288 devient « 14 288 »."""
    return f"{nombre:,.0f}".replace(",", " ")


def preparer_service() -> Service:
    """Charge toutes les données et affiche le top 10 des communes."""
    ventes = nettoyer_ventes(lire_ventes(telecharger_ventes()))
    carte, communes = lire_contours(telecharger_contours())
    print(f"{en_francais(len(ventes))} logements vendus seuls, prêts à être comparés.\n")

    plus_cheres = communes_les_plus_cheres(ventes).to_dict("records")
    print(f"Les 10 communes les plus chères d'Île-de-France en {config.ANNEE}")
    for rang, ligne in enumerate(plus_cheres, start=1):
        prix = en_francais(ligne["prix_m2_median"])
        nombre = en_francais(ligne["nombre_ventes"])
        print(f"{rang:>2}. {ligne['commune']:<26} {prix:>7} €/m²   ({nombre} ventes)")

    return Service(ranger_par_commune(ventes), communes, carte, plus_cheres)


def main(arguments: list[str] | None = None) -> int:
    """Prépare les données, puis ouvre le site dans le navigateur."""
    options = argparse.ArgumentParser(description="Où acheter avec mon budget en Île-de-France ?")
    options.add_argument("--port", type=int, default=config.PORT, help="port du site")
    options.add_argument(
        "--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur"
    )
    choix = options.parse_args(arguments)

    print(f"Chargement des ventes de {config.ANNEE} (téléchargement la première fois)...")
    try:
        service = preparer_service()
    except requests.RequestException as erreur:
        print("Impossible de télécharger les données. Vérifiez votre connexion internet,")
        print(f"puis relancez le programme. Détail : {erreur}")
        return 1

    with creer_serveur(service, choix.port) as serveur:
        adresse = f"http://{config.ADRESSE}:{serveur.server_port}"
        print(f"\nLe site est prêt : {adresse}")
        print("Pour l'arrêter, appuyez sur Ctrl + C.")
        if not choix.sans_navigateur:
            webbrowser.open(adresse)
        try:
            serveur.serve_forever()
        except KeyboardInterrupt:
            print("\nÀ bientôt !")
    return 0


if __name__ == "__main__":
    sys.exit(main())
