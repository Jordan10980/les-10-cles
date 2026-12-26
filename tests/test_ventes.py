"""Vérifie les règles de nettoyage sur de petites ventes inventées."""

import pandas as pd
import pytest

from ou_acheter.ventes import COLONNES_LUES, LOCAL_COMMERCIAL, lire_ventes, nettoyer_ventes


def ligne(**changements):
    """Fabrique une ligne ordinaire : un appartement de 50 m² vendu 200 000 euros."""
    modele = dict.fromkeys(COLONNES_LUES)
    modele.update(
        id_mutation="vente-1",
        id_parcelle="parcelle-1",
        nature_mutation="Vente",
        type_local="Appartement",
        surface_reelle_bati=50.0,
        nombre_pieces_principales=2.0,
        valeur_fonciere=200_000.0,
        code_commune="92012",
        nom_commune="Boulogne-Billancourt",
    )
    return modele | changements


def nettoyer(*lignes):
    """Nettoie quelques lignes fabriquées à la main."""
    return nettoyer_ventes(pd.DataFrame(lignes, columns=COLONNES_LUES))


def test_calcule_le_prix_au_m2():
    """200 000 euros pour 50 m², cela fait 4 000 euros par m²."""
    assert nettoyer(ligne())["prix_m2"].tolist() == [4_000]


def test_maison_repetee_pour_chaque_terrain_compte_une_fois():
    """Une maison avec cour et jardin reste une seule maison."""
    cour = ligne(type_local="Maison", code_nature_culture="S", surface_terrain=100.0)
    jardin = ligne(type_local="Maison", code_nature_culture="J", surface_terrain=300.0)
    assert len(nettoyer(cour, jardin)) == 1


def test_appartements_jumeaux_sont_deux_logements():
    """Deux appartements identiques vendus ensemble : prix de chacun inconnu."""
    assert nettoyer(ligne(), ligne()).empty


def test_immeuble_vendu_en_bloc_est_ecarte():
    """Le prix de l'immeuble n'est pas celui de chaque appartement."""
    assert nettoyer(ligne(lot1_numero="1"), ligne(lot1_numero="2")).empty


def test_cave_vendue_avec_le_logement_est_acceptee():
    """Une cave ou un parking n'empêche pas de garder la vente."""
    cave = ligne(type_local="Dépendance", surface_reelle_bati=None)
    assert len(nettoyer(ligne(), cave)) == 1


def test_logement_vendu_avec_une_boutique_est_ecarte():
    """On ne sait pas quelle part du prix revient au logement."""
    assert nettoyer(ligne(), ligne(type_local=LOCAL_COMMERCIAL)).empty


@pytest.mark.parametrize(
    "anomalie",
    [
        {"valeur_fonciere": 1.0},
        {"valeur_fonciere": 90_000_000.0},
        {"valeur_fonciere": None},
        {"surface_reelle_bati": 5.0},
        {"surface_reelle_bati": None},
        {"nature_mutation": "Echange"},
    ],
)
def test_ventes_anormales_sont_ecartees(anomalie):
    """Prix ou surface impossibles, et échanges, ne comptent pas."""
    ordinaire = ligne(id_mutation="vente-ordinaire")
    assert len(nettoyer(ordinaire, ligne(**anomalie))) == 1


def test_commune_fusionnee_est_rattachee():
    """Pierrefitte-sur-Seine fait partie de Saint-Denis depuis 2025."""
    ventes = nettoyer(ligne(code_commune="93059", nom_commune="Pierrefitte-sur-Seine"))
    assert ventes[["code_commune", "commune"]].values.tolist() == [["93066", "Saint-Denis"]]


def test_lit_et_reunit_plusieurs_fichiers(tmp_path):
    """Les fichiers sont réunis et les codes gardent leur zéro du début."""
    fichiers = [tmp_path / "a.csv.gz", tmp_path / "b.csv.gz"]
    for fichier in fichiers:
        pd.DataFrame([ligne(lot1_numero="007")]).to_csv(fichier, index=False)
    assert lire_ventes(fichiers)["lot1_numero"].tolist() == ["007", "007"]
