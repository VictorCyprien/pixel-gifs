"""Planches de choix : la page HTML et la préparation de ses vignettes.

Chaque préparation écrit ses images dans `images` et rend les vignettes, qui les citent
relativement à la page, posée à côté de ce dossier.
"""

import shutil
from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import quote

from pixgif.format import HUMEURS
from pixgif.images import lire_png, poser, unie
from pixgif.montage import ecrire_gif

FOND_APERCU = (0x31, 0x33, 0x38, 255)


class ErreurPlanche(ValueError):
    pass


@dataclass(frozen=True)
class Vignette:
    nom: str
    legende: str
    source: str  # adresse de l'image, relative à la page


def _vignette(images: Path, nom: str, legende: str, fichier: str) -> Vignette:
    return Vignette(nom, legende, quote(f"{images.name}/{fichier}"))


def preparer_sprites(pngs: list[Path], images: Path) -> list[Vignette]:
    if not pngs:
        raise ErreurPlanche("aucun PNG à montrer")
    vignettes, noms = [], set()
    for png in pngs:
        if png.stem in noms:
            raise ErreurPlanche(f"deux images portent le même nom : {png.stem}")
        noms.add(png.stem)
        image = lire_png(png)
        shutil.copyfile(png, images / f"{png.stem}.png")
        legende = f"{image.largeur} × {image.hauteur}"
        vignettes.append(_vignette(images, png.stem, legende, f"{png.stem}.png"))
    return vignettes


def preparer_animations(personnage: Path, images: Path) -> list[Vignette]:
    """Un GIF d'aperçu par animation, sur fond uni : les sources ont de la transparence."""
    animations = sorted(d for d in (personnage / "sources" / "animations").glob("*") if d.is_dir())
    if not animations:
        raise ErreurPlanche(f"aucune animation : {personnage}")
    vignettes = []
    for animation in animations:
        sources = [lire_png(c) for c in sorted(animation.glob("[0-9][0-9].png"))]
        if not sources:
            raise ErreurPlanche(f"animation sans image : {animation.name}")
        tailles = {(s.largeur, s.hauteur) for s in sources}
        if len(tailles) > 1:
            raise ErreurPlanche(f"animation aux images de tailles différentes : {animation.name}")
        fond = unie(*tailles.pop(), FOND_APERCU)
        fichier = f"{animation.name}.gif"
        ecrire_gif([poser(fond, s, 0, 0) for s in sources], images / fichier)
        vignettes.append(_vignette(images, animation.name, f"{len(sources)} images", fichier))
    return vignettes


def preparer_finale(personnage: Path, images: Path) -> list[Vignette]:
    vignettes = []
    for humeur in HUMEURS:
        gif = personnage / f"{humeur}.gif"
        if not gif.is_file():
            continue
        shutil.copyfile(gif, images / gif.name)
        ko = (gif.stat().st_size + 500) // 1000
        vignettes.append(_vignette(images, humeur, f"{ko} Ko", gif.name))
    if not vignettes:
        raise ErreurPlanche(f"aucun GIF : {personnage}")
    return vignettes


STYLE = """
body { margin: 0; padding: 24px; background: #1e1f22; color: #dbdee1;
  font-family: system-ui, sans-serif; }
main { display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start; }
section { padding: 16px; border-radius: 12px; background: #2b2d31; }
h2 { margin: 0; font-size: 18px; }
h3 { margin: 16px 0 6px; font-size: 13px; font-weight: normal; color: #949ba4; }
p { margin: 4px 0 12px; color: #949ba4; }
img { display: block; object-fit: contain; }
.grand { image-rendering: pixelated; }
.carte { display: flex; gap: 12px; align-items: center; padding: 12px;
  border-radius: 8px; background: #232428; }
.carte img { border-radius: 8px; }
.carte div { font-size: 13px; line-height: 1.4; }
.rangee { display: flex; gap: 16px; align-items: flex-end; padding: 12px; border-radius: 8px; }
.sombre { background: #313338; color: #dbdee1; }
.clair { background: #ffffff; color: #313338; }
figure { margin: 0; font-size: 12px; text-align: center; }
figcaption { margin-top: 4px; }
"""


def _img(vignette: Vignette, cote: int, classe: str = "") -> str:
    attribut = f' class="{classe}"' if classe else ""
    return (f'<img{attribut} src="{escape(vignette.source)}" alt="{escape(vignette.nom)}"'
            f' width="{cote}" height="{cote}">')


def _section(vignette: Vignette, tailles: tuple[int, ...]) -> str:
    rangees = "\n".join(
        "\n".join([
            f"<h3>Fond {fond}</h3>",
            f'<div class="rangee {fond}">',
            *(f"<figure>\n{_img(vignette, t)}\n<figcaption>{t} px</figcaption>\n</figure>"
              for t in tailles),
            "</div>",
        ])
        for fond in ("sombre", "clair")
    )
    return f"""<section>
<h2>{escape(vignette.nom)}</h2>
<p>{escape(vignette.legende)}</p>
{_img(vignette, 320, "grand")}
<h3>Carte</h3>
<div class="carte">
{_img(vignette, min(tailles))}
<div>
<strong>ClaudeCode</strong><br>
Écrit du code · MonProjet<br>
Opus 5 · 445 k tokens<br>
01:23:45 écoulé
</div>
</div>
{rangees}
</section>"""


def page(titre: str, note: str, vignettes: list[Vignette], tailles: tuple[int, ...]) -> str:
    """Page autonome : pour chaque vignette, l'image en grand, en carte, puis à chaque taille."""
    sections = "\n".join(_section(v, tailles) for v in vignettes)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titre)}</title>
<style>{STYLE}</style>
</head>
<body>
<h1>{escape(titre)}</h1>
<p>{escape(note)}</p>
<main>
{sections}
</main>
</body>
</html>
"""
