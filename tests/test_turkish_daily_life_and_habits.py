"""Turkish chapter 03: synchronized teaching and reviewed contextual distinctions."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
import unittest

from tools.validate_image_prompts import read_workbook
from tools.validate_reetalk import (
    ROOT, TURKISH, ENGLISH, InvalidDraft, lesson_paths, load, main, validate, word_key,
)

CHAPTER = TURKISH / "03 - زندگی روزمره و عادت‌ها"
TURN_COUNTS = [8, 8, 8, 8, 10, 10, 10, 10, 12, 12, 14, 16]
GENDERS = [
    ["man", "woman"], ["man", "man"], ["woman", "woman"], ["man", "woman"],
    ["man", "woman"], ["man", "woman"], ["woman", "woman"], ["man", "woman"],
    ["man", "man"], ["woman", "man"], ["man", "woman"], ["man", "woman"],
]
SOURCE_HASHES = {
    "01": "c467104e4ab62678b76af6d3639d69413559448e8c7f29cc2b14293955812ef6",
    "02": "06acb1424890c5bea727c7cff507bfb8c7b2e963a310bd5e600af4f49a3b2399",
    "03": "7ed1ef12f306e15c04afee93e9f2b59a23b8146f1180f0b94467451920b66657",
    "04": "b21ae92f6f217125b17e95e392a6fca3eee42446de8c6017d1d459171a159dc0",
    "05": "c4dedece234634a6e29739dbb6c5d2609a77e87834831d960d037af2a7ff44ba",
    "06": "8f556755e2657e643d61e95cd826af5e5739daf773399bdc6a9558096189c1aa",
    "07": "87886cd84c7092c520f7a93bcd935371e7dd84cf5ad515a52e3a39b5829869d3",
    "08": "cf0ceaff666045e99a38f5ca2c97c65b25dff27cc2acb638260ef22c3d701c7d",
    "09": "fb2f2939a9fda76b8231406e8ebb00038265feaa9e6278d4f7809341d0d874e3",
    "10": "f803849659c283953e43f7e6136ee2a590ba3e188ce68db491b81db716950b0e",
    "11": "4a4bf1af32841f5c1dee4f9d9b85636211010e58c1ef01a04d9c777ba295aa3b",
    "12": "28a430b1a1a8c8c33cad24e0494ff34372bb26641f4a248a33100ed41e29259d"
}


class TurkishDailyLifeAndHabitsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = sorted(CHAPTER.glob("*.json"))
        cls.drafts = [load(p) for p in cls.paths]

    def draft(self, n=1):
        return deepcopy(self.drafts[n - 1])

    def text(self, n):
        return "\n".join(t["text"] for t in self.drafts[n - 1]["turns"])

    def answer(self, n, q):
        question = self.drafts[n - 1]["learning"]["questions"][q - 1]
        return next(o["text"]["en"] for o in question["options"] if o["id"] == question["correctOptionId"])

    def gloss(self, n, t, key):
        return next(tk["gloss"]["en"] for tk in self.drafts[n - 1]["turns"][t - 1]["tokens"] if word_key(tk["surface"], "tr") == key)

    def test_twelve_pairs_with_display_titles_and_frozen_corrected_sources(self):
        self.assertEqual(len(self.paths), 12)
        self.assertEqual({p.stem for p in self.paths}, {p.stem for p in CHAPTER.glob("*.txt")})
        for n, (p, d) in enumerate(zip(self.paths, self.drafts), 1):
            with self.subTest(n=n):
                self.assertEqual(p.stem, f"{n:02} - {d['title']['fa']}")
                self.assertEqual(sha256(p.with_suffix(".txt").read_bytes()).hexdigest(), SOURCE_HASHES[f"{n:02}"])

    def test_all_drafts_validate_and_keep_original_turn_counts(self):
        for n, (p, d) in enumerate(zip(self.paths, self.drafts), 1):
            with self.subTest(n=n):
                validate(d, p.with_suffix(".txt").read_text(encoding="utf-8"))
                self.assertEqual(len(d["turns"]), TURN_COUNTS[n - 1])
                self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, len(d["turns"]) + 1)])
                self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(len(d["turns"]))])

    def test_metadata_and_levels_match_workbook(self):
        cells = read_workbook(ROOT / "scenarios.xlsx")["سناریوها"]
        for n, d in enumerate(self.drafts, 1):
            self.assertEqual(d["dialogueId"], f"tr-t03-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 25}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("daily-life-and-habits", "tr", "tr-TR"))
            self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n - 1])

    def test_speakers_keep_existing_english_names_and_profiles(self):
        for p, d in zip(sorted((ENGLISH / CHAPTER.name).glob("*.json")), self.drafts):
            self.assertEqual(d["speakers"], load(p)["speakers"])

    def test_all_tokens_have_context_matching_cards(self):
        for d in self.drafts:
            senses = [(w["text"], w["meaning"]["fa"], w["meaning"]["en"]) for w in d["learning"]["words"]]
            self.assertEqual(len(senses), len(set(senses)))
            for t in d["turns"]:
                self.assertEqual(" ".join(tk["surface"] for tk in t["tokens"]), t["text"])
                self.assertNotEqual(t["text"], t["translation"]["en"])
                self.assertRegex(t["translation"]["fa"], r"[آ-ی]")
                for tk in t["tokens"]:
                    self.assertIn((word_key(tk["surface"], "tr"), tk["gloss"]["fa"], tk["gloss"]["en"]), senses)

    def test_examples_quotes_and_translations_match_their_own_turns(self):
        for d in self.drafts:
            for section in ("words", "grammar", "phrases"):
                for item in d["learning"][section]:
                    e = item["example"]
                    turn = next(t for t in d["turns"] if t["text"] == e["text"])
                    self.assertEqual(e["translation"], turn["translation"])
                    if section == "words":
                        self.assertTrue(any(word_key(tk["surface"], "tr") == item["text"] and tk["gloss"] == item["meaning"] for tk in turn["tokens"]))
                    elif section == "grammar":
                        for table in item["tables"]:
                            for row in table["rows"]:
                                self.assertIn(row[0]["text"], e["text"])
                    else:
                        self.assertIn(item["text"], e["text"])

    def test_questions_cover_all_stages_and_rotate_answer_positions(self):
        for d in self.drafts:
            qs = d["learning"]["questions"]
            self.assertEqual({q["stage"] for q in qs}, {"gist", "detail", "review"})
            self.assertEqual({q["correctOptionId"] for q in qs}, {"o1", "o2", "o3"})
            self.assertGreaterEqual(len(qs), 5)
            for q in qs:
                self.assertTrue(set(q["evidenceTurnIds"]) <= {t["id"] for t in d["turns"]})

    def test_pronunciation_has_turkish_vowels_not_orthographic_soft_g(self):
        entries = {w["text"]: w["pronunciation"] for d in self.drafts for w in d["learning"]["words"]}
        for key, vowel in (("yarım", "ɯ"), ("bütün", "y"), ("görünüyor", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("uğraşırım", "değişir", "sağlığınız"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_running_time_is_approximate_duration_and_future_start(self):
        self.assertEqual(self.answer(1, 2), "At about six")
        self.assertEqual(self.answer(1, 3), "For half an hour before breakfast")
        self.assertEqual(self.answer(1, 4), "From tomorrow")
        self.assertTrue(self.answer(1, 5).startswith("No;"))
        self.assertEqual(self.gloss(1, 5, "bana"), "to me; for me")
        self.assertIn("I prefer", self.gloss(1, 4, "ederim"))

    def test_clock_time_watch_remaining_time_and_walking_time_stay_distinct(self):
        for q, expected in ((1, "The current time"), (2, "Nine thirty a.m."), (3, "At ten"), (4, "Five minutes"), (5, "Nima’s watch")):
            self.assertEqual(self.answer(2, q), expected)
        self.assertEqual(self.gloss(2, 3, "saatim"), "my watch")
        self.assertIn("half an hour left", self.gloss(2, 5, "saatim"))
        self.assertIn("saat kaç acaba", self.text(2))
        self.assertIn("hâlâ yarım saatim", self.text(2))

    def test_housework_has_correct_verbs_and_no_invented_spouse_gender(self):
        self.assertEqual(self.answer(3, 2), "On weekends")
        self.assertEqual(self.answer(3, 3), "Vacuuming carpets and cleaning windows")
        self.assertEqual(self.answer(3, 4), "Makes a short list every day")
        self.assertIn("gender not specified", self.gloss(3, 3, "eşim"))
        self.assertIn("pencereleri silmek", self.text(3))

    def test_friday_hosts_take_turns_and_work_after_friday_is_not_a_calendar_error(self):
        self.assertEqual(self.answer(4, 3), "Laila")
        self.assertEqual(self.answer(4, 4), "They take turns at their homes")
        self.assertTrue(self.answer(4, 5).startswith("No;"))
        self.assertIn("Kafeye mi", self.text(4))
        self.assertIn("sıra bende", self.text(4))

    def test_week_follows_dialogue_not_old_persian_calendar_title(self):
        self.assertEqual(self.answer(5, 2), "Monday to Friday")
        self.assertEqual(self.answer(5, 3), "Housework, shopping, and family visits")
        self.assertEqual(self.answer(5, 4), "Sunday")
        self.assertEqual(self.gloss(5, 4, "pazar"), "Sunday")
        self.assertIn("to the market", self.gloss(8, 9, "pazara"))
        self.assertNotIn("شنبه تا جمعه", self.drafts[4]["title"]["fa"])
        self.assertIn("kitap okurum", self.text(5))

    def test_dishwashing_rota_is_informal_consistent_and_not_already_completed(self):
        self.assertEqual(self.answer(6, 2), "Sara")
        self.assertEqual(self.answer(6, 3), "Arman")
        self.assertEqual(self.answer(6, 4), "Wash tonight and in future on his assigned day")
        self.assertIn("aynı gün yıkayacağım", self.text(6))
        self.assertTrue(self.answer(6, 5).startswith("No;"))
        self.assertIn("buzdolabının üzerindeki listeye", self.text(6))
        self.assertIn("bırakma", self.text(6))
        self.assertNotIn("bırakmayın", self.text(6))
        self.assertIn("promise", self.gloss(6, 5, "söz"))

    def test_sleep_suggestions_are_not_a_cure_and_doctor_advice_is_conditional(self):
        self.assertEqual(self.answer(7, 2), "Three a.m.")
        self.assertEqual(self.answer(7, 3), "Calm music before bed")
        self.assertEqual(self.answer(7, 4), "Afternoon coffee")
        self.assertEqual(self.answer(7, 5), "Consulting a doctor")
        for form in ("Belki", "rahatlatabilir", "sorun sürerse", "doktora danışmanız"):
            self.assertIn(form, self.text(7))
        self.assertIn("comes to mind", self.gloss(7, 5, "geliyor"))

    def test_week_plan_has_monday_parents_wednesday_deadline_and_future_confirmation(self):
        self.assertIn("Pazartesi annemi ve babamı", self.text(8))
        self.assertEqual(self.answer(8, 2), "By Wednesday; it can be earlier")
        self.assertEqual(self.answer(8, 3), "Thursday")
        self.assertEqual(self.answer(8, 4), "Market in the morning, then the exhibition")
        self.assertTrue(self.answer(8, 5).startswith("No;"))
        self.assertIn("Cuma bir toplantım", self.text(8))

    def test_smoking_duration_is_before_quitting_and_support_is_personal(self):
        self.assertEqual(self.answer(9, 2), "Smoking duration before quitting")
        self.assertEqual(self.answer(9, 3), "Medical support and his determination")
        self.assertEqual(self.answer(9, 4), "Climbing stairs without getting tired")
        self.assertTrue(self.answer(9, 5).startswith("No;"))
        self.assertIn("doctor’s recommendation", self.answer(9, 6))
        self.assertEqual(self.gloss(9, 6, "adım"), "step (with atmak)")
        self.assertIn("doktorumun önerdiği", self.text(9))

    def test_elham_is_coherent_first_person_not_a_third_namesake(self):
        self.assertEqual(self.drafts[9]["speakers"][0]["name"], "Elham")
        self.assertEqual(self.answer(10, 1), "Herself and her constant rushing")
        self.assertEqual(self.answer(10, 2), "Share some with others")
        self.assertEqual(self.answer(10, 3), "Elham feels she must do everything herself")
        self.assertEqual(self.answer(10, 5), "A deduction about Elham’s exhaustion")
        self.assertTrue(self.answer(10, 6).startswith("No;"))
        self.assertTrue(self.drafts[9]["turns"][0]["text"].startswith("Hep acele ediyorum"))
        self.assertIn("I try", self.gloss(10, 3, "çalışıyorum"))

    def test_productivity_has_evening_buffer_flexible_metaphor_and_future_trial(self):
        self.assertEqual(self.answer(11, 2), "Three")
        self.assertEqual(self.answer(11, 3), "Leaves buffer time in the evening schedule")
        self.assertEqual(self.answer(11, 4), "Tasks that do not fit his priorities")
        self.assertEqual(self.answer(11, 5), "A plan should be flexible")
        self.assertEqual(self.answer(11, 6), "Poya has the experience; Mina will try next week")
        for form in ("Akşam programımda", "hayır demeyi", "zihnimi açar", "hapsetmemeli"):
            self.assertIn(form, self.text(11))

    def test_c1_purpose_metaphor_tentative_claim_and_required_boundary(self):
        self.assertEqual(self.answer(12, 1), "Balance between work and life")
        self.assertIn("takes over", self.answer(12, 3))
        self.assertTrue(self.answer(12, 4).startswith("No;"))
        self.assertEqual(self.answer(12, 5), "It may vary by person, but its existence is necessary")
        self.assertIn("verbs swapped", self.answer(12, 6))
        for form in ("Çalışmak için mi yaşıyoruz", "yaşamak için mi çalışıyoruz", "gelebilir", "değişebilir", "mutlaka var olmalı"):
            self.assertIn(form, self.text(12))
        self.assertIn("necessity", self.gloss(12, 16, "olmalı"))
        self.assertEqual(self.gloss(12, 8, "ya"), "or (with da)")

    def test_known_errors_and_placeholder_disclaimers_do_not_return(self):
        bad = [
            "routine'nizi", "Bende ortak", "zamanınız var mı", "ofise buradan",
            "pencereleri süpürmek", "Kafeye mı", "Tedariklerimizi", "kitap okunurum",
            "Pazartesi'den", "Cuma'ya", "Selasay", "sirası", "Değerliyorum",
            "annemeleri", "Cuma'da", "Örnekiniz", "aklımı clear", "hayır diyemeyi",
            "Fikrime katılıyorum", "yaşıyoruz mu", "çalış mısınız",
        ]
        for d in self.drafts:
            live = json.dumps(d, ensure_ascii=False)
            for form in bad:
                self.assertNotIn(form, live)
            self.assertNotRegex(live, r"(?i)TODO|TBD|placeholder|faulty|malformed|incoherent|نامعیار|معیوب|خطای منبع")

    def test_studio_rejects_only_first_four_short_dialogues(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 4:
                with self.assertRaises(InvalidDraft):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_mutations_to_source_examples_coverage_or_evidence_are_rejected(self):
        with self.assertRaisesRegex(InvalidDraft, "differs from source"):
            validate(self.draft(), "Reza: Wrong text.")
        for section in ("words", "grammar", "phrases"):
            d = self.draft()
            d["learning"][section][0]["example"]["translation"]["fa"] = "ترجمهٔ نادرست"
            with self.assertRaisesRegex(InvalidDraft, "translation differs"):
                validate(d)
        d = self.draft()
        d["learning"]["words"] = []
        with self.assertRaises(InvalidDraft):
            validate(d)
        d = self.draft()
        d["learning"]["questions"][0]["evidenceTurnIds"] = ["t99"]
        with self.assertRaisesRegex(InvalidDraft, "unknown evidence"):
            validate(d)

    def test_cli_completeness_is_scoped_to_chapter_not_unauthored_rest(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--language", "tr", "--category", "03", "--require-complete"]), 0)
        self.assertIn("12/12 drafts; 0 remaining; 0 errors", out.getvalue())
        out = StringIO()
        authored = len(lesson_paths(TURKISH, "json"))
        total = len(lesson_paths(TURKISH, "txt"))
        with redirect_stdout(out):
            self.assertEqual(main(["--language", "tr"]), 0)
        self.assertIn(f"{authored}/{total} drafts; {total-authored} remaining; 0 errors", out.getvalue())
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(["--language", "tr", "--require-complete"]), 1)


if __name__ == "__main__":
    unittest.main()
