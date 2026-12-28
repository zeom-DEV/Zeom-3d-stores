# Attribution — fork de Saql

Ce dépôt est un **fork** de **Saql**, créé par **Pythonation
(Python Arabic Community)** :

- Dépôt d'origine : https://github.com/Pythonation/saql-3d-stores
- Vidéo d'origine : https://youtu.be/JKZITJka0wk
- Licence : MIT — voir le fichier `LICENSE`, conservé tel quel,
  Copyright (c) 2026 Pythonation (Python Arabic Community).

## Ce qui vient de l'origine

Le moteur 3D par le code (`engine/saql.hpp`, `engine/render.cpp`,
`engine/viewer.js`), le système de build (`build.py`, `native.py`),
l'audit et la vérification, et la règle fondatrice : aucune image
générée ni importée, tout le visuel sort du code C++ paramétrique.

## Ce que notre fork ajoute (IA Box / zeom-DEV)

- `video/make_product_video.py` : génération d'une vidéo produit
  (rotation, pièce animée, changement de couleur, textes incrustés)
  rendue image par image par le moteur Saql et assemblée en MP4
  par ffmpeg, sans générateur vidéo IA et sans crédit consommé.
- `video/config.example.json` : réglages des textes et couleurs.
- `docs/` : site GitHub Pages de démonstration et guide d'utilisation.
- L'exemple FENOUSS (lampe) et sa vidéo de démonstration.

Le produit d'exemple et les textes de démonstration sont fictifs ;
aucun paiement réel n'est intégré.
