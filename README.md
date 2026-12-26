# 🏠 Où acheter avec mon budget en Île-de-France ?

> 🚧 Projet construit étape par étape. **Étape 1 sur 5 terminée** : des données fiables et le top 10
> des communes les plus chères.

## Objectif

Aider une personne qui veut acheter un logement à savoir **où c'est possible avec son budget**, à
partir des ventes réelles de 2024, et non des prix affichés dans les annonces.

## Installation

Il faut [Python](https://www.python.org/downloads/) 3.10 ou plus récent.

```bash
pip install -r requirements.txt
```

<details>
<summary>💡 Une erreur « externally-managed-environment » ? Cliquez ici</summary>

Créez d'abord un espace réservé au projet, puis relancez l'installation.

Sur Mac ou Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Sur Windows :

```powershell
python -m venv .venv
.venv\Scripts\activate
```

</details>

## Lancement

```bash
python main.py
```

Au premier lancement, le programme télécharge environ 10 Mo de données. Ensuite, il les réutilise.
Aucune clé d'API n'est nécessaire.

## Architecture

| Fichier | Son rôle |
| --- | --- |
| `main.py` | Lance le programme et affiche le résultat |
| `ou_acheter/config.py` | Rassemble tous les réglages |
| `ou_acheter/telechargement.py` | Va chercher les ventes sur data.gouv.fr |
| `ou_acheter/ventes.py` | Nettoie les ventes : une ligne = un logement vendu |
| `ou_acheter/classement.py` | Classe les communes par prix |
| `tests/` | Vérifie que chaque règle fonctionne |

## Tests

```bash
pytest
```

Pour mesurer la couverture et vérifier le style du code :

```bash
pytest --cov=ou_acheter --cov=main
ruff check .
```

## Choix et limites

**Une vente peut occuper plusieurs lignes.** Chaque ligne répète le prix total. Si on l'oublie, un
immeuble vendu en bloc donne des prix absurdes : Bondy arrive première, à plus d'un million d'euros
le m² en moyenne.

| Choix | Pourquoi |
| --- | --- |
| Garder les ventes d'un seul logement | Sinon, impossible de savoir combien coûte chaque logement |
| Accepter une cave ou un parking en plus | C'est très courant, et cela change peu le prix |
| Écarter les ventes avec une boutique | On ne sait pas quelle part du prix revient au logement |
| Écarter moins de 9 m², et les prix hors de 1 000 à 30 000 €/m² | Ce sont surtout des erreurs ou des ventes en famille |
| Utiliser le prix médian, pas la moyenne | Quelques ventes hors norme ne le font pas bouger |
| Classer à partir de 20 ventes | Avec moins, le prix dépend trop du hasard |

**Ce que le programme ne sait pas :**

- l'état du logement, son étage ou sa vue ;
- le prix des logements neufs vendus sur plan, qui sont écartés ;
- les prix d'aujourd'hui : les ventes datent de 2024.

**Source :** [ventes 2024 (DVF géolocalisées)](https://files.data.gouv.fr/geo-dvf/latest/csv/2024/departements/),
data.gouv.fr.

## Utilisation de l'IA

- **Modèle :** Claude Opus 5.6, dans Claude Code.
- **Ce qui a marché :** explorer les données avant d'écrire le programme. C'est ce qui a révélé le
  problème des ventes sur plusieurs lignes.
- **Ce qu'il a fallu corriger :** supprimer simplement les lignes en double ne suffisait pas. Deux
  appartements jumeaux auraient été comptés comme un seul, au prix des deux. Un test vérifie ce cas.

## Captures d'écran

```text
Les 10 communes les plus chères d'Île-de-France en 2024
 1. Paris 6e Arrondissement     14 343 €/m²   (693 ventes)
 2. Paris 7e Arrondissement     13 594 €/m²   (737 ventes)
 3. Paris 4e Arrondissement     12 534 €/m²   (441 ventes)
 4. Paris 1er Arrondissement    12 450 €/m²   (242 ventes)
 5. Paris 8e Arrondissement     12 138 €/m²   (570 ventes)
 6. Paris 5e Arrondissement     11 704 €/m²   (761 ventes)
 7. Paris 3e Arrondissement     11 691 €/m²   (538 ventes)
 8. Paris 2e Arrondissement     11 242 €/m²   (328 ventes)
 9. Paris 16e Arrondissement    10 753 €/m²   (1 938 ventes)
10. Paris 9e Arrondissement     10 556 €/m²   (937 ventes)
```
