"""Turkish chapter one: source fidelity, bilingual teaching, and locale regressions."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from tools.validate_image_prompts import read_workbook
from tools.validate_reetalk import (
    ROOT, TURKISH, ENGLISH, InvalidDraft, lesson_paths, load, main, validate, word_key,
)

CHAPTER = TURKISH / "01 - معرفی و آشنایی"
# Immutable source-byte fingerprints from the base checkout, not from generated JSON.
SOURCE_HASHES = {
    "01": "ac80d589f92918db7357df84f57a234246b03d58eab71c1fcfcb7ae7c040f7c1",
    "02": "34a0cdc2327b98ae562bd55afa092ff1f9e037445f6e51f9d43b8763f8b89e6e",
    "03": "4d26ed1719266825c1877f493f09d5593745d0eecc211d8b7d4baa3b2535e69c",
    "04": "b5e9e379191412780c13e64f14c4d85b5e66dda5afce36900eb8397faf74c03c",
    "05": "b56cc66b1369fa92a431ff92d54b42b2a7eb7645b546fee52effbba46a87b401",
    "06": "32f596de9a368e4674208c4e34fc9f5d364c4ded34374d2851d8c1583ef8beb4",
    "07": "cfbbec8e777500dc58eaa741b5d4296c6f851afc2dabf591371b2e2d93141288",
    "08": "ded727392afcc65b068cd3c4c8ad5ff5ae23cd0fd353fdc7f79e9c825d83c477",
    "09": "2fb8fa157e1780ba40b71ce1d9a6414c775d2314e0ba2aa13bc0214182b605eb",
    "10": "38b186ede430cf8d41f6a483352eda0618d410ac27ca1aab2ba762feafa93e4c",
    "11": "46c58e7a493bca2a59d3dd8d34e9babc178bbaf6b763e9e5b04063fd753a11e7",
    "12": "9024f40b9f784a8a342cac362daf1a3c3b69bbbeecc9eb0323d2b6fde8e564dc",
}


class TurkishIntroductionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = sorted(CHAPTER.glob("*.json"))
        cls.drafts = [load(p) for p in cls.paths]

    def draft(self, n=1):
        return deepcopy(self.drafts[n - 1])

    def grammar_text(self, n):
        import json
        return json.dumps(self.draft(n)["learning"]["grammar"], ensure_ascii=False)

    def answer(self, n, q):
        question = self.draft(n)["learning"]["questions"][q - 1]
        return next(o["text"] for o in question["options"] if o["id"] == question["correctOptionId"])

    def test_exactly_twelve_json_txt_pairs(self):
        self.assertEqual(len(self.paths), 12)
        self.assertEqual({p.stem for p in self.paths}, {p.stem for p in CHAPTER.glob("*.txt")})
        self.assertEqual(len(lesson_paths(TURKISH, "json")), 12)

    def test_source_bytes_unchanged(self):
        for p in sorted(CHAPTER.glob("*.txt")):
            with self.subTest(path=p.name):
                self.assertEqual(sha256(p.read_bytes()).hexdigest(), SOURCE_HASHES[p.name[:2]])

    def test_all_drafts_validate_and_match_their_sources(self):
        for p, d in zip(self.paths, self.drafts):
            with self.subTest(path=p.name):
                validate(d, p.with_suffix(".txt").read_text(encoding="utf-8"))

    def test_ids_locales_and_workbook_levels(self):
        sheet = read_workbook(ROOT / "scenarios.xlsx")["سناریوها"]
        for n, d in enumerate(self.drafts, 1):
            with self.subTest(n=n):
                self.assertEqual(d["dialogueId"], f"tr-t01-s{n:02}")
                self.assertEqual(d["targetLanguage"], "tr")
                self.assertEqual(d["locale"], "tr-TR")
                self.assertEqual(d["categoryId"], "introductions")
                self.assertEqual(d["level"], sheet[f"H{n+1}"])

    def test_common_character_genders_match_existing_english_profiles(self):
        english = {}
        for p in lesson_paths(ENGLISH / "01 - معرفی و آشنایی", "json"):
            for speaker in load(p)["speakers"]:
                english[speaker["name"]] = speaker["gender"]
        for d in self.drafts:
            for speaker in d["speakers"]:
                if speaker["name"] in english:
                    self.assertEqual(speaker["gender"], english[speaker["name"]])
        self.assertEqual([s["gender"] for s in self.draft(3)["speakers"]], ["woman", "woman"])

    def test_studio_rule_is_preserved_not_silently_relaxed(self):
        for n, d in enumerate(self.drafts, 1):
            with self.subTest(n=n):
                if n <= 4:
                    with self.assertRaises(InvalidDraft):
                        validate(d, studio=True)
                else:
                    validate(d, studio=True)

    def test_real_persian_and_english_translations(self):
        for d in self.drafts:
            for t in d["turns"]:
                with self.subTest(dialogue=d["dialogueId"], turn=t["id"]):
                    self.assertNotEqual(t["translation"]["en"], t["text"])
                    self.assertRegex(t["translation"]["fa"], r"[آ-ی]")
                    self.assertRegex(t["translation"]["en"], r"[A-Za-z]")

    def test_every_example_reuses_both_turn_translations(self):
        for d in self.drafts:
            for kind in ("words", "grammar", "phrases"):
                for item in d["learning"][kind]:
                    example = item["example"]
                    self.assertTrue(any(t["text"] == example["text"] and t["translation"] == example["translation"] for t in d["turns"]))

    def test_example_translation_drift_is_rejected(self):
        for kind in ("words", "grammar", "phrases"):
            d = self.draft()
            d["learning"][kind][0]["example"]["translation"]["en"] = "An incorrect translation."
            with self.subTest(kind=kind), self.assertRaisesRegex(InvalidDraft, "translation differs"):
                validate(d)

    def test_every_surface_word_including_names_has_a_card(self):
        for d in self.drafts:
            surfaces = {word_key(tk["surface"], "tr") for t in d["turns"] for tk in t["tokens"]}
            covered = {word_key(w["text"], "tr") for w in d["learning"]["words"]}
            self.assertEqual(surfaces, covered)

    def test_turkish_case_folding_and_internal_punctuation(self):
        self.assertEqual(word_key("İYİ!", "tr"), "iyi")
        self.assertEqual(word_key("IŞIK", "tr"), "ışık")
        self.assertEqual(word_key("İzmir'liyim,", "tr"), "izmir'liyim")
        self.assertEqual(word_key("nima.rezaei", "tr"), "nima.rezaei")
        for d in self.drafts:
            self.assertFalse(any("\u0307" in w["text"] for w in d["learning"]["words"]))

    def test_turkish_pronunciation_retains_vowel_distinctions(self):
        words = {w["text"]: w for d in self.drafts for w in d["learning"]["words"]}
        self.assertIn("ɯ", words["nasılsın"]["pronunciation"]["ipa"])
        self.assertIn("y", words["bugün"]["pronunciation"]["ipa"])
        self.assertIn("ø", words["öğrenciyim"]["pronunciation"]["ipa"])
        self.assertNotIn("ɡ", words["sağlık"]["pronunciation"]["ipa"])
        self.assertIn("ː", words["sağlık"]["pronunciation"]["ipa"])

    def test_each_lesson_has_substantial_learning_and_question_stages(self):
        for d in self.drafts:
            learn = d["learning"]
            self.assertGreaterEqual(len(learn["words"]), 20)
            self.assertGreaterEqual(len(learn["grammar"]), 5)
            self.assertEqual(len(learn["phrases"]), 6)
            self.assertGreaterEqual(len(learn["questions"]), 5)
            self.assertEqual({q["stage"] for q in learn["questions"]}, {"gist", "detail", "review"})
            self.assertEqual({q["correctOptionId"] for q in learn["questions"]}, {"o1", "o2", "o3"})

    def test_table_source_fragments_are_real(self):
        for d in self.drafts:
            turns = [t["text"] for t in d["turns"]]
            for g in d["learning"]["grammar"]:
                for table in g["tables"]:
                    for row in table["rows"]:
                        self.assertTrue(any(row[0]["text"] in t for t in turns), (d["dialogueId"], row[0]))

    def test_home_cities_follow_speakers_not_stale_filename(self):
        d = self.draft(2)
        self.assertEqual([s["name"] for s in d["speakers"]], ["Leila", "Omid"])
        self.assertEqual(d["title"]["fa"], "اهل کجایی؟")
        self.assertEqual(self.answer(2, 2)["en"], "Leila and Omid")
        self.assertIn("Şirazlıyım", self.grammar_text(2))
        self.assertIn("İzmirliyim", self.grammar_text(2))

    def test_classroom_case_error_is_explained(self):
        text = self.grammar_text(3)
        self.assertIn("hobilerinizde", text)
        self.assertIn("hobilerinizden", text)
        self.assertIn("Tanıştığıma memnun oldum", text)
        self.assertIn("Tebrizliyim", text)

    def test_contact_details_and_fixes_are_not_confused(self):
        d = self.draft(4)
        self.assertEqual(self.answer(4, 1)["en"], "Parisa’s number and Nima’s email")
        self.assertEqual(self.answer(4, 2)["en"], "5551234")
        self.assertEqual(self.answer(4, 3)["en"], "nima.rezaei")
        self.assertIn("var mı", self.grammar_text(4))
        self.assertIn("arar mısın", self.grammar_text(4))
        self.assertIn("while returning", self.grammar_text(4))
        self.assertTrue(any(tk["surface"] == "nima.rezaei" for t in d["turns"] for tk in t["tokens"]))

    def test_neighbor_is_farhad_and_no_floor_is_invented(self):
        d = self.draft(5)
        self.assertEqual(d["speakers"][1]["name"], "Farhad")
        self.assertEqual(self.answer(5, 4)["en"], "A glass of tea")
        self.assertNotIn("third floor", d["objective"]["en"])
        self.assertIn("komşumuzsunuz", self.grammar_text(5))
        self.assertIn("komşusunuz", self.grammar_text(5))

    def test_leila_has_no_invented_turn_or_third_speaker(self):
        d = self.draft(6)
        self.assertEqual([s["name"] for s in d["speakers"]], ["Reza", "Sam"])
        self.assertEqual([s["gender"] for s in d["speakers"]], ["man", "man"])
        self.assertIn("senin vasıtanla", self.grammar_text(6))
        self.assertIn("dost canlısıdır", self.grammar_text(6))

    def test_party_self_agreement_is_not_silently_repaired(self):
        self.assertIn("own opinion", self.draft(7)["turns"][6]["translation"]["en"])
        self.assertIn("Fikrinize katılıyorum", self.grammar_text(7))
        self.assertIn("Geceyi beğendiniz mi", self.grammar_text(7))

    def test_mina_not_poya_is_the_nurse(self):
        self.assertIn("Mina is a nurse; Poya’s job is not stated", self.answer(8, 2)["en"])
        self.assertIn("Davetiniz için teşekkürler", self.grammar_text(8))
        self.assertIn("Mina'yım", self.grammar_text(8))

    def test_office_sorun_is_verb_but_neighbor_sorun_is_noun(self):
        def glosses(n):
            return [tk["gloss"]["en"] for t in self.draft(n)["turns"] for tk in t["tokens"] if word_key(tk["surface"], "tr") == "sorun"]
        self.assertEqual(glosses(5), ["problem"])
        self.assertEqual(glosses(9), ["ask; polite imperative"])
        self.assertIn("yönetiyorum", self.grammar_text(9))
        self.assertIn("olduğunuza", self.grammar_text(9))

    def test_train_inconsistencies_and_uncertainty_are_visible(self):
        d = self.draft(10)
        self.assertTrue(d["turns"][1]["translation"]["en"].startswith("No, it's free"))
        self.assertIn("I'm there too", d["turns"][3]["translation"]["en"])
        text = self.grammar_text(10)
        for s in ("Şiraz", "Evet, boş", "yolculuğu", "ödev", "uncertain", "not a verified timetable"):
            self.assertIn(s, text)

    def test_research_followup_times_stay_distinct(self):
        self.assertEqual(self.answer(11, 4)["en"], "Next week and next month")
        text = self.grammar_text(11)
        for s in ("şirketimin", "konuşuruz", "Türkçe düşününce", "tentative"):
            self.assertIn(s, text)
        self.assertIn("When thinking in Turkish", self.draft(11)["turns"][12]["translation"]["en"])

    def test_c1_quantifier_credit_and_handover(self):
        self.assertEqual(self.answer(12, 4)["en"], "More than fifty thousand families")
        text = self.grammar_text(12)
        for s in ("geçen yıl", "Konuşmanızın", "Söz artık sizde", "not the unique best", "rather than a guarantee"):
            self.assertIn(s.lower(), text.lower())
        self.assertIn("incoherent", self.draft(12)["turns"][15]["translation"]["en"])

    def test_locale_language_and_id_mismatches_are_rejected(self):
        for field, value in (("locale", "en-US"), ("targetLanguage", "es"), ("dialogueId", "en-t01-s01")):
            d = self.draft()
            d[field] = value
            with self.subTest(field=field), self.assertRaises(InvalidDraft):
                validate(d)

    def test_missing_card_or_translation_is_rejected(self):
        d = self.draft()
        d["learning"]["words"].pop(0)
        with self.assertRaisesRegex(InvalidDraft, "uncovered words"):
            validate(d)
        d = self.draft()
        del d["turns"][0]["translation"]["en"]
        with self.assertRaises(InvalidDraft):
            validate(d)

    def test_manifest_discovery_is_separate_from_authored_lessons(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            chapter = root / "01 - Introductions"
            chapter.mkdir()
            (chapter / "lesson.json").write_text("{}")
            manifest = root / "manifest" / "tr-t01-s01"
            manifest.mkdir(parents=True)
            (manifest / "latest.json").write_text("{}")
            self.assertEqual(lesson_paths(root, "json"), [chapter / "lesson.json"])
            self.assertEqual(lesson_paths(chapter, "json"), [chapter / "lesson.json"])
        self.assertEqual(len(lesson_paths(ENGLISH, "json")), 144)

    def test_cli_chapter_completeness_and_global_remaining(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--language", "tr", "--category", "01", "--require-complete"]), 0)
        self.assertIn("12/12 drafts; 0 remaining; 0 errors", output.getvalue())
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(["--language", "tr", "--require-complete"]), 1)
            self.assertEqual(main(["--language", "tr", "--category", "01", "--studio"]), 1)

    def test_cli_invalid_or_nonexistent_category_is_rejected(self):
        for category in ("../manifest", "1", "99"):
            with self.subTest(category=category), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                main(["--language", "tr", "--category", category])
            self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
