# pixel-gifs

Des GIF en pixel art, un dossier par personnage, avec le script qui les fabrique. Le dépôt ne contient que des images originales : aucun personnage, emblème ou sprite repris d'un jeu.

## Runa

Runa est une mage aux runes. Ses cinq GIF, un par humeur, servent d'images à Clauderune, une application macOS qui affiche une Discord Rich Presence pour Claude Code.

| GIF | Humeur | Adresse |
|---|---|---|
| <img src="runa/reflechit.gif" alt="Runa porte la main au menton, une rune tourne au-dessus de sa tête" width="160"> | `reflechit` : Claude réfléchit, lit le code ou cherche sur le web | <https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/reflechit.gif> |
| <img src="runa/construit.gif" alt="Runa lève son bâton, des étincelles jaillissent" width="160"> | `construit` : il écrit du code, lance une commande ou se sert d'un autre outil | <https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/construit.gif> |
| <img src="runa/pilote.gif" alt="Runa tend le bras, trois feux follets tournent autour d'elle" width="160"> | `pilote` : il dirige des sous-agents | <https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/pilote.gif> |
| <img src="runa/attend.gif" alt="Runa patiente en se balançant sous un point d'interrogation" width="160"> | `attend` : il attend ta validation ou ta réponse | <https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/attend.gif> |
| <img src="runa/dort.gif" alt="Runa dort debout, les yeux fermés, des « Z » montent à côté de sa tête" width="160"> | `dort` : session inactive | <https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/dort.gif> |

Les adresses citent le tag `runa-v1` : elles ne répondent qu'une fois ce tag poussé sur GitHub.

## Utiliser Runa dans Clauderune

À coller dans `~/.config/discord-rich-claude/config.toml` :

```toml
personnage = "Runa"

[personnages.Runa]
reflechit = "https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/reflechit.gif"
construit = "https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/construit.gif"
pilote = "https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/pilote.gif"
attend = "https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/attend.gif"
dort = "https://raw.githubusercontent.com/VictorCyprien/pixel-gifs/runa-v1/runa/dort.gif"
```

La ligne `personnage` se place avant la première section `[...]` du fichier ; s'il en contient déjà une, remplacez-la. Le bloc `[personnages.Runa]` peut aller à la fin.

## Refaire les GIF

Depuis la racine du dépôt :

```sh
python3 outils/monter.py runa
python3 -m unittest discover -s tests -t . -v
```

La première commande refait les cinq GIF dans `runa/`, la seconde lance les tests.

Format d'un GIF : cadre de 80 pixels (GIF de 640 × 640) ou de 96 (768 × 768) ; Runa est en 80 ; 16 images, 8 images par seconde, boucle infinie de 2 s, fond opaque, 64 couleurs au plus, 500 000 octets au plus. À chaque montage, le script vérifie la taille, le nombre d'images, la durée (à 2 centièmes près), la boucle, le nombre de couleurs, le poids et la forme de l'adresse publique, et échoue au moindre écart. Le montage est rejouable : mêmes sources et mêmes réglages, mêmes images.

Les trois outils :

- `python3 outils/monter.py runa` monte et contrôle les GIF d'après `runa/reglages.toml`.
- `python3 outils/dessiner.py runa/accessoires/*.txt` tire les PNG des accessoires de leurs cartes de pixels.
- `python3 outils/planche.py finale runa` écrit sous `planches/` une page qui montre les GIF en plusieurs tailles (`python3 outils/planche.py animations runa` pour les animations brutes, `python3 outils/planche.py sprites runa/sources/sprite.png` pour des sprites candidats, un ou plusieurs PNG).

Pour refaire Runa ou créer un autre personnage, [`runa/consignes.md`](runa/consignes.md) garde les consignes qui ont marché et les essais ratés.

## Outils requis

Python 3.11 ou plus et `ffmpeg` dans le PATH. Aucun paquet à installer.

Pourquoi Python en plus de `ffmpeg` : pour la composition des images, les tests, la lecture du fichier de réglages en TOML et celle des octets du GIF pour le contrôle, le tout avec la seule bibliothèque standard.

## Licences

- Images (PNG, GIF) et cartes de pixels des accessoires (`accessoires/*.txt`) : [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr), voir [`LICENSE-IMAGES.md`](LICENSE-IMAGES.md).
- Tout le reste (scripts, tests, skill, réglages, consignes, README) : MIT, voir [`LICENSE`](LICENSE).

## Origine des images

Le sprite et les gestes ont été générés avec [PixelLab](https://pixellab.ai) ; les accessoires ont été dessinés au pixel, en cartes ; le tout est monté par le script de ce dépôt. Les conditions de PixelLab (lues le 2026-12-22) interdisent à ses utilisateurs d'entraîner un autre modèle avec ces images sans son accord écrit. Ce rappel ne modifie pas la licence CC BY 4.0 : elle ne contient pas cette limite, et ces conditions ne disent pas comment les deux s'accordent. Rien n'est repris d'un jeu.

## Tags

Un tag par personnage et par version : `<personnage>-v<n>`. Sous un tag, une adresse ne change plus de contenu. Une image corrigée sort sous un nouveau tag (`runa-v2`), et les packs qui la citent doivent changer d'adresse.
