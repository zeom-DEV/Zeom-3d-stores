# Saql + vidéo produit — fork IA Box

> **Fork de [Saql](https://github.com/Pythonation/saql-3d-stores)**,
> créé par **Pythonation (Python Arabic Community)** — licence MIT,
> voir `LICENSE` et `ATTRIBUTION.md`.
> Vidéo d'origine : https://youtu.be/JKZITJka0wk

Saql construit une boutique 3D interactive **par le code** : aucune image
générée ni importée, le produit est une géométrie C++ paramétrique rendue
en WebGL 2 dans le navigateur et en image par le moteur natif.

**Notre ajout dans ce fork** : générer gratuitement une **vidéo
produit** prête pour les réseaux, de deux façons :

1. **Dans le navigateur** (`docs/`, GitHub Pages) : l'utilisateur choisit
   un modèle 3D, écrit sa marque, son prix et ses textes, clique
   « Générer ma vidéo » et télécharge le fichier. Tout est calculé sur
   son appareil : aucun compte, aucun serveur, aucune donnée envoyée.
2. **En local avec le script Python** : rendu image par image par le
   moteur Saql, assemblé en MP4 1080×1920, plus lent mais plus grand.

Aucun générateur vidéo IA, aucun crédit consommé. Un produit exact qui
n'existe pas encore en 3D doit d'abord être modélisé : c'est le service
sur mesure proposé sur le site.

## Ce qui est d'origine / ce qu'on ajoute

| Origine Python Arabic (Saql) | Ajout de ce fork (IA Box / zeom-DEV) |
|---|---|
| Moteur `engine/` (C++ + WebGL 2) | `video/make_product_video.py` |
| `build.py`, `native.py`, audit, verify | `video/config.example.json` |
| Règle « zéro image générée » | Site `docs/` + guide pas à pas |
| Exemple abat-jour du dépôt d'origine | Exemple FENOUSS + vidéo démo |

## Installation

Prérequis : Python 3.10+, ffmpeg, un compilateur C++17
(g++, clang++, MSVC ou zig).

```bash
git clone https://github.com/zeom-DEV/saql-3d-stores.git
cd saql-3d-stores
pip install -r video/requirements.txt
python build.py            # génère generated/scene.js depuis product.cpp
```

## Générer la vidéo produit

```bash
# Exemple FENOUSS fourni, format vertical réseaux (1080x1920)
python video/make_product_video.py --repo exemple-fenouss \
    --config video/config.example.json --output fenouss.mp4

# Horizontal 1920x1080, 6 secondes
python video/make_product_video.py --repo exemple-fenouss \
    --format horizontal --duration 6 --output fenouss-horizontal.mp4

# Votre propre produit : après python build.py à la racine
python video/make_product_video.py --config video/config.example.json
```

Réglages dans le fichier JSON : marque, titre, sous-titres temporels,
pied de page, pièce animée (`animated_part`), pièce qui change de
couleur (`color_part`, `color_from`, `color_to`), fond et accent.
Options : `--format vertical|horizontal|carre`, `--duration`, `--fps`,
`--width`, `--height`, `--jobs`, `--output`. Voir `--help`.

## Limites honnêtes

- Le rendu est **lent** : chaque image est calculée par le moteur
  logiciel. L'exemple 8 s en 1080×1920 à 24 i/s (192 images) a pris
  environ 4 minutes sur notre machine. Commencez court et petit.
- Pas de voix ni de musique : ajoutez-les dans votre éditeur vidéo.
- Fond studio uni, pas de décor photo — c'est la règle Saql.
- Écrire la géométrie d'un nouveau produit en C++ demande du travail
  (ou beaucoup de tokens si un agent IA l'écrit, comme le signale
  l'auteur d'origine).
- La boutique de démonstration n'a **aucun paiement réel**.

## Licence et attribution

MIT, Copyright (c) 2026 Pythonation (Python Arabic Community) —
`LICENSE` conservé tel quel. Détail de l'attribution : `ATTRIBUTION.md`.

## Sécurité et performance du site

Le site est **statique** : aucun backend, aucune clé, aucun secret,
aucune collecte. La génération se fait sur l'appareil du visiteur, donc
il n'y a pas de serveur de rendu à saturer. Protections en place :
politique de sécurité du contenu stricte (`connect-src 'none'` : la page
ne peut envoyer aucune donnée), textes bornés et dessinés au canvas
(jamais insérés en HTML), durée/résolution limitées (8 s, 720p), une
seule génération à la fois, pause et plafond horaire par onglet,
chargement paresseux du modèle 3D et de la vidéo d'exemple (page
initiale d'environ 30 Ko).

Limite honnête : un site statique ne peut pas empêcher un robot de
charger la page. La protection réelle vient de l'absence de serveur à
faire tomber et du rendu chez le visiteur. Avec un domaine personnalisé,
Cloudflare pourrait ajouter plus tard WAF, limitation de débit et cache.
