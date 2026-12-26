"""Prépare les réponses envoyées à la page web.

Ce fichier n'utilise que Python, sans bibliothèque à installer. Il fonctionne donc
à deux endroits : sur l'ordinateur (serveur.py) et dans le navigateur (site en ligne).
"""

import json
from dataclasses import asdict
from urllib.parse import parse_qs, urlsplit

from ou_acheter import config
from ou_acheter.budget import Commune, Recherche, VentesParCommune, chercher
from ou_acheter.conseils import conseiller
from ou_acheter.estimation import Bien, estimer


class Service:
    """Garde les données en mémoire pour répondre tout de suite."""

    def __init__(
        self,
        ventes: VentesParCommune,
        communes: dict[str, Commune],
        plus_cheres: list[dict],
        evolutions: dict,
    ) -> None:
        """Reçoit les ventes, les communes, le top 10 et l'évolution des prix."""
        self.ventes = ventes
        self.communes = communes
        self.plus_cheres = plus_cheres
        self.evolutions = evolutions

    def repondre(self, adresse: str) -> tuple[int, str]:
        """Renvoie le code de la réponse (200 = tout va bien) et son contenu en JSON."""
        morceaux = urlsplit(adresse)
        demande = {nom: valeurs[0] for nom, valeurs in parse_qs(morceaux.query).items()}
        try:
            if morceaux.path == "/api/accueil":
                code, contenu = 200, self.accueillir()
            elif morceaux.path == "/api/recherche":
                code, contenu = 200, self.rechercher(demande)
            elif morceaux.path == "/api/estimation":
                code, contenu = 200, self.estimer(demande)
            else:
                code, contenu = 404, {"erreur": "Cette adresse n'existe pas."}
        except ValueError as erreur:
            code, contenu = 400, {"erreur": str(erreur)}
        return code, json.dumps(contenu, ensure_ascii=False)

    def accueillir(self) -> dict:
        """Donne ce qu'il faut pour afficher la page la première fois."""
        return {
            "communes": [{"code": c.code, "nom": c.nom} for c in self.communes.values()],
            "plus_cheres": self.plus_cheres,
            "evolution_region": self.evolutions["region"],
        }

    def rechercher(self, demande: dict[str, str]) -> dict:
        """Lit la demande de l'utilisateur et note chaque commune."""
        try:
            budget, surface = float(demande["budget"]), float(demande["surface"])
        except (KeyError, ValueError):
            raise ValueError("Indiquez un budget et une surface en chiffres.") from None

        recherche = Recherche(budget, surface, demande.get("type", ""))
        depart = demande.get("depart", "")
        resultats = chercher(recherche, self.ventes, self.communes, depart)
        return {
            "prix_max": round(recherche.prix_max),
            "frais": round(recherche.budget - recherche.prix_max),
            "communes": resultats,
            "conseils": conseiller(recherche, resultats, self.ventes, self.communes, depart),
        }

    def estimer(self, demande: dict[str, str]) -> dict:
        """Estime un bien et rappelle l'évolution des prix dans sa commune."""
        try:
            surface = float(demande["surface"])
            prix = float(demande["prix"]) if "prix" in demande else None
        except (KeyError, ValueError):
            raise ValueError("Indiquez la surface et le prix en chiffres.") from None

        bien = Bien(demande.get("commune", ""), demande.get("type", ""), surface, prix)
        evolutions = self.evolutions["communes"].get(bien.type_logement, {})
        return {
            **estimer(bien, self.ventes, self.communes),
            "evolution": evolutions.get(bien.code_commune),
        }

    def exporter(self) -> str:
        """Écrit toutes les données dans un texte, pour le site en ligne."""
        ventes: dict[str, dict] = {type_logement: {} for type_logement in config.TYPES_LOGEMENT}
        for (type_logement, code), liste in self.ventes.items():
            # On écrit le prix de vente, exact au centime. Un prix au m² arrondi
            # suffirait à faire perdre ou gagner une clé à une commune.
            ventes[type_logement][code] = [
                [surface, round(surface * prix_m2, 2)] for surface, prix_m2 in liste
            ]
        contenu = {
            "ventes": ventes,
            "communes": [asdict(commune) for commune in self.communes.values()],
            "plus_cheres": self.plus_cheres,
            "evolutions": self.evolutions,
        }
        return json.dumps(contenu, ensure_ascii=False, separators=(",", ":"))


def importer(texte: str) -> Service:
    """Recrée le service à partir du texte écrit par « exporter »."""
    contenu = json.loads(texte)
    ventes = {
        (type_logement, code): [(surface, prix / surface) for surface, prix in liste]
        for type_logement, communes in contenu["ventes"].items()
        for code, liste in communes.items()
    }
    communes = {commune["code"]: Commune(**commune) for commune in contenu["communes"]}
    return Service(ventes, communes, contenu["plus_cheres"], contenu["evolutions"])
