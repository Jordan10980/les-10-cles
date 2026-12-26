"""Un petit site web, visible seulement depuis cet ordinateur."""

import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from ou_acheter import config
from ou_acheter.service import Service


class Gestionnaire(SimpleHTTPRequestHandler):
    """Envoie les fichiers du dossier « site » et les réponses du service."""

    def __init__(self, *args, service: Service, carte: str, **kwargs) -> None:
        """Associe le service et la carte au site."""
        self.service = service
        self.carte = carte
        super().__init__(*args, directory=str(config.DOSSIER_SITE), **kwargs)

    def do_GET(self) -> None:  # noqa: N802 (nom imposé par Python)
        """Répond à une demande du navigateur."""
        if self.path == "/donnees/carte.json":
            self.envoyer(200, self.carte)
        elif self.path.startswith("/api/"):
            self.envoyer(*self.service.repondre(self.path))
        else:
            super().do_GET()

    def envoyer(self, code: int, contenu: str) -> None:
        """Envoie une réponse au format JSON."""
        corps = contenu.encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self) -> None:
        """Ajoute une protection simple et évite d'afficher une ancienne page."""
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *args) -> None:
        """Reste silencieux : l'utilisateur n'a pas besoin de ces détails."""


def creer_serveur(service: Service, carte: dict, port: int = config.PORT) -> ThreadingHTTPServer:
    """Crée le serveur, sur un autre port si le premier est déjà pris."""
    gestionnaire = partial(Gestionnaire, service=service, carte=json.dumps(carte))
    try:
        return ThreadingHTTPServer((config.ADRESSE, port), gestionnaire)
    except (OSError, OverflowError):  # port déjà pris, ou numéro impossible
        return ThreadingHTTPServer((config.ADRESSE, 0), gestionnaire)
