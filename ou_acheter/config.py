"""Tous les réglages du projet, au même endroit."""

from pathlib import Path

# Chemin relatif au projet : il fonctionne sur n'importe quel ordinateur.
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DONNEES = RACINE / "donnees"
DOSSIER_SITE = RACINE / "site"

ANNEE = 2024
ANNEE_AVANT = 2023  # pour comparer les prix
DEPARTEMENTS = ("75", "77", "78", "91", "92", "93", "94", "95")
URL_VENTES = (
    "https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/departements/{departement}.csv.gz"
)

URL_CONTOURS = (
    "https://geo.api.gouv.fr/communes?codeRegion=11"
    "&type=arrondissement-municipal,commune-actuelle&format=geojson&geometry=contour"
)

# En dehors de ces limites, ce n'est pas une vente ordinaire
# (vente à 1 euro en famille, surface mal saisie...).
SURFACE_MIN = 9  # m²
PRIX_M2_MIN = 1_000  # euros par m²
PRIX_M2_MAX = 30_000  # euros par m²

# Avec trop peu de ventes, un prix médian ne veut rien dire.
VENTES_MIN_CLASSEMENT = 20

# Le service « Les 10 clés »
TYPES_LOGEMENT = ("Appartement", "Maison")
BUDGET_MIN, BUDGET_MAX = 10_000, 10_000_000  # euros
SURFACE_MAX = 400  # m²
TAUX_FRAIS_NOTAIRE = 0.08  # environ 8 % du prix dans l'ancien
ECART_SURFACE = 0.25  # un logement comparable : 25 % plus petit ou plus grand, au maximum
VENTES_MIN_CLES = 10  # il faut au moins 10 ventes pour dire « x sur 10 »

# Les conseils
CLES_MIN = 5  # une commune est « à portée » à partir de 5 clés sur 10
CONSEILS_SURFACE = (5, 10, 15)  # m² en moins, du plus petit effort au plus grand
CONSEILS_BUDGET = (0.05, 0.10, 0.20)  # part du budget en plus
ARRONDI_BUDGET = 5_000  # euros

# L'estimation d'un bien et l'évolution des prix
DISTANCE_MAX_ESTIMATION = 15  # km : au-delà, une vente ne nous apprend plus grand-chose
PART_CACHEE = 0.2  # part des ventes cachées pour évaluer l'estimation
VENTES_MIN_EVOLUTION = 50  # par an et par commune, sinon le hasard l'emporte

# Le site, visible seulement depuis cet ordinateur
ADRESSE = "127.0.0.1"
PORT = 8000

# Communes fusionnées depuis 2024 : ancien code -> (nouveau code, nouveau nom).
# Pierrefitte-sur-Seine a rejoint Saint-Denis le 1er janvier 2025.
COMMUNES_FUSIONNEES = {"93059": ("93066", "Saint-Denis")}
