# 🔑 Les 10 clés : où acheter avec mon budget en Île-de-France ?

### 👉 [Essayer le site, sans rien installer](https://jordan10980.github.io/les-10-cles/)

[![Vérifier et publier](https://github.com/Jordan10980/les-10-cles/actions/workflows/site.yml/badge.svg)](https://github.com/Jordan10980/les-10-cles/actions/workflows/site.yml)

> ✅ Top 10, carte, conseils, estimation d'un bien et comparaison 2023-2024.

## Objectif

Aider une personne qui veut acheter un logement à savoir **où c'est possible avec son budget**, à
partir des ventes réelles de 2024, et non des prix affichés dans les annonces.

Vous donnez votre budget, votre surface et le type de bien. Chaque commune reçoit des clés :

> 🔑🔑🔑🔑🔑🔑🔑🔑 8 clés : sur 10 logements comparables vendus à Aubervilliers, environ 8 étaient dans
> le budget (300 000 € pour un appartement de 60 m²).

Vous indiquez aussi près de quelle commune vous voulez vivre : les plus proches s'affichent d'abord.

Et si le choix est trop petit, le site dit **quoi changer** : par exemple, « avec 5 m² de moins,
6 communes de plus ». Un clic applique le conseil. En touchant une commune trop chère, vous voyez
aussi le budget qu'il faudrait.

Enfin, une annonce vous plaît ? Décrivez le logement : le site le compare aux ventes réelles, dit si
le prix demandé est normal, et montre l'évolution des prix entre 2023 et 2024.

![La carte des communes et la liste des plus proches](docs/ordinateur.jpg)

## Installation

Il faut [Python](https://www.python.org/downloads/) 3.10 ou plus récent, et
[Git](https://git-scm.com/downloads).

```bash
git clone https://github.com/Jordan10980/les-10-cles.git
cd les-10-cles
pip install -r requirements.txt
```

<details>
<summary>💡 Une erreur à l'installation ou au lancement ? Cliquez ici</summary>

Les messages « externally-managed-environment », « command not found » ou « SyntaxError » veulent
dire que l'ordinateur n'utilise pas le bon Python. Créez un espace réservé au projet, puis relancez
l'installation : dans cet espace, `python` et `pip` sont toujours les bons.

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

Le site s'ouvre dans votre navigateur. S'il ne s'ouvre pas, copiez l'adresse affichée dans le
terminal. Pour arrêter le programme, appuyez sur `Ctrl + C`.

Au premier lancement, le programme télécharge environ 27 Mo de données. Ensuite, il les réutilise.
Aucune clé d'API n'est nécessaire. La carte a besoin d'internet, la liste fonctionne sans.

## Architecture

| Fichier | Son rôle |
| --- | --- |
| `main.py` | Prépare les données, affiche le top 10 et ouvre le site |
| `ou_acheter/config.py` | Rassemble tous les réglages |
| `ou_acheter/telechargement.py` | Va chercher les ventes et les contours des communes |
| `ou_acheter/ventes.py` | Nettoie les ventes : une ligne = un logement vendu |
| `ou_acheter/classement.py` | Classe les communes par prix |
| `ou_acheter/budget.py` | **Le cœur du service :** calcule les 10 clés |
| `ou_acheter/conseils.py` | Cherche le plus petit changement utile |
| `ou_acheter/estimation.py` | Estime un bien et donne un avis sur une annonce |
| `ou_acheter/evaluation.py` | Mesure la qualité de l'estimation |
| `ou_acheter/evolution.py` | Compare les prix de 2023 et 2024 |
| `ou_acheter/contours.py` | Prépare la carte |
| `ou_acheter/service.py` | Répond aux questions de la page |
| `ou_acheter/serveur.py` | Fait tourner le site sur l'ordinateur |
| `ou_acheter/en_ligne.py` | Fabrique la version en ligne du site |
| `site/` | La page : elle affiche, mais ne calcule rien |
| `tests/` | Vérifie que chaque règle fonctionne |
| `.github/workflows/site.yml` | À chaque envoi : vérifie le code, puis publie le site |

**Un seul calcul, deux endroits.** Avec `python main.py`, Python tourne sur l'ordinateur. Sur le site
en ligne, le même code Python tourne dans le navigateur, grâce à
[Pyodide](https://pyodide.org). Rien n'est réécrit en JavaScript, et le budget saisi ne quitte jamais
l'appareil du visiteur.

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

**Comment les clés sont calculées :**

| Choix | Pourquoi |
| --- | --- |
| Compter 8 % de frais de notaire | C'est l'ordre de grandeur dans l'ancien, et on l'oublie souvent |
| Comparer des surfaces proches (25 % d'écart au plus) | Un studio coûte plus cher au m² qu'un grand logement |
| Ramener chaque prix à la surface voulue | Un 55 m² et un 65 m² deviennent comparables à un 60 m² |
| Se taire sous 10 ventes comparables | « 7 sur 10 » n'aurait pas de sens avec 3 ventes |
| Réserver 0 clé à « aucune vente » et 10 à « toutes » | L'arrondi ne doit pas cacher une vente possible |
| Conseiller le plus petit effort : 5, 10 puis 15 m², ou 5, 10 puis 20 % de budget | Un conseil doit rester réaliste |

**Peut-on faire confiance à l'estimation ?** Oui, comme repère. Le programme cache une vente sur cinq,
l'estime avec les autres, puis compare au vrai prix :

```bash
python main.py --evaluer
```

Sur 2 997 ventes jamais vues, l'erreur médiane est de **14,7 %**, et le vrai prix est dans la
fourchette **3 fois sur 4**.

| Méthode essayée (3 000 ventes cachées, autre tirage) | Erreur médiane |
| --- | --- |
| Prix médian de la commune | 15,5 % |
| **Ventes comparables, puis communes voisines (retenue)** | **14,1 %** |
| Machine learning (gradient boosting) | 13,9 % |

Le machine learning gagne trop peu pour perdre la simplicité : ici, chaque estimation s'explique en une
phrase. Cet essai a été fait à part, il n'est pas dans le dépôt.

**2023 contre 2024 :** l'évolution d'une commune s'affiche à partir de 50 ventes par an. Même ainsi,
elle garde une incertitude d'environ 4 points : « -6 % » veut dire « une baisse », pas « 6 % pile ».

**Sécurité :** avec `python main.py`, le site n'est visible que depuis votre ordinateur. Chaque demande
est vérifiée, et le navigateur refuse la carte (Leaflet) ou le lanceur de Python (Pyodide) si leur
fichier a été modifié. Le site en ligne ne contient aucune adresse de logement.

**Ce que le programme ne sait pas :**

- l'état du logement, son étage ou sa vue ;
- le prix des logements neufs vendus sur plan, qui sont écartés ;
- les prix d'aujourd'hui : les ventes datent de 2024. L'État complète parfois ces fichiers : les chiffres
  peuvent donc bouger un peu avec le temps ;
- les communes rurales, souvent en blanc sur la carte : il y a trop peu de ventes ;
- votre capacité d'emprunt : « 15 000 € de plus » est un calcul, pas un conseil financier ;
- le temps de trajet : les distances sont à vol d'oiseau.

**Sources :** ventes DVF géolocalisées de
[2024](https://files.data.gouv.fr/geo-dvf/latest/csv/2024/departements/) et
[2023](https://files.data.gouv.fr/geo-dvf/latest/csv/2023/departements/), et [contours des communes](https://geo.api.gouv.fr/decoupage-administratif/communes).

## Utilisation de l'IA

- **Modèle :** Claude Opus 5.6, dans Claude Code.
- **Ce qui a marché :** explorer les données avant d'écrire le programme. C'est ce qui a révélé le
  problème des ventes sur plusieurs lignes.
- **Ce qu'il a fallu corriger :** supprimer simplement les lignes en double ne suffisait pas. Deux
  appartements jumeaux auraient été comptés comme un seul, au prix des deux. Un test vérifie ce cas.
  La page annonçait aussi « au moins un logement sur deux » pour 5 clés, alors que 46 % s'arrondit
  à 5 : la phrase a été changée. Enfin, le site en ligne arrondissait les prix au m², ce qui changeait
  les clés d'une commune. Comparer ses réponses à celles de l'ordinateur a révélé l'erreur.
- **La relecture finale :** elle a trouvé deux bugs invisibles avec une bonne connexion. Pendant le
  chargement de la carte, la page ignorait les saisies, et une carte en panne bloquait tout le site.

## Captures d'écran

**Sur téléphone**

<img src="docs/telephone.jpg" alt="Les conseils et la carte sur un téléphone" width="300" />
<img src="docs/estimation.jpg" alt="L'estimation d'une annonce sur un téléphone" width="300" />

**Dans le terminal**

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
