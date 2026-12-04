"""Turkish chapter 04: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "04 - خانه و اجاره"
TURN_COUNTS = [8, 8, 10, 10, 10, 12, 12, 12, 14, 14, 14, 16]
GENDERS = [
    ["woman", "man"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
    ["man", "woman"], ["man", "man"], ["man", "woman"], ["woman", "man"],
    ["man", "woman"], ["man", "woman"], ["man", "woman"], ["man", "woman"],
]
SOURCE_HASHES = {
    "01": "351f43f84bb834ed266fac232a4c7933d65a107faff8e48d10efec7eb07c13eb",
    "02": "27713da697b9b8d2aaf960dab271de869a2bcd9f901a5e6c82cd22efc9e4c944",
    "03": "4b8f17ccc71191f3b3c03568f63b983f63e182992e916f09a2cef2bb0f3bd17d",
    "04": "f0fe73a231525aa839ecc425ff5597ddf72345a909cc8d3c05510ccb84705eb6",
    "05": "7d369e56455c4e957a0b2ce67cecc83efab2a323fbfaa817cce8a6649b93c196",
    "06": "415629c1ac4148f97a2963a71082fb182a892c0bd2eae61e082cbab9ac46f7fd",
    "07": "1c8949684fd2ab8bfd275f9d8afb1209d0302858e43a7582d3064bef41664d05",
    "08": "362a623c3bc28ca6fd8e8e0eeada0be8a8298491c271a56b59c903302853b6d7",
    "09": "c8c4d1cdf1da634b4b82fd3f50f5ac0314f219d6a5f385a219cc5f34acc41628",
    "10": "8a5f5e8081c5b9dd807d7212161b64aa76e29ecd628b99aa738f394b182f2fe3",
    "11": "06bed8e8c330daacb33599a9a52a55766ed625226f83c3f0e490fcf6219d09ab",
    "12": "17927d737be09dacdb1f24e3d2182eb6293c18add0388b07a3a12e5a0587dbee"
}


class TurkishHousingAndRentTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t04-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 37}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("housing-and-rent", "tr", "tr-TR"))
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
        for key, vowel in (("sızıntı", "ɯ"), ("bütün", "y"), ("görünüyor", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("değişir", "sağlam", "doğru"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_home_has_two_bedrooms_not_only_two_spaces(self):
        self.assertEqual(self.answer(1, 2), "A small courtyard")
        self.assertEqual(self.answer(1, 3), "Two")
        self.assertEqual(self.answer(1, 4), "Affordable rent; a quiet, safe neighborhood")
        self.assertTrue(self.answer(1, 5).startswith("No;"))
        self.assertIn("ev küçük ama", self.text(1))

    def test_unit_floor_walk_and_parking_remain_distinct(self):
        self.assertEqual(self.answer(2, 2), "Apartment twelve, second floor")
        self.assertEqual(self.answer(2, 3), "About two minutes")
        self.assertEqual(self.answer(2, 4), "Behind the building")
        self.assertTrue(self.answer(2, 5).startswith("No;"))
        self.assertIn("آپارتمان ۱۲", self.drafts[1]["title"]["fa"])
        self.assertEqual(self.gloss(2, 6, "uygun"), "convenient")

    def test_viewing_distinguishes_renovation_views_and_excluded_utilities(self):
        self.assertEqual(self.answer(3, 2), "The kitchen")
        self.assertEqual(self.answer(3, 3), "Separately from rent")
        self.assertEqual(self.answer(3, 4), "A quiet side street and the park")
        self.assertTrue(self.answer(3, 5).startswith("No;"))
        self.assertIn("geçen yıl yenilendi", self.text(3))
        self.assertIn("kiralamayı düşünüyorum", self.text(3))
        self.assertEqual(self.gloss(3, 2, "geniş"), "spacious")

    def test_sofa_capacity_material_and_cleaning_are_not_universal_guarantees(self):
        self.assertEqual(self.answer(4, 2), "Three seats")
        self.assertIn("removable cover", self.answer(4, 3))
        self.assertEqual(self.answer(4, 4), "Near the market")
        self.assertTrue(self.answer(4, 5).startswith("No;"))
        self.assertEqual(self.gloss(4, 7, "seven"), "who likes")
        self.assertEqual(self.gloss(4, 10, "pazarın"), "of the market")
        self.assertIn("kumaşa bağlıdır", self.text(4))
        self.assertIn("kumaştan yapılmış bir kanepe", self.text(4))

    def test_dripping_tap_has_tentative_diagnosis_not_diy_instruction(self):
        self.assertEqual(self.answer(5, 2), "All the time, not only during use")
        self.assertEqual(self.answer(5, 3), "The second-floor neighbor")
        self.assertEqual(self.answer(5, 4), "Tomorrow morning")
        self.assertEqual(self.answer(5, 5), "As a tentative diagnosis; it has not been checked yet")
        for fragment in ("kontrol ettirdiniz mi", "Henüz değil", "gibi görünüyor", "tesisatçı çağırmalısınız"):
            self.assertIn(fragment, self.text(5))
        self.assertNotIn("anahtarla", self.text(5))
        self.assertIn("bothers", self.gloss(5, 3, "ediyor"))

    def test_rent_negotiation_has_distinct_history_percentage_and_future_term(self):
        self.assertEqual(self.answer(6, 2), "Three years")
        self.assertEqual(self.answer(6, 3), "Five percent")
        self.assertEqual(self.answer(6, 4), "A two-year contract")
        self.assertTrue(self.answer(6, 5).startswith("No;"))
        self.assertIn("not a legal cap", self.answer(6, 6))
        self.assertIn("İki yıllık bir sözleşme yaparsak", self.text(6))
        self.assertIn("gelecek hafta imzalayabiliriz", self.text(6))

    def test_plumber_quote_and_scope_are_not_a_completed_repair(self):
        self.assertEqual(self.answer(7, 2), "Only the washer; the pipe itself is sound")
        self.assertEqual(self.answer(7, 3), "A description of the pipe under the sink and a photo")
        self.assertEqual(self.answer(7, 4), "Fixed, with the included work clarified in writing")
        self.assertTrue(self.answer(7, 5).startswith("No;"))
        self.assertTrue(self.answer(7, 6).startswith("No;"))
        self.assertIn("Tesisatçı yarın geliyor", self.text(7))
        self.assertIn("Umarım iş düzgün yapılır", self.text(7))
        self.assertEqual(self.gloss(7, 5, "sağlam"), "sound; intact")

    def test_neighbor_complaint_is_conditional_and_not_a_guaranteed_solution(self):
        self.assertEqual(self.answer(8, 2), "Twice")
        self.assertEqual(self.answer(8, 3), "Polite, calm, and specific")
        self.assertEqual(self.answer(8, 4), "Speak to the building manager")
        self.assertTrue(self.answer(8, 5).startswith("No;"))
        self.assertEqual(self.answer(8, 6), "Behavior and rules, not the person")
        for fragment in ("bazen", "karşılanabilir", "Gürültü sürerse", "sonuç garanti değil"):
            self.assertIn(fragment, self.text(8))
        self.assertIn("bugün yazıp", self.text(8))

    def test_entry_clause_is_an_example_with_two_alternatives_not_universal_law(self):
        self.assertEqual(self.answer(9, 2), "Twenty-four hours")
        self.assertEqual(self.answer(9, 3), "When the tenant is home or with prior written permission")
        self.assertEqual(self.answer(9, 4), "To be home for every visit")
        self.assertTrue(self.answer(9, 5).startswith("No;"))
        self.assertTrue(self.answer(9, 6).startswith("No;"))
        for fragment in ("Bu metne göre", "ya siz evdeyken ya da", "yerel kuralları", "örnek metindeki", "uygulamamak gerekir"):
            self.assertIn(fragment, self.text(9))
        self.assertIn("landlord", self.gloss(9, 3, "sahibinin"))

    def test_tenant_request_is_stricter_and_written_confirmation_still_future(self):
        self.assertIn("her ziyarette evde olmak istiyorum", self.text(9))
        self.assertIn("kabul edileceğini varsaymayın", self.text(9))
        self.assertIn("onayını isteyeceğim", self.text(9))
        self.assertNotIn("geri çeviremez", self.text(9))

    def test_deposit_period_begins_at_move_out_and_is_contractual(self):
        self.assertEqual(self.answer(10, 2), "One month after moving out")
        self.assertIn("çıktıktan sonra bir ay içinde", self.text(10))
        self.assertIn("altı hafta oldu", self.text(10))
        self.assertIn("Sözleşmedeki süre geçmiş görünüyor", self.text(10))
        self.assertEqual(self.answer(10, 3), "Contract date, deposit amount, and contractual return period")

    def test_posting_delivery_and_repayment_are_not_conflated(self):
        self.assertEqual(self.answer(10, 4), "Delivery of the letter")
        self.assertTrue(self.answer(10, 5).startswith("No;"))
        self.assertIn("not automatic proof", self.answer(10, 6))
        for fragment in ("iadeli taahhütlü", "Teslim edildikten sonra", "yerel usulleri", "kopyasını saklayın"):
            self.assertIn(fragment, self.text(10))
        self.assertIn("yerel kurallara bağlıdır", self.text(10))
        self.assertIn("garanti değil", self.text(10))

    def test_move_keeps_and_donates_different_items(self):
        self.assertEqual(self.answer(11, 2), "Keeps books and essentials; donates old clothes")
        self.assertEqual(self.answer(11, 3), "By room, with a contents list")
        self.assertEqual(self.answer(11, 4), "Saturday morning with two helpers")
        self.assertEqual(self.gloss(11, 5, "kitapları"), "the books (object)")
        self.assertEqual(self.gloss(11, 9, "yardımcı"), "helper")
        self.assertEqual(self.gloss(11, 5, "tutuyorum"), "I am keeping")

    def test_housewarming_invitation_not_exact_party_date_is_next_week(self):
        self.assertEqual(self.answer(11, 5), "The invitation; the exact party date is unstated")
        self.assertTrue(self.answer(11, 6).startswith("No;"))
        self.assertIn("gelecek hafta sizi yeni ev kutlamasına davet edeceğim", self.text(11))
        self.assertIn("neredeyse hazırsınız", self.text(11))
        self.assertIn("Neleri tutacağınıza ve neleri vereceğinize", self.text(11))

    def test_mortgage_figures_are_scoped_examples_not_real_world_promises(self):
        self.assertEqual(self.answer(12, 2), "Terms of an example offer, not a universal rule")
        for fragment in ("bankaya ve ülkeye göre değişir", "Örnek bir teklifte", "yüzde on ile yirmi arası", "yirmi yıl vade olabilir", "evrensel bir kural değil"):
            self.assertIn(fragment, self.text(12))
        self.assertEqual(self.answer(12, 3), "Against the offer and budget; inclusion varies")
        self.assertEqual(self.answer(12, 4), "In the contract")

    def test_mortgage_rate_type_approval_and_spending_advice_are_qualified(self):
        self.assertTrue(self.answer(12, 5).startswith("No;"))
        self.assertEqual(self.answer(12, 6), "Consult the bank")
        for fragment in ("Sabit ve değişken faizli krediler", "değerlendirmeyi etkileyebilir", "kesin kredi onayı değildir", "toplam maliyeti"):
            self.assertIn(fragment, self.text(12))
        self.assertIn("my paying", self.gloss(12, 5, "ödemem"))
        self.assertEqual(self.gloss(12, 9, "ödemem"), "my payment")
        self.assertEqual(self.gloss(12, 14, "yardımcı"), "helpful")

    def test_no_known_bad_forms_or_untranslated_placeholders(self):
        bad = [
            "buzdolap var", "içeriki", "elektrikleri içerirmi", "aldıracağımı",
            "iyi kaliteli birini", "Tüm zaman", "çağrımalısınız", "Lütfen yapsın",
            "Beş yüzde", "imzalayalımsa", "kiracı olarak taşımaktan",
            "bekleiyorsunuz", "Bellenmiş", "kapısıın", "koyarum",
            "iade etmeiyor", "ikaret ederse", "teslim kayıtlığı", "hampir",
            "taşıma töreni", "hazırlamalı olduğum", "sigorta ve verileri", "ek mitir",
            "hiç bir şey", "Onla bunun", "yasa doğrultusunda",
        ]
        for d in self.drafts:
            live = json.dumps(d, ensure_ascii=False)
            self.assertNotIn("recommendation", " ".join(t["text"] for t in d["turns"]))
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, live)
            self.assertNotRegex(live, r"(?i)TODO|TBD|placeholder|faulty|malformed|incoherent|نامعیار|معیوب|خطای منبع")

    def test_studio_only_rejects_first_two_short_dialogues(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 2:
                with self.assertRaises(InvalidDraft):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_source_translation_coverage_and_evidence_mutations_are_rejected(self):
        with self.assertRaisesRegex(InvalidDraft, "differs from source"):
            validate(self.draft(), "Leila: Wrong text.")
        for section in ("words", "grammar", "phrases"):
            d = self.draft()
            d["learning"][section][0]["example"]["translation"]["en"] = "Wrong translation."
            with self.assertRaisesRegex(InvalidDraft, "translation differs"):
                validate(d)
        d = self.draft()
        d["learning"]["words"].pop(0)
        with self.assertRaisesRegex(InvalidDraft, "uncovered words"):
            validate(d)
        d = self.draft()
        d["learning"]["questions"][0]["evidenceTurnIds"] = ["t99"]
        with self.assertRaisesRegex(InvalidDraft, "unknown evidence"):
            validate(d)

    def test_cli_chapter_completeness_is_separate_from_remaining_chapters(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--language", "tr", "--category", "04", "--require-complete"]), 0)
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
