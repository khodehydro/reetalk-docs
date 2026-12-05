"""Spanish introductions: synchronized sources, language support and editorial regressions."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import unittest

from tools.validate_image_prompts import read_workbook
from tools.validate_reetalk import (
    ROOT, SPANISH, ENGLISH, TURKISH, LANGUAGES, InvalidDraft,
    lesson_paths, load, main, validate, word_key,
)

CHAPTER = SPANISH / "01 - معرفی و آشنایی"
COUNTS = [8, 8, 8, 8, 10, 10, 10, 10, 12, 12, 14, 16]
GENDERS = [
    ["woman", "man"], ["woman", "man"], ["woman", "woman"], ["man", "woman"],
    ["woman", "man"], ["man", "man"], ["woman", "man"], ["man", "woman"],
    ["man", "man"], ["woman", "man"], ["woman", "man"], ["woman", "woman"],
]
SOURCE_HASHES = {'01': 'ecf9f44a595ede5329bec1c9d06ab78f4846c9697409a98abc2036d309aa8d61',
 '02': 'b282b571581024e99ddbae482a9bab75a13c936e678b8d9bdecc6c1f57b18b05',
 '03': '8b461bd954df6717866cdb11bfc404cbe157c1579602a60b041ef9c2a28cd700',
 '04': '4aa34f6b4e59cc0236dcfef0ad015089d1d26a24d685e740ec89b99feb04cede',
 '05': '2372c6a727096ae0556b5dc9f9bb7182b04d8ab06057a62f1192c750b9b83c56',
 '06': '55ac8123318579bdd7ac9cd9433d7208fe1028151fe9804230537cf8d0c16d43',
 '07': '925f09ff714b046262984e1dcd8c001c8db39da431c8e21d46dae420272efcf3',
 '08': 'c0ebc5bac97857a38d6ac314720bc11d9a942f276fb580f4875c9e11fcf312e7',
 '09': 'd335b5ee6664786b6dbc2c0ed83ee68cff129a2eae59e30f4c632efe748917fd',
 '10': 'b921e02b72a3df3c7ee29ddd29e74c38e188d931a177df3be45bc90d1020f53f',
 '11': '6c76d5d5d0c6721179ed044b4c12b46886ffef59330987b936cd4cf873602afd',
 '12': 'd45cb986e824678ab4587c0dd31695dec4b78994af256ff19222874d243694f4'}


class SpanishIntroductionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = lesson_paths(CHAPTER, "json")
        cls.drafts = [load(p) for p in cls.paths]

    def draft(self, n=1):
        return deepcopy(self.drafts[n - 1])

    def text(self, n):
        return "\n".join(t["text"] for t in self.drafts[n - 1]["turns"])

    def gloss(self, n, turn, key):
        return [tk["gloss"]["en"] for tk in self.drafts[n - 1]["turns"][turn - 1]["tokens"]
                if word_key(tk["surface"], "es") == key]

    def answer(self, n, q):
        question = self.drafts[n - 1]["learning"]["questions"][q - 1]
        return next(o["text"]["en"] for o in question["options"] if o["id"] == question["correctOptionId"])

    def test_twelve_pairs_and_corrected_source_snapshot(self):
        self.assertEqual(len(self.paths), 12)
        self.assertEqual({p.stem for p in self.paths}, {p.stem for p in lesson_paths(CHAPTER, "txt")})
        for n, (p, d) in enumerate(zip(self.paths, self.drafts), 1):
            with self.subTest(n=n):
                self.assertEqual(p.stem, f"{n:02} - {d['title']['fa']}")
                self.assertEqual(sha256(p.with_suffix(".txt").read_bytes()).hexdigest(), SOURCE_HASHES[f"{n:02}"])

    def test_every_draft_validates_against_its_corrected_text(self):
        for p, d in zip(self.paths, self.drafts):
            with self.subTest(path=p.name):
                validate(d, p.with_suffix(".txt").read_text(encoding="utf-8"))

    def test_workbook_levels_and_language_metadata(self):
        cells = read_workbook(ROOT / "scenarios.xlsx")["سناریوها"]
        for n, d in enumerate(self.drafts, 1):
            with self.subTest(n=n):
                self.assertEqual(d["level"], cells[f"H{n+1}"])
                self.assertEqual(d["dialogueId"], f"es-t01-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("introductions", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_studio_does_not_silently_pad_short_sources(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 4:
                with self.assertRaisesRegex(InvalidDraft, "turn count outside accepted range"):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 126)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 834)
        for d in self.drafts:
            self.assertEqual(len(d["learning"]["grammar"]), 6)
            self.assertEqual(len(d["learning"]["phrases"]), 6)
            self.assertEqual(len(d["learning"]["questions"]), 4)

    def test_tokens_reconstruct_text_and_have_matching_context_cards(self):
        for d in self.drafts:
            words=d["learning"]["words"]
            for t in d["turns"]:
                self.assertEqual(" ".join(tk["surface"] for tk in t["tokens"]), t["text"])
                for tk in t["tokens"]:
                    self.assertTrue(any(w["text"]==word_key(tk["surface"], "es") and w["meaning"]==tk["gloss"] for w in words), tk)

    def test_all_examples_keep_actual_turn_translations(self):
        for d in self.drafts:
            for kind in ("words", "grammar", "phrases"):
                for item in d["learning"][kind]:
                    ex=item["example"]
                    self.assertTrue(any(t["text"]==ex["text"] and t["translation"]==ex["translation"] for t in d["turns"]))

    def test_every_grammar_table_has_a_source_fragment(self):
        for n,d in enumerate(self.drafts,1):
            for g in d["learning"]["grammar"]:
                for table in g["tables"]:
                    self.assertTrue(table["rows"])
                    for row in table["rows"]:
                        self.assertIn(row[0]["text"], g["example"]["text"], (n,g["id"]))
                        self.assertEqual(len(row), len(table["columns"]))

    def test_phrase_examples_actually_contain_the_phrase(self):
        for d in self.drafts:
            for p in d["learning"]["phrases"]:
                self.assertIn(p["text"], p["example"]["text"])
                self.assertGreaterEqual(len(p["context"]["en"]), 8)

    def test_questions_cover_gist_detail_review_and_valid_evidence(self):
        for d in self.drafts:
            questions=d["learning"]["questions"]
            self.assertEqual({q["stage"] for q in questions}, {"gist", "detail", "review"})
            for q in questions:
                self.assertTrue(q["evidenceTurnIds"])
                self.assertLessEqual(set(q["evidenceTurnIds"]), {t["id"] for t in d["turns"]})
                self.assertIn(q["correctOptionId"], {o["id"] for o in q["options"]})
                self.assertEqual(len(q["options"]), 3)

    def test_pronunciations_are_populated_without_engine_markers(self):
        for d in self.drafts:
            for k in ("words", "phrases"):
                for w in d["learning"][k]:
                    p=w["pronunciation"]
                    self.assertRegex(p["faReading"], r"[آ-ی]")
                    self.assertRegex(p["ipa"], r"^/.+/$")
                    self.assertNotRegex(p["ipa"], r"[()_0-9\u200d]")

    def test_persian_readings_keep_affricates_and_nasals(self):
        words={w["text"]:w for d in self.drafts for w in d["learning"]["words"]}
        self.assertIn("چ", words["charla"]["pronunciation"]["faReading"])
        self.assertIn("ن", words["distinguidos"]["pronunciation"]["faReading"])
        self.assertIn("ی", words["hoy"]["pronunciation"]["faReading"])
        self.assertTrue(words["ustedes"]["pronunciation"]["faReading"].startswith("ا"))

    def test_spanish_token_normalization_preserves_accents_and_email_dots(self):
        for value,expected in [("¿Cómo?","cómo"),("¡Sí!","sí"),("cafe\u0301,","café"),("nima.rezaei","nima.rezaei"),("páginas;","páginas")]:
            self.assertEqual(word_key(value,"es"),expected)
        self.assertNotEqual(word_key("sí","es"), word_key("si","es"))
        self.assertNotEqual(word_key("tu","es"), word_key("tú","es"))

    def test_first_introduction_does_not_assume_amirs_name(self):
        self.assertNotIn("Amir",self.draft()["turns"][0]["text"])
        self.assertIn("Soy Amir",self.text(1))

    def test_titles_match_actual_subjects(self):
        self.assertEqual(self.draft(2)["title"]["fa"],"اهل کجایی؟")
        self.assertEqual(self.draft(8)["title"]["en"],"Work and Hobbies")
        self.assertNotIn("Ali", self.text(2))
        self.assertIn("Mina’s job",self.answer(8,1))

    def test_teacher_gender_agreement(self):
        self.assertIn("Encantada de conocerte",self.text(3))
        self.assertNotIn("Encantado",self.text(3))

    def test_contact_register_is_consistently_informal(self):
        self.assertIn("Disculpa",self.text(4))
        self.assertNotIn("Disculpe",self.text(4))
        self.assertIn("tu número",self.text(4))
        self.assertIn("arroba example punto com",self.text(4))
        self.assertEqual(self.draft(4)["turns"][4]["translation"]["en"],"It is nima.rezaei@example.com.")

    def test_female_neighbors_have_correct_agreement(self):
        self.assertIn("una vecina maravillosa",self.text(5))
        self.assertIn("la nueva vecina",self.text(8))
        self.assertNotIn("nuevo vecino",self.draft(8)["turns"][0]["text"])

    def test_friend_has_no_invented_speaking_role_or_confirmed_coffee(self):
        self.assertEqual([s["name"] for s in self.draft(6)["speakers"]],["Reza","Sam"])
        self.assertIn("le preguntaré a Laila",self.text(6))
        self.assertIn("pending",self.answer(6,4))

    def test_party_host_is_not_confused_with_a_guest_or_named(self):
        self.assertIn("cómo conoces a quien la organiza",self.text(7))
        self.assertNotIn("al invitado",self.text(7))
        self.assertNotIn("usted",self.text(7))
        self.assertIn("te escribiré mañana",self.text(7))

    def test_una_homograph_and_trabajo_are_contextual(self):
        self.assertEqual(self.gloss(8,8,"una"),["I may join; subjunctive of unirse"])
        self.assertEqual(self.gloss(5,8,"una"),["a; one, feminine"])
        self.assertEqual(self.gloss(2,6,"trabajo"),["I work"])
        self.assertEqual(self.gloss(2,8,"trabajo"),["work; job"])

    def test_work_schedule_and_location_are_not_confused(self):
        self.assertIn("cada mañana a las nueve",self.text(9))
        self.assertIn("segundo piso",self.text(9))
        self.assertIn("nine",self.answer(9,2))
        self.assertIn("second floor",self.answer(9,3))

    def test_train_reply_formality_and_soler_agree(self):
        self.assertTrue(self.draft(10)["turns"][1]["text"].startswith("Sí, está libre"))
        self.assertIn("siéntese",self.text(10))
        self.assertIn("usted",self.text(10))
        self.assertNotIn("yo suele",self.text(10).lower())
        self.assertEqual(self.gloss(10,4,"mañana"),["tomorrow","morning"])
        self.assertEqual(self.gloss(10,7,"suelo"),["I usually do"])

    def test_train_estimate_is_not_a_tehran_timetable(self):
        self.assertNotIn("Tehran",self.text(10))
        grammar=self.draft(10)["learning"]["grammar"][3]["explanation"]["en"]
        self.assertIn("not real timetable",grammar)
        self.assertIn("offers",self.answer(10,4))

    def test_collaboration_stays_tentative_and_solar_is_primary(self):
        self.assertIn("Solar",self.answer(11,3))
        self.assertIn("remains possible",self.answer(11,4))
        self.assertIn("quizá podamos programar",self.text(11))

    def test_doctor_is_female_in_spanish_and_uses_infinitive(self):
        self.assertEqual(self.draft(12)["speakers"][0]["gender"],"woman")
        self.assertIn("privilegio dirigirme",self.text(12))
        self.assertNotIn("dirigiéndome",self.text(12))
        for word in ("doctora","oradora","honrada"):
            self.assertIn(word,self.text(12))

    def test_conference_introduction_does_not_end_the_main_talk(self):
        self.assertIn("Before the presentation".lower(),self.answer(12,1).lower())
        self.assertIn("puede comenzar su presentación",self.draft(12)["turns"][-1]["text"])
        self.assertNotIn("siguiente orador",self.text(12))
        self.assertIn("not guaranteed",self.answer(12,4))

    def test_fictional_statistic_is_reported_not_verified(self):
        self.assertIn("More than fifty thousand last year",self.answer(12,3))
        self.assertIn("not a verified medical claim",self.draft(12)["learning"]["grammar"][4]["explanation"]["en"])

    def test_spanish_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):
            result=main(["--language","es","--category","01","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_cli_studio_flags_the_four_short_sources(self):
        out=StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            result=main(["--language","es","--category","01","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("4 errors",out.getvalue())

    def test_wrong_language_locale_and_id_are_rejected(self):
        for field,value in [("locale","es-ES"),("targetLanguage","zz"),("dialogueId","tr-t01-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)

    def test_stale_examples_and_unknown_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_missing_word_card_and_changed_source_are_rejected(self):
        d=self.draft();d["learning"]["words"]=[w for w in d["learning"]["words"] if w["text"]!="hola"]
        with self.assertRaisesRegex(InvalidDraft,"uncovered words"):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Sara: Texto cambiado.")

    def test_existing_english_and_turkish_locales_still_validate(self):
        self.assertEqual(LANGUAGES["en"][1],"en-US")
        self.assertEqual(LANGUAGES["tr"][1],"tr-TR")
        for root in (ENGLISH,TURKISH):
            p=lesson_paths(root,"json")[0]
            validate(load(p),p.with_suffix(".txt").read_text(encoding="utf-8"))
        self.assertEqual(word_key("IŞIK","tr"),"ışık")
        self.assertEqual(word_key("Nima.Rezaei,","en"),"nima.rezaei")


if __name__ == "__main__":
    unittest.main()
