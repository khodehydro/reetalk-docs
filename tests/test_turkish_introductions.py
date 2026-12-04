"""Reviewed Turkish source, synchronized teaching content, and locale regressions."""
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
# Snapshot of the editorially corrected sources approved for this revision.
SOURCE_HASHES = {
    "01": "d357f8667f3ca29235c6c7e78c4c7a82990436b9deb5caf11fe741879dfe177a",
    "02": "04bbb72c747a9b6f9fd1505eacc327aa54efd48b88d76e45e17d0b4a95608b0c",
    "03": "4c8b4be2afd3cd53f5ad912e704945f1405a1b6028965933192bd0219b98218a",
    "04": "6c9eaaa1f88fbb2d04aa68df4bc5d89115c2b784edef307ba996beaa11904824",
    "05": "4d50443f9acbdaf93354b9e85cc5428eeb8440f2ed38ad859dfe4f5fde8be496",
    "06": "842c3e2cf65001ab4ba24761bc9b03ed8f71eda13c671c06bd5fe8d7971a51a3",
    "07": "b23b726bb5fc149644cf30d24aecbb36c8769ccc18f806bbe30d80220000435d",
    "08": "b128ec82515946c5ce0c0e0253794b601cac106391563b06e22875d64607809c",
    "09": "6bc2b25f8cd1092adb1db6107cb65b7c36baacf061f9be5ba3db0c87dda1fdab",
    "10": "fa2ece005a88460abcbd81cba22fec96f168433cafe09b477b4001e24886a970",
    "11": "0a68d5f8e6c39294987f524b2744a59b8831c60a7512ef29275a72727f6cdc0e",
    "12": "1d8d07e45d5c46a980fc10b1754e9166a618c71f8e164ae33f519b1cbcd37226"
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

    def test_reviewed_source_snapshot(self):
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
        self.assertNotIn("ɡ", words["sağlığı"]["pronunciation"]["ipa"])
        self.assertIn("ː", words["sağlığı"]["pronunciation"]["ipa"])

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

    def test_classroom_uses_correct_case_and_meeting_formula(self):
        d = self.draft(3)
        self.assertIn("hobilerinizden bahseder misiniz", d["turns"][5]["text"])
        self.assertIn("Tanıştığıma memnun oldum", d["turns"][3]["text"])
        self.assertIn("Tebrizliyim", d["turns"][4]["text"])
        self.assertEqual(self.answer(3, 5)["en"], "The topic: about your hobbies")

    def test_contact_details_and_fixes_are_not_confused(self):
        d = self.draft(4)
        self.assertEqual(self.answer(4, 1)["en"], "Parisa’s number and Nima’s email")
        self.assertEqual(self.answer(4, 2)["en"], "5551234")
        self.assertEqual(self.answer(4, 3)["en"], "nima.rezaei")
        self.assertIn("telefon numaranız nedir", d["turns"][0]["text"])
        self.assertIn("beni arar mısınız", d["turns"][6]["text"])
        self.assertEqual(self.answer(4, 5)["en"], "On arriving home safely")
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
        self.assertIn("senin sayende", self.grammar_text(6))
        self.assertIn("seni arkadaşım Leila ile tanıştırmak istiyorum", d["turns"][0]["text"])
        self.assertIn("dost canlısıdır", self.grammar_text(6))

    def test_party_agreement_and_question_are_correct(self):
        d = self.draft(7)
        self.assertTrue(d["turns"][6]["text"].startswith("Size katılıyorum"))
        self.assertIn("I agree with you", d["turns"][6]["translation"]["en"])
        self.assertIn("partiyi beğendiniz mi", d["turns"][4]["text"])
        self.assertEqual(self.answer(7, 5)["en"], "I agree with you")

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

    def test_train_replies_and_lending_offer_are_coherent(self):
        d = self.draft(10)
        self.assertTrue(d["turns"][1]["text"].startswith("Evet, boş"))
        self.assertTrue(d["turns"][1]["translation"]["en"].startswith("Yes, it's free"))
        self.assertIn("oraya gidiyorum", d["turns"][3]["text"])
        self.assertIn("I'm going there too", d["turns"][3]["translation"]["en"])
        self.assertIn("Siz ne tür kitaplar okuyorsunuz", d["turns"][7]["text"])
        self.assertEqual(d["turns"][8]["speakerId"], "sorayya")
        self.assertIn("roman okuyorum", d["turns"][8]["text"])
        self.assertIn("ödünç verebilirim", d["turns"][11]["text"])
        self.assertEqual(self.answer(10, 5)["en"], "Lending a book from his bag")
        self.assertIn("not a verified timetable", self.grammar_text(10))

    def test_research_followup_times_stay_distinct(self):
        self.assertEqual(self.answer(11, 4)["en"], "Next week and next month")
        text = self.grammar_text(11)
        for s in ("şirketimin", "konuşuruz", "Görünüşe göre", "tentative"):
            self.assertIn(s, text)
        self.assertIn("It seems we have", self.draft(11)["turns"][12]["translation"]["en"])
        self.assertEqual(self.answer(11, 6)["en"], "Questions beforehand, details at the meeting")

    def test_c1_quantifier_credit_and_handover(self):
        self.assertEqual(self.answer(12, 4)["en"], "More than fifty thousand families")
        text = self.grammar_text(12)
        for s in ("geçen yıl", "ele alacak mısınız", "Söz artık sizde", "not the unique best", "rather than a guarantee"):
            self.assertIn(s.lower(), text.lower())
        d = self.draft(12)
        self.assertIn("konuşmamın sonunda sorularınızı yanıtlayacağım", d["turns"][10]["text"])
        self.assertIn("Konuşmanıza geçmeden önce", d["turns"][13]["text"])
        self.assertIn("Söz artık sizde", d["turns"][15]["text"])
        self.assertEqual(self.answer(12, 6)["en"], "Hands the floor to the doctor to begin the talk")

    def test_filenames_match_display_titles_and_source_speakers(self):
        for p, d in zip(self.paths, self.drafts):
            self.assertEqual(p.stem, f"{p.name[:2]} - {d['title']['fa']}")
        self.assertNotIn("علی", self.paths[1].stem)
        self.assertNotIn("پویا چه", self.paths[7].stem)

    def test_known_bad_target_forms_do_not_reappear(self):
        bad = [
            "varsa mı", "arayır", "Leila'ım", "Şiraz'lıyım", "İzmir'liyim",
            "Tabriz'liyim", "Nadia'ım", "komşumuzsınız", "komşusuunuz", "komşuumuz",
            "vasıtalanarak", "dostcanlıdır", "Fikrime katılıyorum", "geceyi mı",
            "Mina'yim", "yönetitim", "Arash'im", "Milad'im", "olduklarına",
            "Şaıraz", "ödev ederim", "konuşurumuz", "Türkçe düşününce",
            "söylevisinizin", "Tam değerlendirme sunumu", "geçtiği yıl",
            "Tanışmaya memnun oldum", "davette olduklarınız", "yolculuku",
            "güzel bir kitab var", "Istiyorsanız", "senle tanışmaktan",
        ]
        import json
        for p, d in zip(self.paths, self.drafts):
            live = p.with_suffix(".txt").read_text() + json.dumps(d, ensure_ascii=False)
            for form in bad:
                with self.subTest(path=p.name, form=form):
                    self.assertNotIn(form, live)

    def test_live_translations_and_glosses_have_no_old_error_disclaimers(self):
        import json
        import re
        stale = re.compile(r"faulty|malformed|nonstandard|incoherent|نامعیار|معیوب|غلط|خطای منبع", re.I)
        for d in self.drafts:
            self.assertIsNone(stale.search(json.dumps(d, ensure_ascii=False)))
            for t in d["turns"]:
                self.assertNotIn("[", t["translation"]["en"])
                self.assertNotIn("[", t["translation"]["fa"])

    def test_register_is_consistently_polite_in_contact_exchange(self):
        turns = self.draft(4)["turns"]
        self.assertIn("numaranız", turns[0]["text"])
        self.assertIn("adresiniz", turns[3]["text"])
        self.assertIn("mısınız", turns[6]["text"])
        self.assertIn("size", turns[7]["text"])
        self.assertIn("yaşıyorsunuz", self.draft(2)["turns"][6]["text"])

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
