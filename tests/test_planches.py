import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pixgif.images import ecrire_png, unie
from pixgif.planches import Vignette, page
from tests.aides import fabriquer

RACINE = Path(__file__).resolve().parent.parent
COMMANDE = RACINE / "outils" / "planche.py"


def lancer(dossier: Path, *arguments) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(COMMANDE), *map(str, arguments)],
        cwd=dossier, capture_output=True, text=True,
    )


def deux_vignettes() -> list[Vignette]:
    return [Vignette("un", "64 × 64", "sprites/un.png"), Vignette("deux", "9 images", "sprites/deux.gif")]


class Page(unittest.TestCase):
    def test_page_cite_chaque_image_a_chaque_taille(self):
        html = page("Titre", "Note", deux_vignettes(), (120, 60))
        for vignette in deux_vignettes():
            images = [l for l in html.splitlines() if f'src="{vignette.source}"' in l]
            self.assertTrue(any('width="120" height="120"' in l for l in images))
            self.assertTrue(any('width="60" height="60"' in l for l in images))

    def test_page_sans_ressource_distante(self):
        html = page("Titre", "Note", deux_vignettes(), (120, 60))
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("<script", html)

    def test_legende_echappee(self):
        html = page("Titre", "Note", [Vignette('a"b', "<b>", "x.png")], (120,))
        self.assertIn("&lt;b&gt;", html)
        self.assertNotIn("<b>", html)
        self.assertIn("a&quot;b", html)


class Commande(unittest.TestCase):
    def setUp(self):
        tampon = tempfile.TemporaryDirectory()
        self.addCleanup(tampon.cleanup)
        # Résolu : sous macOS, /var est un lien vers /private/var.
        self.dossier = Path(tampon.name).resolve()

    def page_ecrite(self, resultat: subprocess.CompletedProcess, nom: str) -> str:
        self.assertEqual((resultat.returncode, resultat.stderr), (0, ""))
        chemin = self.dossier / "planches" / f"{nom}.html"
        self.assertEqual(resultat.stdout, f"{chemin}\n")
        return chemin.read_text(encoding="utf-8")

    def test_finale_ecrit_sous_planches(self):
        personnage = fabriquer(self.dossier)
        # La planche ne fait que copier les GIF : leur contenu importe peu.
        for humeur in ("dort", "reflechit"):
            (personnage / f"{humeur}.gif").write_bytes(b"x" * 2400)
        html = self.page_ecrite(lancer(self.dossier, "finale", personnage), "finale-essai")
        for humeur in ("reflechit", "dort"):
            self.assertIn(f'src="finale-essai/{humeur}.gif"', html)
            self.assertTrue((self.dossier / "planches" / "finale-essai" / f"{humeur}.gif").is_file())
        self.assertLess(html.index("reflechit.gif"), html.index("dort.gif"))
        self.assertIn("2 Ko", html)

    def test_animations_ecrit_un_apercu_par_dossier(self):
        personnage = fabriquer(self.dossier)
        autre = personnage / "sources" / "animations" / "autre"
        autre.mkdir()
        ecrire_png(unie(8, 8, (10, 20, 30, 255)), autre / "00.png")
        perime = self.dossier / "planches" / "animations-essai" / "perime.gif"
        perime.parent.mkdir(parents=True)
        perime.write_bytes(b"x")

        resultat = lancer(self.dossier, "animations", personnage)
        html = self.page_ecrite(resultat, "animations-essai")
        for nom in ("autre", "essai"):
            self.assertIn(f'src="animations-essai/{nom}.gif"', html)
            apercu = self.dossier / "planches" / "animations-essai" / f"{nom}.gif"
            self.assertTrue(apercu.read_bytes().startswith(b"GIF89a"))
        self.assertLess(html.index("autre.gif"), html.index("essai.gif"))
        self.assertIn("4 images", html)
        self.assertFalse(perime.exists())

    def test_sprites_copie_les_images(self):
        for nom in ("b", "a"):
            ecrire_png(unie(3, 2, (10, 20, 30, 255)), self.dossier / f"{nom}.png")
        html = self.page_ecrite(lancer(self.dossier, "sprites", "b.png", "a.png"), "sprites")
        self.assertLess(html.index('src="sprites/b.png"'), html.index('src="sprites/a.png"'))
        self.assertIn("3 × 2", html)
        self.assertEqual(
            (self.dossier / "planches" / "sprites" / "a.png").read_bytes(),
            (self.dossier / "a.png").read_bytes(),
        )

    def test_sprites_refuse_deux_images_de_meme_nom(self):
        for sous in ("x", "y"):
            (self.dossier / sous).mkdir()
            ecrire_png(unie(2, 2, (10, 20, 30, 255)), self.dossier / sous / "a.png")
        resultat = lancer(self.dossier, "sprites", "x/a.png", "y/a.png")
        self.assertEqual((resultat.returncode, resultat.stderr), (1, "deux images portent le même nom : a\n"))
        self.assertFalse((self.dossier / "planches").exists())

    def test_rien_a_montrer_n_ecrit_aucune_page(self):
        (self.dossier / "vide").mkdir()
        cas = (
            ("sprites",),
            ("sprites", "absent.png"),
            ("animations", "absent"),
            ("animations", "vide"),
            ("finale", "absent"),
            ("finale", "vide"),
        )
        for arguments in cas:
            with self.subTest(arguments):
                resultat = lancer(self.dossier, *arguments)
                self.assertEqual(resultat.returncode, 1)
                self.assertTrue(resultat.stderr.strip())
                self.assertNotIn("Traceback", resultat.stderr)
                self.assertEqual(resultat.stdout, "")
                self.assertFalse((self.dossier / "planches").exists())

    def test_tailles_refusees(self):
        for tailles in ("0", "-5", "120,", "a", ""):
            with self.subTest(tailles):
                resultat = lancer(self.dossier, "sprites", "--tailles", tailles, "a.png")
                self.assertEqual(resultat.returncode, 2)
                self.assertIn("--tailles", resultat.stderr)


class Depot(unittest.TestCase):
    def test_planches_ignorees_par_git(self):
        self.assertIn("planches/", (RACINE / ".gitignore").read_text().splitlines())


if __name__ == "__main__":
    unittest.main()
