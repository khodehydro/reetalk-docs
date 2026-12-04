"""Turkish chapter 02: corrected dialogue, contextual teaching and scope regressions."""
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

CHAPTER = TURKISH / "02 - خانواده و دوستان"
TURN_COUNTS = [8, 8, 8, 10, 10, 10, 12, 12, 12, 12, 14, 16]
GENDERS = [
    ["man", "woman"], ["woman", "woman"], ["woman", "man"],
    ["man", "woman"], ["man", "woman"], ["woman", "woman"],
    ["woman", "woman"], ["man", "woman"], ["man", "man"],
    ["woman", "woman"], ["man", "woman"], ["man", "woman"],
]
# Frozen corrected TXT snapshots; JSON must also match the complete TXT below.
SOURCE_HASHES = {
    "01": "ac3fdfe4ce5364ea5e50b13f6ddfb0a00a8deeac5c373bdaac67073522c3775d",
    "02": "17aeae096e8f56223de40336c0337c0d49466e7dc5335022d93073fc3c300ccb",
    "03": "ad818d01cc25597eaff1cb52fd5c0dc6ff26395e825ec1e3c7e86f02333f0972",
    "04": "81ebb646c57f75828c32f98ae8fd7367fa861931359888fc0ba32eebbec22fa7",
    "05": "9a6f3c5810d014c3b00d58161de27be9e6a29e8b2a693b9c11c1d1ad494b768d",
    "06": "68150a66a6a8d8d4fbc812a1ab3243824f89fea42030fad4bce3ba81d6067243",
    "07": "29f4e7e4314e1036ff0510f328c4b2d96412052f0c34fae9d5b1663b84674a7f",
    "08": "0f9d84a77009ba93b76b600fe2ea4808657e7df3b1101e46bb9a4783316e6357",
    "09": "bda9fe7f8047807d0d7500b700f7a8b12b59b8851612d6e4903347cda277a516",
    "10": "de84fe5a3809ccc8bb68bcb390fb7fc04e540a391cf1b8c36f5990308b37ecab",
    "11": "bc6976f4ee3ff953343b7428191b8e2601eab279a287fac1ca5344285edfc535",
    "12": "80c33219b7d95a795cc676250b541e9798b8b0ec23ca395811b5db2713671551"
}


class TurkishFamilyAndFriendsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = sorted(CHAPTER.glob("*.json"))
        cls.drafts = [load(p) for p in cls.paths]

    def draft(self, n=1):
        return deepcopy(self.drafts[n - 1])

    def answer(self, n, q):
        question = self.drafts[n - 1]["learning"]["questions"][q - 1]
        return next(o["text"]["en"] for o in question["options"] if o["id"] == question["correctOptionId"])

    def text(self, n):
        return "\n".join(t["text"] for t in self.drafts[n - 1]["turns"])

    def gloss(self, n, t, surface):
        return next(tk["gloss"]["en"] for tk in self.drafts[n - 1]["turns"][t - 1]["tokens"] if word_key(tk["surface"], "tr") == surface)

    def test_exactly_twelve_pairs_and_matching_display_titles(self):
        self.assertEqual(len(self.paths), 12)
        self.assertEqual({p.stem for p in self.paths}, {p.stem for p in CHAPTER.glob("*.txt")})
        for n, (p, d) in enumerate(zip(self.paths, self.drafts), 1):
            self.assertEqual(p.stem, f"{n:02} - {d['title']['fa']}")

    def test_corrected_source_snapshots(self):
        for p in CHAPTER.glob("*.txt"):
            with self.subTest(path=p.name):
                self.assertEqual(sha256(p.read_bytes()).hexdigest(), SOURCE_HASHES[p.name[:2]])

    def test_complete_chapter_validation(self):
        for p, d in zip(self.paths, self.drafts):
            with self.subTest(path=p.name):
                validate(d, p.with_suffix(".txt").read_text(encoding="utf-8"))

    def test_ids_levels_speakers_and_original_turn_counts(self):
        sheet = read_workbook(ROOT / "scenarios.xlsx")["سناریوها"]
        for n, d in enumerate(self.drafts, 1):
            with self.subTest(n=n):
                self.assertEqual(d["dialogueId"], f"tr-t02-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("family-and-friends", "tr", "tr-TR"))
                self.assertEqual(d["level"], sheet[f"H{n + 13}"])
                self.assertEqual(len(d["turns"]), TURN_COUNTS[n - 1])
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n - 1])
                self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, len(d["turns"]) + 1)])
                self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(len(d["turns"]))])

    def test_shared_names_keep_existing_gender_profiles(self):
        profiles = {}
        for p in lesson_paths(ENGLISH / "02 - خانواده و دوستان", "json"):
            for s in load(p)["speakers"]:
                profiles[s["name"]] = s["gender"]
        for d in self.drafts:
            for s in d["speakers"]:
                if s["name"] in profiles:
                    self.assertEqual(s["gender"], profiles[s["name"]])

    def test_translations_and_tokens_are_real_and_complete(self):
        for d in self.drafts:
            for t in d["turns"]:
                self.assertNotEqual(t["text"], t["translation"]["en"])
                self.assertRegex(t["translation"]["fa"], r"[آ-ی]")
                self.assertEqual(" ".join(tk["surface"] for tk in t["tokens"]), t["text"])
                for tk in t["tokens"]:
                    self.assertTrue(any(
                        w["text"] == word_key(tk["surface"], "tr") and w["meaning"] == tk["gloss"]
                        for w in d["learning"]["words"]
                    ), (d["dialogueId"], t["id"], tk))

    def test_every_teaching_example_has_exact_turn_translation(self):
        for d in self.drafts:
            for section in ("words", "grammar", "phrases"):
                for item in d["learning"][section]:
                    e = item["example"]
                    self.assertTrue(any(e["text"] == t["text"] and e["translation"] == t["translation"] for t in d["turns"]))
                    if section == "words":
                        self.assertTrue(any(word_key(tk["surface"], "tr") == item["text"] and tk["gloss"] == item["meaning"] for tk in next(t["tokens"] for t in d["turns"] if t["text"] == e["text"])))
                    if section == "grammar":
                        for table in item["tables"]:
                            for row in table["rows"]:
                                self.assertIn(row[0]["text"], e["text"])
                    if section == "phrases":
                        self.assertIn(item["text"], e["text"])

    def test_questions_have_review_evidence_and_rotating_answers(self):
        for d in self.drafts:
            qs = d["learning"]["questions"]
            self.assertEqual({q["stage"] for q in qs}, {"gist", "detail", "review"})
            self.assertEqual({q["correctOptionId"] for q in qs}, {"o1", "o2", "o3"})
            self.assertGreaterEqual(len(qs), 5)
            for q in qs:
                self.assertTrue(set(q["evidenceTurnIds"]) <= {t["id"] for t in d["turns"]})

    def test_pronunciation_preserves_turkish_vowel_distinctions(self):
        examples = {w["text"]: w["pronunciation"] for d in self.drafts for w in d["learning"]["words"]}
        for surface, vowel in (("kız", "ɯ"), ("güzel", "y"), ("dört", "ø"), ("iki", "i")):
            self.assertIn(vowel, examples[surface]["ipa"])
        for surface in ("ağaç", "öğretti", "doğru"):
            self.assertNotIn("ɡ", examples[surface]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_hamid_count_includes_himself(self):
        self.assertIn("Sekiz kişiyiz", self.text(1))
        self.assertIn("biz altı kardeş", self.text(1))
        self.assertEqual(self.answer(1, 2), "Eight")
        self.assertEqual(self.answer(1, 3), "Three")

    def test_photo_age_story_routine_and_picnic_cook(self):
        self.assertEqual(self.answer(2, 2), "Mina at five")
        self.assertEqual(self.answer(2, 3), "Every evening before bed")
        self.assertEqual(self.answer(2, 4), "Mina’s father")
        self.assertIn("me", self.gloss(2, 3, "benim"))
        self.assertIn("pikniktesiniz", self.text(2))
        self.assertIn("günüydü", self.text(2))

    def test_siblings_do_not_acquire_an_invented_age(self):
        self.assertEqual(self.answer(3, 2), "Two brothers and one sister")
        self.assertIn("other brother’s age is unstated", self.answer(3, 3))
        self.assertIn("kardeşlerimden biri on dört", self.text(3))
        self.assertIn("aynı yaşta", self.text(3))
        self.assertEqual(self.answer(3, 5), "A wish for a similar relationship")

    def test_friend_personality_and_appearance_stay_distinct(self):
        self.assertEqual(self.answer(4, 2), "Since primary school")
        self.assertEqual(self.answer(4, 3), "Funny, optimistic, and helpful")
        self.assertEqual(self.answer(4, 4), "Tall with short black hair")
        self.assertEqual(self.answer(4, 5), "Leila’s inference from Sina’s account")

    def test_friday_plan_has_revised_time_and_no_completed_booking_claim(self):
        self.assertEqual(self.answer(5, 2), "Sara")
        self.assertEqual(self.answer(5, 3), "Friday at six thirty")
        self.assertEqual(self.answer(5, 4), "In Sara’s car")
        self.assertEqual(self.answer(5, 5), "No; a reservation is requested")
        self.assertIn("Altı yerine altı buçukta senin evinin önünde", self.text(5))
        self.assertIn("cuma altı buçukta", self.drafts[4]["turns"][-1]["text"])

    def test_aunt_is_maternal_and_visit_is_future(self):
        d = self.drafts[5]
        self.assertIn("خاله", d["title"]["fa"])
        self.assertNotIn("عمه", d["title"]["fa"])
        self.assertEqual(self.answer(6, 4), "Next weekend")
        self.assertEqual(self.answer(6, 5), "Mother’s sister; maternal aunt")
        self.assertIn("getireceğim", self.text(6))
        self.assertIn("sabırsızlıkla bekliyorum", self.text(6))

    def test_school_children_and_frequency_are_not_swapped(self):
        self.assertEqual(self.answer(7, 2), "Mina’s son")
        self.assertEqual(self.answer(7, 3), "Twice a week")
        self.assertEqual(self.answer(7, 4), "To be happy and trust her decisions")
        self.assertIn("Roya", self.gloss(7, 9, "ona"))
        self.assertIn("I try", self.gloss(7, 9, "çalışıyorum"))
        self.assertIn("that he is", self.gloss(7, 2, "olduğunu"))

    def test_garden_routine_precedes_current_remembering(self):
        self.assertEqual(self.answer(8, 2), "His grandfather")
        self.assertEqual(self.answer(8, 4), "When Hossein’s father was little")
        self.assertEqual(self.answer(8, 5), "A shared past routine")
        self.assertIn("dikmişti", self.text(8))
        self.assertTrue(self.answer(8, 6).startswith("No;"))

    def test_bana_means_to_me_not_stale_ask_me(self):
        for n, t in ((6, 6), (8, 5)):
            self.assertEqual(self.gloss(n, t, "bana"), "to me; for me")

    def test_brothers_schedule_failed_and_solution_is_proposed_only(self):
        self.assertEqual(self.drafts[8]["speakers"][0]["name"], "Amiri")
        self.assertIn("امیری", self.drafts[8]["title"]["fa"])
        self.assertEqual(self.answer(9, 3), "It was made but not followed")
        self.assertTrue(self.answer(9, 5).startswith("No;"))
        self.assertEqual(self.answer(9, 6), "Amiri’s, as the person being advised")
        self.assertIn("ikisinin de kabul edeceği", self.text(9))

    def test_apology_is_shared_and_disagreement_not_agreement(self):
        self.assertEqual(self.drafts[9]["speakers"][1]["name"], "Parisa")
        self.assertIn("پریسا", self.drafts[9]["title"]["fa"])
        self.assertEqual(self.answer(10, 2), "Both")
        self.assertEqual(self.answer(10, 6), "Disagreement")
        self.assertIn("kızmamalıydım", self.text(10))
        self.assertEqual(self.answer(10, 4), "Coffee at a cafe near the park")

    def test_strict_parent_inference_is_not_obligation_or_certain_motive(self):
        self.assertEqual(self.answer(11, 3), "The brother’s strengths and responsibilities")
        self.assertEqual(self.answer(11, 4), "Next weekend")
        self.assertTrue(self.answer(11, 5).startswith("No;"))
        self.assertEqual(self.answer(11, 6), "He must feel; an inference")
        for form in ("bazı ebeveynlerin", "yapıyordur", "gerekebilir", "açacağım"):
            self.assertIn(form, self.text(11))

    def test_c1_qualifiers_condition_and_incomplete_change(self):
        self.assertEqual(self.answer(12, 2), "Fifty years ago")
        self.assertIn("rejects that necessary inference", self.answer(12, 4))
        self.assertEqual(self.answer(12, 5), "People value one another")
        self.assertIn("not been completed everywhere", self.answer(12, 6))
        for form in ("mutlaka zayıfladığı anlamına gelmez", "değer verdiği sürece", "pek çok evde", "almaya başladı"):
            self.assertIn(form, self.text(12))
        self.assertEqual(self.gloss(12, 4, "ya"), "or (with da)")
        self.assertEqual(self.gloss(12, 16, "çok"), "many (with pek)")

    def test_studio_only_rejects_first_three_short_dialogues(self):
        for n, d in enumerate(self.drafts, 1):
            with self.subTest(n=n):
                if n <= 3:
                    with self.assertRaises(InvalidDraft):
                        validate(d, studio=True)
                else:
                    validate(d, studio=True)

    def test_translation_and_source_drift_are_rejected(self):
        for section in ("words", "grammar", "phrases"):
            d = self.draft()
            d["learning"][section][0]["example"]["translation"]["en"] = "Wrong example."
            with self.subTest(section=section), self.assertRaisesRegex(InvalidDraft, "translation differs"):
                validate(d)
        with self.assertRaisesRegex(InvalidDraft, "differs from source"):
            validate(self.draft(), "Hamid: Wrong text.")

    def test_no_placeholder_or_obsolete_source_error_disclaimers(self):
        for d in self.drafts:
            self.assertNotRegex(json.dumps(d, ensure_ascii=False), r"(?i)TODO|TBD|placeholder|faulty|malformed|incoherent|نامعیار|معیوب|خطای منبع")

    def test_known_source_errors_do_not_return(self):
        bad = [
            "picnic'te", "günüydi", "Ben tek bir kız kardeşim var", "aynı yaş.",
            "İlk okuldan beri tanışıyoruz", "doğum günüünüz", "ev balonlarla süsledi",
            "sıcak çağrısınız", "okuusta", "sanat deresi", "yoldaysınız",
            "ağaçlarla doluydı", "geçiriyordu mu", "o anılar her yere",
            "ikisi de kabul ettikleri", "kardeşler arası gerilimini",
            "bu küçük anlaşmaya", "şeyleri konuşmayı söz verelim",
            "baskı altında hissetmesi gerekir", "eğitim fikirine", "aşkından yapmaktadır",
            "ellinci yıllar öncesiyle", "Fikrime katılıyorum",
        ]
        for d in self.drafts:
            live = json.dumps(d, ensure_ascii=False)
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, live)

    def test_cli_requires_complete_chapter_and_reports_all_authored_turkish(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--language", "tr", "--category", "02", "--require-complete"]), 0)
        self.assertIn("12/12 drafts; 0 remaining; 0 errors", out.getvalue())
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--language", "tr"]), 0)
        authored = len(lesson_paths(TURKISH, "json"))
        total = len(lesson_paths(TURKISH, "txt"))
        self.assertIn(f"{authored}/{total} drafts; {total - authored} remaining; 0 errors", out.getvalue())
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(["--language", "tr", "--require-complete"]), 1)


if __name__ == "__main__":
    unittest.main()
