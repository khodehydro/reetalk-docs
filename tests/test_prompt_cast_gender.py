import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from validate_image_prompts import read_workbook  # noqa: E402


class PromptCastGenderTests(unittest.TestCase):
    """Image-prompt cast must show each speaker with the gender of the lesson JSON."""

    @classmethod
    def setUpClass(cls):
        cls.prompts = read_workbook(ROOT / "scenarios.xlsx")["پرامپت سناریوها"]
        cls.rows = {cls.prompts[f"A{r}"]: r for r in range(2, 362)}

    def test_every_authored_lesson_prompt_matches_json_speaker_genders(self):
        checked = 0
        for path in sorted((ROOT / "سناریو" / "انگلیسی").glob("[0-9][0-9] - */*.json")):
            code = f"T{path.parent.name[:2]}-S{path.name[:2]}"
            prompt = self.prompts[f"C{self.rows[code]}"]
            cast = prompt.split(" Cast continuity: ", 1)[1]
            for speaker in json.loads(path.read_text(encoding="utf-8"))["speakers"]:
                name = speaker["name"].replace(", ", " ")
                with self.subTest(code=code, speaker=name):
                    self.assertIn(f"{name} (adult {speaker['gender']})", cast)
            checked += 1
        self.assertGreaterEqual(checked, 120)

    def test_examples_from_two_men_and_mixed_dialogues(self):
        self.assertIn("Reza (adult man); Arman (adult man)", self.prompts[f"C{self.rows['T12-S10']}"])
        self.assertIn("Officer (adult woman); Traveler (adult man)", self.prompts[f"C{self.rows['T10-S08']}"])
        self.assertIn("Waiter (adult man)", self.prompts[f"C{self.rows['T05-S01']}"])


if __name__ == "__main__":
    unittest.main()
