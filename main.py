"""Point d'entrée du projet : python main.py."""

import argparse
import sys
import webbrowser
from pathlib import Path

import requests

from ou_acheter import config
from ou_acheter.classement import communes_les_plus_cheres
from ou_acheter.contours import lire_contours
from ou_acheter.en_ligne import fabriquer_site
from ou_acheter.evaluation import evaluer
from ou_acheter.evolution import calculer_evolutions
from ou_acheter.serveur import creer_serveur
from ou_acheter.service import Service
from ou_acheter.telechargement import telecharger_contours, telecharger_ventes
from ou_acheter.ventes import lire_ventes, nettoyer_ventes, ranger_par_commune


def en_francais(nombre: float) -> str:
    """Écrit un nombre avec des espaces : 14288 devient « 14 288 »."""
    return f"{nombre:,.0f}".replace(",", " ")


def preparer_service() -> tuple[Service, dict]:
    """Charge les données, affiche le top 10, et renvoie le service et la carte."""
    ventes = nettoyer_ventes(lire_ventes(telecharger_ventes(config.ANNEE)))
    ventes_avant = nettoyer_ventes(lire_ventes(telecharger_ventes(config.ANNEE_AVANT)))
    carte, communes = lire_contours(telecharger_contours())
    print(f"{en_francais(len(ventes))} logements vendus seuls, prêts à être comparés.\n")

    plus_cheres = communes_les_plus_cheres(ventes).to_dict("records")
    print(f"Les 10 communes les plus chères d'Île-de-France en {config.ANNEE}")
    for rang, ligne in enumerate(plus_cheres, start=1):
        prix = en_francais(ligne["prix_m2_median"])
        nombre = en_francais(ligne["nombre_ventes"])
        print(f"{rang:>2}. {ligne['commune']:<26} {prix:>7} €/m²   ({nombre} ventes)")

    evolutions = calculer_evolutions(ventes_avant, ventes)
    return Service(ranger_par_commune(ventes), communes, plus_cheres, evolutions), carte


def afficher_evaluation(service: Service) -> None:
    """Montre si l'on peut faire confiance à l'estimation."""
    resultat = evaluer(service.ventes, service.communes)
    print(f"\nExamen de l'estimation sur {resultat['estimations']} ventes jamais vues")
    print(f"- erreur médiane : {resultat['erreur_mediane']} %")
    print(f"- vrai prix dans la fourchette : {resultat['dans_la_fourchette']} % des cas")
    print(f"- sans réponse, faute de ventes comparables : {resultat['sans_reponse']}")


def main(arguments: list[str] | None = None) -> int:
    """Prépare les données, puis ouvre le site dans le navigateur."""
    options = argparse.ArgumentParser(description="Où acheter avec mon budget en Île-de-France ?")
    options.add_argument("--port", type=int, default=config.PORT, help="port du site")
    options.add_argument(
        "--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur"
    )
    options.add_argument(
        "--fabriquer-site", type=Path, metavar="DOSSIER", help="écrire la version en ligne du site"
    )
    options.add_argument(
        "--evaluer", action="store_true", help="mesurer la qualité de l'estimation"
    )
    choix = options.parse_args(arguments)

    print(f"Chargement des ventes de {config.ANNEE_AVANT} et {config.ANNEE}...")
    print("La première fois, le téléchargement prend un peu plus de temps.")
    try:
        service, carte = preparer_service()
    except requests.RequestException as erreur:
        print("Impossible de télécharger les données. Vérifiez votre connexion internet,")
        print(f"puis relancez le programme. Détail : {erreur}")
        return 1

    if choix.evaluer:
        afficher_evaluation(service)
        return 0

    if choix.fabriquer_site:
        try:
            fabriquer_site(service, carte, choix.fabriquer_site)
        except FileExistsError as erreur:
            print(f"\n{erreur} Choisissez un autre dossier.")
            return 1
        print(f"\nLe site en ligne est prêt dans le dossier « {choix.fabriquer_site} ».")
        return 0

    with creer_serveur(service, carte, choix.port) as serveur:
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
