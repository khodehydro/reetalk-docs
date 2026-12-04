"""Turkish chapter 05: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "05 - غذا و رستوران"
TURN_COUNTS = [8, 8, 9, 10, 10, 10, 12, 13, 12, 14, 14, 16]
GENDERS = [
    ["man", "woman"], ["man", "man"], ["woman", "man"], ["man", "man"],
    ["woman", "man"], ["man", "woman"], ["woman", "woman"], ["man", "man"],
    ["man", "woman"], ["woman", "man"], ["woman", "man"], ["man", "woman"],
]
SOURCE_HASHES = {
    "01": "f69b0a76e1bcfd192d07e8f33ecea9f2d62b7aa8bca2fad4e510e5bd97aaff98",
    "02": "e48fbb8f846e440a357636371d008344ab109b09c5315276cff3a5758bce3bea",
    "03": "a321a08acc62c187781fba5085b2ae3b80b5478f026ff2bd14db3f71ddc56ed1",
    "04": "0212907384c3fc9412bbd7cf06eb2066ac68ad07c3a296625549331d7846e935",
    "05": "06a0ed4b62e11009c4d8d5a35cee8d1d84ba3cf685c585668754ea893e2c7171",
    "06": "3dc9d8e82324158457c559dff3fa7500dbb2f22c2676af3edba0a2832a8d5b7e",
    "07": "24c945534d84e3260284d64b97e71cf18c7ebac8d462563b3ea5e5122f7ed68f",
    "08": "4ba56c46b8c69d1838ad8613674e29f243a4a2fe03f723e636e78677587d03f9",
    "09": "6137638f701259f788620315a0b3ba07e53bb467043e0081bd3e65efa839cd49",
    "10": "8b6d5821e6508b733d3369bfd8260d56888109d77f6823e78e8ff1e8cc8f5d1f",
    "11": "6ac0a8d3766265fef384e99365bf75edd4f71c8dc8e0e790f634f909fe3b93f5",
    "12": "18058f7dcea70cabd454802e701f4ba66d21815427dba504b83d14445913eba8"
}


class TurkishFoodAndRestaurantsTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t05-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 49}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("food-and-restaurants", "tr", "tr-TR"))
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
        for key, vowel in (("kızartma", "ɯ"), ("sütlü", "y"), ("görünüyor", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("soğuk", "doğru", "yemeği"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_coffee_milk_sugar_and_bill_are_distinct_requests(self):
        self.assertEqual(self.answer(1, 2), "With milk and no sugar")
        self.assertEqual(self.answer(1, 3), "Hot")
        self.assertEqual(self.answer(1, 4), "Within about ten minutes")
        self.assertTrue(self.answer(1, 5).startswith("No;"))
        self.assertIn("birazdan hazır olur", self.text(1))
        self.assertIn("hesabı da kahveyle birlikte", self.text(1))
        self.assertIn("kahveyi ve hesabı birlikte getiririm", self.text(1))
        self.assertEqual(self.gloss(1, 2, "fincan"), "cup")

    def test_lunch_components_freshness_and_wait_are_source_backed(self):
        self.assertEqual(self.answer(2, 1), "A light, simple lunch")
        self.assertEqual(self.answer(2, 2), "Grilled chicken, rice, and salad")
        self.assertEqual(self.answer(2, 3), "Every morning with fresh vegetables")
        self.assertEqual(self.answer(2, 4), "Within about fifteen minutes")
        self.assertEqual(self.gloss(2, 1, "hafif"), "light (of a meal)")

    def test_lunch_drink_is_lemon_water_served_with_meal(self):
        self.assertEqual(self.answer(2, 5), "Water with lemon, with the meal")
        self.assertIn("bir bardak limonlu su", self.text(2))
        self.assertIn("suyu da yemekle birlikte getirir misiniz", self.text(2))
        self.assertEqual(self.drafts[1]["turns"][7]["translation"]["en"], "Certainly; enjoy your meal.")

    def test_bill_has_sandwich_not_chair_or_invented_unit_prices(self):
        self.assertEqual(self.answer(3, 2), "Two teas and one sandwich")
        self.assertEqual(self.answer(3, 3), "One glass per person")
        self.assertIn("iki çay ve bir sandviç", self.text(3))
        self.assertNotIn("sandalye", self.text(3))
        self.assertNotRegex(self.text(3), r"avro|lira|birim")
        self.assertEqual(self.gloss(3, 2, "sandviç"), "sandwich")

    def test_service_inclusion_is_limited_to_this_bill(self):
        self.assertEqual(self.answer(3, 4), "Included; no separate service payment is needed")
        self.assertIn("ayrıca servis ücreti ödemenize gerek yok", self.text(3))
        self.assertIn("Servis ücreti bu tutara dahil mi", self.text(3))
        text = json.dumps(self.drafts[2]["learning"]["grammar"], ensure_ascii=False)
        self.assertIn("not prohibition", text)
        self.assertIn("not a free", json.dumps(self.drafts[7], ensure_ascii=False))

    def test_card_payment_is_complete_with_receipt_but_no_pin_disclosed(self):
        self.assertEqual(self.answer(3, 5), "Completed payment and receipt collected")
        self.assertIn("kartla ödeyebilir miyim", self.text(3))
        self.assertIn("kartınızı takıp şifrenizi girin", self.text(3))
        self.assertIn("fişi de aldım", self.text(3))
        self.assertEqual(self.gloss(3, 9, "tamam"), "complete")
        self.assertEqual(self.gloss(3, 8, "şifrenizi"), "your PIN (object)")
        self.assertNotRegex(self.text(3), r"\d{4,}")

    def test_group_has_no_reservation_but_window_table_available(self):
        self.assertEqual(self.answer(4, 1), "A table for four")
        self.assertEqual(self.answer(4, 2), "No")
        self.assertEqual(self.answer(4, 3), "By the window")
        self.assertEqual(self.answer(4, 4), "Everyone in the group")
        self.assertEqual(self.gloss(4, 4, "uygun"), "suitable")
        self.assertIn("four people", json.dumps(self.drafts[3]["learning"]["grammar"]))

    def test_group_follows_waiter_and_orders_only_after_reading(self):
        self.assertEqual(self.answer(4, 5), "To take the order after the menu is reviewed")
        self.assertIn("beni takip edin", self.text(4))
        self.assertNotIn("bana takip", self.text(4))
        self.assertIn("Menüyü inceledikten sonra sipariş vereceğiz", self.text(4))
        self.assertEqual(self.gloss(4, 8, "edin"), "do; with takip: follow")
        self.assertEqual(self.gloss(4, 10, "almaya"), "to take (purpose)")

    def test_ingredients_and_accompaniments_are_not_confused(self):
        self.assertEqual(self.answer(5, 2), "Rice, lentils, and fried onions")
        self.assertEqual(self.answer(5, 4), "Plain yogurt, fresh vegetables, and some bread")
        self.assertEqual(self.gloss(5, 1, "içinde"), "in it (the dish)")
        self.assertEqual(self.gloss(5, 2, "mercimek"), "lentils")

    def test_mild_not_light_and_little_seasoning_not_none(self):
        self.assertEqual(self.answer(5, 3), "Mild, lightly seasoned, with no added chili")
        for turn in (3, 4):
            self.assertEqual(self.gloss(5, turn, "hafif"), "mild (of flavor)")
        self.assertIn("az baharat kullanıyoruz", self.text(5))
        self.assertIn("acı biber eklemiyoruz", self.text(5))
        self.assertEqual(self.gloss(5, 5, "geliyor"), "comes; is served with it")

    def test_popularity_and_choice_are_not_completed_tasting(self):
        self.assertTrue(self.answer(5, 5).startswith("No;"))
        self.assertIn("En çok sipariş edilen yemeklerimizden biri", self.text(5))
        self.assertIn("bunu alayım", self.text(5))
        self.assertNotIn("sağlıklı", self.text(5))

    def test_pizza_type_size_drink_and_pickup(self):
        self.assertEqual(self.answer(6, 1), "Takeaway collected in person")
        self.assertEqual(self.answer(6, 2), "A large pepperoni with extra cheese if possible")
        self.assertEqual(self.answer(6, 3), "A bottle of water")
        self.assertIn("siparişi almak için geri geleceğim", self.text(6))
        self.assertIn("mümkünse ekstra peynirli", self.text(6))

    def test_pizza_price_is_fictional_total_and_wait_is_approximate(self):
        self.assertEqual(self.answer(6, 4), "Fifteen euros and about twenty minutes")
        self.assertIn("Toplam on beş avro", self.text(6))
        self.assertIn("yaklaşık yirmi dakika", self.text(6))
        self.assertEqual(self.gloss(6, 7, "tutuyor"), "comes to (a price)")
        self.assertEqual(self.answer(6, 5), "The customer’s name for the order")
        self.assertEqual(self.drafts[5]["turns"][-1]["speakerId"], "server")

    def test_allergy_is_consistently_almond_not_wheat_or_undefined_nuts(self):
        self.assertEqual(self.answer(7, 1), "An almond allergy and cross-contact during preparation")
        self.assertIn("Badem alerjim var", self.text(7))
        self.assertNotRegex(self.text(7), r"[Bb]uğday|nutuk|kuruyemiş")
        self.assertEqual(self.gloss(7, 1, "alerjim"), "my allergy; with var: I have an allergy")
        self.assertEqual(self.drafts[6]["title"]["en"], "Nigar’s Almond Allergy")

    def test_recipe_check_does_not_claim_absence_of_cross_contact(self):
        self.assertEqual(self.answer(7, 2), "Almonds are not listed, but contact risk still needs checking")
        self.assertIn("Tarifi kontrol ettim", self.text(7))
        self.assertIn("ama temas riskini de sormalıyım", self.text(7))
        self.assertEqual(self.gloss(7, 4, "tarifi"), "the recipe (object)")
        self.assertEqual(self.gloss(7, 4, "ettim"), "I did; with kontrol: I checked")
        self.assertIn("allergen", self.gloss(7, 5, "bulaşma"))

    def test_shared_oil_and_utensil_limit_are_explicit(self):
        self.assertEqual(self.answer(7, 3), "The oil is shared")
        self.assertTrue(self.answer(7, 5).startswith("No;"))
        self.assertIn("ortak yağ kullanıldığını söyledi", self.text(7))
        self.assertIn("ayrı gereçler de tek başına güvence değil", self.text(7))
        self.assertIn("yağ ve mutfak gereçlerini de soracağım", self.text(7))

    def test_uncertain_safety_leads_to_declining_not_eating_or_substitute_guarantee(self):
        self.assertEqual(self.answer(7, 4), "Not to order this dish and to eat elsewhere")
        self.assertEqual(self.answer(7, 6), "It cannot be ruled out for this dish")
        self.assertIn("bu yemeği sipariş etmeyeceğim", self.text(7))
        self.assertIn("başka bir yerde yemeyi tercih edeceğim", self.text(7))
        self.assertEqual(self.gloss(7, 10, "dışlayamıyoruz"), "we cannot rule out")
        self.assertEqual(self.gloss(7, 11, "edeceğim"), "I will do; with tercih: I will prefer")
        self.assertNotIn("hiçbir endişe", self.text(7))

    def test_wrong_dish_order_and_other_orders_remain_distinct(self):
        self.assertEqual(self.answer(8, 2), "Grilled fish and rice")
        self.assertEqual(self.answer(8, 3), "About ten minutes; the others are ready and unaffected")
        self.assertIn("bu ise kızartma", self.text(8))
        self.assertIn("Kaba olmak istemem", self.text(8))
        self.assertTrue(self.answer(8, 6).startswith("No;"))

    def test_wrong_dish_not_charged_does_not_make_order_free(self):
        self.assertEqual(self.answer(8, 4), "Only the ordered dish, not the wrong one")
        self.assertIn("Yanlış gelen yemeği hesaba eklemeyeceğiz", self.text(8))
        self.assertIn("yalnızca sipariş ettiğiniz yemek için ödeme yapacaksınız", self.text(8))

    def test_wrong_dish_remedy_still_in_progress_at_end(self):
        self.assertTrue(self.answer(8, 5).startswith("No;"))
        self.assertIn("doğru yemeği hazırlıyoruz", self.text(8))
        self.assertIn("doğru yemeği bekleyeceğim", self.text(8))
        self.assertEqual(self.gloss(8, 12, "hazırlıyoruz"), "we are preparing")
        self.assertIn("caused", self.gloss(8, 12, "verdiğimiz"))

    def test_restaurant_suggestion_hearsay_and_fallback(self):
        self.assertEqual(self.answer(9, 1), "The new Iranian restaurant on the main street")
        self.assertEqual(self.answer(9, 2), "Mid-range prices and reportedly large portions")
        self.assertTrue(self.answer(9, 6).startswith("No;"))
        for fragment in ("büyükmüş", "doluyormuş", "Beğenmezsek bir dahaki sefere", "İtalyan restoranını"):
            self.assertIn(fragment, self.text(9))

    def test_booking_readiness_and_drive_times_are_not_conflated(self):
        self.assertEqual(self.answer(9, 3), "Seven")
        self.assertEqual(self.answer(9, 4), "Together from here; a ten-minute drive")
        self.assertTrue(self.answer(9, 5).startswith("No;"))
        self.assertIn("altı buçukta hazır olurum", self.text(9))
        self.assertIn("saat yedi için arayıp masa ayırtayım", self.text(9))
        self.assertEqual(self.gloss(9, 7, "saat"), "o’clock (with the time)")
        self.assertNotIn("altı kırk", self.text(9))

    def test_steak_cooking_and_value_are_personal_not_universal(self):
        self.assertEqual(self.answer(10, 1), "Last night’s steak dinner")
        self.assertEqual(self.answer(10, 2), "It matched Arman’s preference; exact doneness is unstated")
        self.assertEqual(self.answer(10, 3), "Rice and grilled vegetables")
        self.assertEqual(self.answer(10, 4), "Reasonable for the quality received")
        self.assertIn("istediğim gibi pişmişti", self.text(10))
        self.assertIn("bu kalite için makul derdim", self.text(10))
        self.assertNotIn("tam piş", self.text(10))

    def test_steak_service_dessert_agreement_and_possible_return(self):
        self.assertTrue(self.answer(10, 5).startswith("No;"))
        self.assertEqual(self.answer(10, 6), "Attentive without bothering them")
        for fragment in ("ev yapımı dondurma", "belki gelecek ay", "Size katılıyorum"):
            self.assertIn(fragment, self.text(10))
        self.assertNotIn("Fikrime katılıyorum", self.text(10))
        self.assertEqual(self.gloss(10, 9, "yine"), "again")
        self.assertEqual(self.gloss(10, 12, "yer"), "place; restaurant (here)")

    def test_engagement_menu_is_draft_for_approximately_fifty_with_variety(self):
        self.assertEqual(self.answer(11, 1), "A draft being discussed before finalizing")
        self.assertEqual(self.answer(11, 2), "About fifty")
        self.assertEqual(self.answer(11, 3), "Meat and vegetarian options")
        for fragment in ("yahni", "vejetaryen bir seçenek", "Bu taslağı restorana", "menüyü kesinleştirmeden önce"):
            self.assertIn(fragment, self.text(11))

    def test_engagement_dietary_labels_and_contact_risks_checked_separately(self):
        self.assertEqual(self.answer(11, 4), "Dietary needs and allergies")
        self.assertTrue(self.answer(11, 5).startswith("No;"))
        self.assertIn("temas riskini de mutfakla ayrıca görüşelim", self.text(11))
        self.assertEqual(self.gloss(11, 4, "yemekleri"), "the dishes (object)")
        self.assertEqual(self.gloss(11, 12, "yemekleri"), "the dishes (object)")

    def test_engagement_drinks_vocabulary_and_optional_alcohol(self):
        self.assertEqual(self.answer(11, 6), "For consideration based on guest preferences and venue rules")
        self.assertIn("mekânın kurallarına göre değerlendirelim", self.text(11))
        self.assertEqual(self.gloss(11, 8, "tatlı"), "dessert")
        self.assertEqual(self.gloss(11, 8, "pasta"), "cake")
        self.assertEqual(self.gloss(11, 8, "başlangıç"), "starter")
        self.assertEqual(self.gloss(11, 10, "suyu"), "juice (compound form with meyve)")
        self.assertEqual(self.gloss(11, 9, "yer"), "room; with vermek: allow for")

    def test_chef_feedback_fish_and_sauce_have_separate_sourcing_times(self):
        self.assertEqual(self.answer(12, 2), "Grilled fish")
        self.assertEqual(self.answer(12, 3), "Fish each morning at the harbor; sauce fresh each evening")
        self.assertEqual(self.answer(12, 4), "The kitchen’s own recipe")
        self.assertIn("ben buranın şefiyim", self.text(12))
        self.assertEqual(self.drafts[11]["speakers"][0]["name"], "Dr. Ahmadi")
        self.assertEqual(self.gloss(12, 7, "tarifimiz"), "our recipe")

    def test_praise_and_return_are_future_intentions_not_confirmed_reservation(self):
        self.assertEqual(self.answer(12, 5), "The chef says he will pass it on")
        self.assertTrue(self.answer(12, 6).startswith("No;"))
        self.assertIn("sözlerinizi ekibe ileteceğim", self.text(12))
        self.assertIn("başka bir akşam yine gelmek isteriz", self.text(12))
        self.assertIn("Sizi yeniden ağırlamaktan memnuniyet duyarız", self.text(12))

    def test_no_known_bad_forms_or_editorial_placeholders_in_live_teaching(self):
        bad = [
            "Sabahınız hayırlı", "Faturanızı", "sandalye", "mercie", "yan ürün",
            "her yutağının", "Buğday alerjisi", "bademi kaçınıyorum", "mutfkla",
            "nutuk", "seri dikkat", "hiçbir endişe yokken", "Kabadağı",
            "bekleiyorsunuz", "Memnumum", "çözdiğiniz", "Genel cadde", "hızla dolur",
            "Hakkını şuur", "Fikrime katılıyorum", "biftegin", "stew", "vejeteryan",
            "kendi reçemizdir", "önünde daha önce", "ekibinize çok", "Biz için",
        ]
        for d in self.drafts:
            tr = " ".join(t["text"] for t in d["turns"])
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, tr)
            live = json.dumps(d, ensure_ascii=False)
            self.assertNotRegex(live, r"(?i)TODO|TBD|placeholder|faulty|malformed|incoherent|نامعیار|معیوب|خطای منبع|old wording|untranslated loan")

    def test_studio_only_rejects_first_three_short_dialogues(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 3:
                with self.assertRaises(InvalidDraft):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_source_translation_coverage_and_evidence_mutations_are_rejected(self):
        with self.assertRaisesRegex(InvalidDraft, "differs from source"):
            validate(self.draft(), "Waiter: Wrong text.")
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
            self.assertEqual(main(["--language", "tr", "--category", "05", "--require-complete"]), 0)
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
