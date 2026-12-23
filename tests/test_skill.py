import re
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SKILL = RACINE / ".claude" / "skills" / "creer-personnage" / "SKILL.md"
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


def lire() -> str:
    return SKILL.read_text(encoding="utf-8")


class TestSkill(unittest.TestCase):
    def test_skill_a_un_nom_et_une_description(self):
        entete = re.match(r"---\n(.*?)\n---\n", lire(), re.DOTALL)
        self.assertIsNotNone(entete, "en-tête YAML absent")
        champs = dict(re.findall(r"^(\w+):[ \t]*(.*)$", entete[1], re.MULTILINE))
        self.assertEqual(champs.get("name"), "creer-personnage")
        self.assertTrue(champs.get("description", "").strip())

    def test_skill_sans_identifiant_pixellab(self):
        self.assertNotRegex(lire(), UUID)

    def test_les_commandes_du_skill_existent(self):
        citees = set(re.findall(r"outils/[\w/-]+\.py", lire()))
        for chemin in sorted(citees):
            with self.subTest(chemin):
                self.assertTrue((RACINE / chemin).is_file())
        self.assertLessEqual(
            {"outils/monter.py", "outils/dessiner.py", "outils/planche.py"}, citees
        )

    def test_skill_renvoie_au_readme_pour_le_format_et_les_humeurs(self):
        sections = re.split(r"^##+ ", lire(), flags=re.MULTILINE)
        for repere in ("Humeurs :", "`conformes` ne juge"):
            with self.subTest(repere):
                [section] = [s for s in sections if repere in s]
                self.assertIn("README.md", section)
