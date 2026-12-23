# Runa : les consignes qui ont marché

Runa est une mage aux runes, en pixel art. Son sprite et ses gestes ont été générés avec PixelLab (22 et 23 décembre 2026), puis montés par le script de ce dépôt. Ce fichier garde les consignes envoyées, le mode utilisé, le nombre d'essais et ce qui a raté, pour refaire ou pour créer un autre personnage.

Aucun identifiant PixelLab n'est écrit ici : un identifiant ouvre les téléchargements du compte sans autre clé.

## Le sprite

- Outil : création de personnage, 64 × 64 pixels, huit directions, vue « low top-down ». Seule la vue de face sert.
- Description envoyée : « cute chibi rune mage, big head and small body, navy blue hood with two small pointed horns and orange inner lining, big round eyes, short navy cape, orange tunic with a glowing rune on the chest, holding a small staff topped with an orange star »
- Huit candidats ont été générés, avec des descriptions voisines et des tailles de 48, 64 et 80 pixels. Le huitième a été retenu sur planche.
- Raté : une consigne d'aplats (« flat shading ») est ignorée par ce mode. Une variante à plat a été générée à part (dix générations) puis écartée sur planche.

## Les gestes

Chaque geste est une animation de 8 images, vue de face, plus l'image de départ : 9 images de 88 × 88 pixels, rangées dans `sources/animations/<geste>/00.png` à `08.png`. La consigne ne décrit que le mouvement : l'outil ne dessine ni objet ni décor, et les accessoires sont ajoutés au montage.

Pour le mode « pixminimax », une description du sujet accompagne la consigne : « chibi mage with a horned navy hood, orange tunic and a star-topped staff ».

### reflechit

- Mode : v3. Un essai.
- Consigne : « thinking: raises one hand to the chin, tilts the head slightly, small slow idle sway, feet stay in place »
- Défauts : le geste ne revient pas à sa pose de départ, il est joué en aller-retour ; la bouche change un peu d'une image à l'autre.
- À noter : les yeux sont fermés sur les images 3 à 8 ; cela a été accepté sur planche pour ce geste.

### construit

- Mode : pixminimax. Un essai.
- Consigne : « casting a spell: raises the staff, the star on the staff glows, then lowers it, feet stay in place »
- À noter : l'éclat sur l'étoile vient de l'animation (images 3 et 4), pas d'un accessoire. Le montage ne le joue qu'une fois par boucle.

### pilote

- Mode : pixminimax, retenu au deuxième essai.
- Consigne : « commanding like a conductor: holds the staff raised high, the other arm stretched out forward pointing, small confident sway, starts and ends in the same pose, feet stay in place »
- Premier essai, mode v3, même consigne : les yeux se ferment en riant. Écarté sur planche.
- Défauts : le bâton reste bas malgré « raised high » ; le geste ne revient pas à sa pose. Le montage tient le bras tendu : aller-retour sur les images 2 à 6, chacune tenue deux images de sortie.

### attend

- Mode : pixminimax, retenu au troisième essai.
- Consigne : « waiting patiently: stands looking straight ahead, shifts weight gently from side to side, slow small sway, blinks once, starts and ends in the same pose, feet stay in place »
- Premier essai, le modèle d'animation « respiration » (4 images, 3 générations) : le visage saute sur l'avant-dernière image. Écarté sur planche.
- Deuxième essai, mode v3, même consigne : les yeux restent fermés presque tout du long, le geste se confond avec `dort`. Écarté sur planche.

### dort

- Mode : pixminimax. Un essai.
- Consigne : « falling asleep standing: eyes closed, head nodding slowly down and up, body swaying gently, feet stay in place »
- À noter : l'image 0 est l'image de départ, les yeux ouverts. Le montage ne joue que les images 1 à 8, en aller-retour.

## Les accessoires

Dessinés au pixel, en cartes (`accessoires/<nom>.txt`), avec quatre couleurs prises au sprite. `python3 outils/dessiner.py runa/accessoires/*.txt` en tire les PNG.

- `rune-0` à `rune-2` : une rune en losange vue de face, de trois quarts, de profil. Jouées dans l'ordre 0, 1, 2, 1, elles donnent une rotation.
- `etincelle-0` à `etincelle-2` : une étincelle petite, moyenne, grande.
- `familier-0`, `familier-1` : un feu follet, la flamme penchée à gauche puis à droite.
- `question` : un « ? ».
- `zzz-1` à `zzz-3` : un, deux, puis trois « Z ».
- `vide` : une image transparente, pour qu'un accessoire disparaisse pendant une partie de la boucle.

## Ce que cela a coûté

36 générations en tout : 16 pour les huit candidats, 10 pour la variante à plat écartée, 10 pour les animations (dont 3 pour le modèle « respiration » écarté).

## Constats utiles pour un autre personnage

- Depuis un texte, l'outil ne dessine que des humanoïdes, ou un quadrupède d'après un modèle.
- À 64 pixels, l'animation garde le personnage : capuche, cornes, bâton et tunique tiennent sur les huit animations générées, celle du modèle « respiration » comprise.
- Les images générées n'ont pas de pixel à moitié transparent : l'alpha vaut 0 ou 255.
- Sur les cinq gestes gardés, le personnage occupe, dans le canevas de 88 × 88, les colonnes 14 à 78 et les lignes 12 à 74 : il tient dans un cadre de 80 comme de 96.
- Runa est en cadre 96 (GIF de 768 × 768), choisi le 2026-12-23 après une sonde sur Discord dans les deux cadres : le 96 montre plus de décor autour du personnage. Ses GIF font de 377 à 469 Ko. En cadre 80 (640 × 640), les mêmes scènes faisaient de 271 à 401 Ko.
- La grille qui défile change chaque image en entier, et pèse l'essentiel du fichier. En cadre 96, `pilote` dépassait 500 000 octets (509 596) quand son balancement changeait à chaque image de sortie. Tenir chaque image du geste deux images de sortie l'a ramené à 424 Ko ; retirer un familier n'aurait pas suffi (501 303).
