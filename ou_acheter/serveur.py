"""Un petit site web, visible seulement depuis cet ordinateur."""

import json
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from ou_acheter import config
from ou_acheter.budget import Commune, Recherche, VentesParCommune, chercher


class Service:
    """Prépare les réponses envoyées à la page web."""

    def __init__(
        self,
        ventes: VentesParCommune,
        communes: dict[str, Commune],
        carte: dict,
        plus_cheres: list[dict],
    ) -> None:
        """Garde les données en mémoire pour répondre tout de suite."""
        self.ventes = ventes
        self.communes = communes
        self.carte = carte
        self.accueil = {
            "annee": config.ANNEE,
            "communes": [{"code": c.code, "nom": c.nom} for c in communes.values()],
            "plus_cheres": plus_cheres,
        }

    def repondre(self, chemin: str, demande: dict[str, str]) -> dict:
        """Choisit la réponse selon l'adresse demandée."""
        if chemin == "/api/accueil":
            return self.accueil
        if chemin == "/api/carte":
            return self.carte
        if chemin == "/api/recherche":
            return self.rechercher(demande)
        raise LookupError("Cette adresse n'existe pas.")

    def rechercher(self, demande: dict[str, str]) -> dict:
        """Lit la demande de l'utilisateur et note chaque commune."""
        try:
            budget, surface = float(demande["budget"]), float(demande["surface"])
        except (KeyError, ValueError):
            raise ValueError("Indiquez un budget et une surface en chiffres.") from None

        recherche = Recherche(budget, surface, demande.get("type", ""))
        return {
            "prix_max": round(recherche.prix_max),
            "frais": round(recherche.budget - recherche.prix_max),
            "communes": chercher(recherche, self.ventes, self.communes, demande.get("depart", "")),
        }


class Gestionnaire(SimpleHTTPRequestHandler):
    """Envoie les fichiers du dossier « site » et les réponses du service."""

    def __init__(self, *args, service: Service, **kwargs) -> None:
        """Associe le service au site."""
        self.service = service
        super().__init__(*args, directory=str(config.DOSSIER_SITE), **kwargs)

    def do_GET(self) -> None:  # noqa: N802 (nom imposé par Python)
        """Répond à une demande du navigateur."""
        adresse = urlsplit(self.path)
        if not adresse.path.startswith("/api/"):
            super().do_GET()
            return

        demande = {nom: valeurs[0] for nom, valeurs in parse_qs(adresse.query).items()}
        try:
            self.envoyer(HTTPStatus.OK, self.service.repondre(adresse.path, demande))
        except ValueError as erreur:
            self.envoyer(HTTPStatus.BAD_REQUEST, {"erreur": str(erreur)})
        except LookupError as erreur:
            self.envoyer(HTTPStatus.NOT_FOUND, {"erreur": str(erreur)})

    def envoyer(self, statut: HTTPStatus, contenu: dict) -> None:
        """Envoie une réponse au format JSON."""
        corps = json.dumps(contenu, ensure_ascii=False).encode()
        self.send_response(statut)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self) -> None:
        """Ajoute deux protections simples à chaque réponse."""
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *args) -> None:
        """Reste silencieux : l'utilisateur n'a pas besoin de ces détails."""


def creer_serveur(service: Service, port: int = config.PORT) -> ThreadingHTTPServer:
    """Crée le serveur, sur un autre port si le premier est déjà pris."""
    gestionnaire = partial(Gestionnaire, service=service)
    try:
        return ThreadingHTTPServer((config.ADRESSE, port), gestionnaire)
    except OSError:
        return ThreadingHTTPServer((config.ADRESSE, 0), gestionnaire)
