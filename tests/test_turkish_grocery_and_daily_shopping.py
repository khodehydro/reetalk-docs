"""Turkish chapter 06: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "06 - خرید روزانه و سوپرمارکت"
TURN_COUNTS = [8, 10, 10, 10, 10, 10, 10, 10, 12, 12, 15, 16]
GENDERS = [
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
    ["man", "woman"], ["woman", "man"], ["man", "woman"], ["woman", "man"],
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
]
SOURCE_HASHES = {
    "01": "366a34608bb1c96a0dd64493c0a8598a424819ce9d9a364578db873291c28c20",
    "02": "e32e04f044db4c9515e3d9c32ff0bee8df215c54ddc0a7d66d31415ae615cbd2",
    "03": "38fd22e5c1eb0d65ac808e2ed1689ddf1b08fde8e0cfb0f5888250b3c7f05f93",
    "04": "6dafd803521b2d104593d721e941387fb61f08e30eae895694e117dfd0184335",
    "05": "58b43d5d3f08309d717c8332125ed1aac9802ea29b1feb02a175b6d11b399bdc",
    "06": "4e0edfd43793c530f989d53c871f6e1d5ee34af8e51398139048a386000d1510",
    "07": "1e7dde531147c8ef688b8d6c089114068bfca8394c4f0769ae7f2b0d6ae4bddb",
    "08": "c6af3371c3ed8ff70edc62606a08de4ba710c1e6246713772c424c92dc6526c2",
    "09": "f49a7f2bf2a6ea2108e185e4dd17fea9eb4ac7a8be8b156ddf402049a368344e",
    "10": "8e13f0cd625590e33278f3635b5b7d982c970d14657eb541349fe9227d78d74e",
    "11": "8048a6a1b0b4a8ca70f8012eaf79176c70482e82fc6065ee860a0c4bbab910c5",
    "12": "d1934aca9d35ffeb4a7c0e8cd90a37c49be020f6912e233e3e61e1fd86cf7f15"
}


class TurkishGroceryAndDailyShoppingTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t06-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 61}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("grocery-and-daily-shopping", "tr", "tr-TR"))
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
        for key, vowel in (("kıyma", "ɯ"), ("süt", "y"), ("görünüyor", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("soğukta", "doğru", "olduğunu"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_apples_weight_unit_price_and_total(self):
        self.assertEqual(self.answer(1, 1), "One kilo of apples")
        self.assertEqual(self.answer(1, 2), "Both are three euros")
        self.assertEqual(self.answer(1, 3), "From the orchard today")
        self.assertEqual(self.answer(1, 4), "Yes")
        self.assertTrue(self.answer(1, 5).startswith("No;"))
        self.assertIn("Kilosu üç avro", self.text(1))
        self.assertIn("toplam üç avro", self.text(1))
        self.assertNotIn("Kilosı", self.text(1))

    def test_milk_locations_and_unopened_qualification(self):
        self.assertEqual(self.answer(2, 2), "On the left of the cooler at the aisle end")
        self.assertEqual(self.answer(2, 3), "Unopened UHT milk")
        self.assertIn("açılmamış UHT süt ise karşı rafta", self.text(2))
        self.assertEqual(self.gloss(2, 2, "sonunda"), "at the end of")
        self.assertEqual(self.gloss(2, 1, "sütü"), "the milk (object)")
        self.assertEqual(self.gloss(2, 3, "uht"), "UHT; ultra-high-temperature processed")

    def test_milk_recommendation_price_storage_and_future_collection(self):
        self.assertEqual(self.answer(2, 4), "Pasteurized milk in a glass bottle, two euros")
        self.assertEqual(self.answer(2, 5), "Storage instructions")
        self.assertIn("saklama talimatına da bakın", self.text(2))
        self.assertIn("şimdi bir tane alacağım", self.text(2))
        self.assertNotIn("taze süt de var mı, paketli", self.text(2))

    def test_ask_is_an_imperative_not_the_noun_problem(self):
        self.assertEqual(self.gloss(2, 10, "sorun"), "ask (polite imperative)")
        self.assertEqual(self.gloss(3, 10, "sorun"), "problem")
        self.assertIn("yardım gerekirse bana sorun", self.text(2))
        self.assertIn("is ask, not the noun problem", json.dumps(self.drafts[1], ensure_ascii=False))

    def test_checkout_item_counts_discount_and_payment_choice(self):
        self.assertEqual(self.answer(3, 2), "Eight items, two discounted")
        self.assertEqual(self.answer(3, 3), "Twelve euros")
        self.assertEqual(self.answer(3, 4), "Card")
        self.assertIn("isterseniz nakit de ödeyebilirsiniz", self.text(3))
        self.assertIn("indirimden sonra toplam", self.text(3))
        self.assertEqual(self.gloss(3, 3, "ikisi"), "two of them")
        self.assertEqual(self.gloss(3, 4, "uygulandı"), "has been applied")

    def test_checkout_receipt_follows_payment_not_premature_handover(self):
        self.assertTrue(self.answer(3, 5).startswith("No;"))
        self.assertIn("ödeme tamamlanınca fişinizi vereceğim", self.text(3))
        self.assertIn("Ödeme tamam, fişi de aldım", self.text(3))
        self.assertEqual(self.gloss(3, 9, "tamam"), "complete")
        self.assertIn("beklettiğim için özür dilerim", self.text(3))

    def test_bread_type_prices_quantity_and_sum(self):
        self.assertEqual(self.answer(4, 1), "Two warm loaves")
        self.assertEqual(self.answer(4, 2), "One euro and one euro fifty")
        self.assertEqual(self.answer(4, 3), "Two euros")
        self.assertIn("Sıcak ekmekten iki tane", self.text(4))
        self.assertIn("kâğıda sarayım", self.text(4))
        self.assertEqual(self.gloss(4, 2, "fırından"), "from the oven")
        self.assertEqual(self.gloss(8, 7, "fırından"), "from the bakery")

    def test_baking_start_and_possible_future_visits_not_confirmed_reservation(self):
        self.assertEqual(self.answer(4, 4), "Four in the morning")
        self.assertTrue(self.answer(4, 5).startswith("No;"))
        self.assertIn("sabah dörtte başlıyoruz", self.text(4))
        self.assertIn("uğramaya çalışacağım", self.text(4))
        self.assertIn("isterseniz önceden arayıp", self.text(4))

    def test_meat_half_kilo_fine_grind_and_tonight_meatballs(self):
        self.assertEqual(self.answer(5, 1), "Half a kilo of finely minced meat")
        self.assertEqual(self.answer(5, 2), "Making meatballs")
        self.assertIn("ince mi, iri mi çekelim", self.text(5))
        self.assertEqual(self.gloss(5, 4, "çekilmiş"), "minced (of meat)")
        self.assertIn("bu akşam köfte yapacağım", self.text(5))
        self.assertNotRegex(self.text(5), r"dana|kuzu|kofta")

    def test_parsley_and_onions_prices_do_not_become_per_kilo_meat_price(self):
        self.assertEqual(self.answer(5, 3), "A bunch of parsley and two onions")
        self.assertEqual(self.answer(5, 4), "Four, one, and five euros")
        self.assertIn("Varsa bir demet maydanoz ve iki soğan", self.text(5))
        self.assertEqual(self.gloss(5, 5, "demet"), "bunch (of herbs)")
        self.assertIn("four euros", self.drafts[4]["turns"][7]["translation"]["en"])

    def test_freshness_does_not_replace_safe_storage_and_cooking(self):
        self.assertEqual(self.answer(5, 5), "Proper chilled storage and following safe cooking instructions")
        self.assertIn("eti uygun şekilde soğukta saklayın", self.text(5))
        self.assertIn("güvenli pişirme talimatlarına uyun", self.text(5))
        self.assertNotIn("bugün kullanın", self.text(5))
        self.assertEqual(self.gloss(5, 10, "uygun"), "proper (with şekilde: properly)")

    def test_bag_policy_is_store_specific_and_large_is_free_too(self):
        self.assertEqual(self.answer(6, 1), "A large cloth bag")
        self.assertEqual(self.answer(6, 2), "Cloth free; plastic chargeable")
        self.assertIn("bu mağazada bez çantalar ücretsiz", self.text(6))
        self.assertIn("plastik poşetler ücretli", self.text(6))
        self.assertIn("büyük boy burada, bu da ücretsiz", self.text(6))

    def test_large_bag_reason_reuse_and_conditional_help(self):
        self.assertEqual(self.answer(6, 3), "She bought many items today")
        self.assertEqual(self.answer(6, 4), "To the door if needed")
        self.assertEqual(self.answer(6, 5), "Sara says she can reuse the bag")
        self.assertIn("Bugün çok ürün aldım.", self.text(6))
        self.assertIn("gerekirse kapıya kadar", self.text(6))
        self.assertIn("hepsi buna sığar", self.text(6))
        self.assertEqual(self.gloss(6, 4, "ediyor"), "does; with tercih: prefers")

    def test_roommate_list_distinguishes_stock_and_needed_produce(self):
        self.assertEqual(self.answer(7, 2), "Onions and potatoes available; tomatoes and cucumbers to buy")
        self.assertIn("Pirinç, yağ, çay ve birkaç temizlik ürünü", self.text(7))
        self.assertIn("domates ve salatalık ekleyelim", self.text(7))
        self.assertEqual(self.gloss(7, 2, "ürünü"), "product (compound form)")

    def test_orange_juice_is_conditional_water_is_not(self):
        self.assertEqual(self.answer(7, 3), "Add it if it is on sale")
        self.assertIn("Büyük bir şişe su yaz, portakal suyu indirimdeyse", self.text(7))
        self.assertEqual(self.gloss(7, 6, "suyu"), "juice (compound form with fruit)")
        self.assertEqual(self.gloss(7, 6, "indirimdeyse"), "if it is on sale")

    def test_one_trip_is_an_attempt_and_list_reduces_not_eliminates_risk(self):
        self.assertEqual(self.answer(7, 4), "Friday; try to buy everything in one trip")
        self.assertTrue(self.answer(7, 5).startswith("No;"))
        self.assertIn("almaya çalışalım", self.text(7))
        self.assertIn("unutma riskini azaltır", self.text(7))
        self.assertIn("verbal noun", self.gloss(7, 10, "unutma"))

    def test_friday_market_comparison_is_contextual_not_universal(self):
        self.assertEqual(self.answer(8, 1), "Friday morning")
        self.assertEqual(self.answer(8, 2), "Today’s vegetables and those Niloufar saw at the supermarket")
        for fragment in ("Bugünkü sebzeler", "gördüklerimden", "görünüyor", "kalabalık", "yavaş ilerlememiz gerekiyor"):
            self.assertIn(fragment, self.text(8))
        self.assertIn("affordable", self.gloss(8, 3, "uygun"))

    def test_market_foods_and_heavy_light_bags(self):
        self.assertEqual(self.answer(8, 3), "Fruit, cheese, herbs, two loaves, and honey")
        self.assertEqual(self.answer(8, 4), "The bakery at the market")
        self.assertEqual(self.answer(8, 5), "Navid; Niloufar can take the light ones")
        self.assertIn("İki ekmek alacağım", self.text(8))
        self.assertEqual(self.gloss(8, 10, "hafif"), "light (weight)")
        self.assertIn("culinary", self.gloss(8, 5, "ot"))

    def test_yogurt_expired_and_replacement_dates_are_not_conflated(self):
        self.assertEqual(self.answer(9, 1), "It is two days past its use-by date")
        self.assertEqual(self.answer(9, 2), "A week until its date and packaging looks intact")
        self.assertIn("Son tüketim tarihi iki gün geçmiş", self.text(9))
        self.assertIn("Bunun tarihine bir hafta var", self.text(9))
        self.assertEqual(self.gloss(9, 2, "tarih"), "date")
        self.assertEqual(self.gloss(9, 6, "sağlam"), "intact")

    def test_use_by_and_best_before_not_equated_or_expired_product_recommended(self):
        self.assertTrue(self.answer(9, 4).startswith("No;"))
        self.assertIn("son tüketim tarihiyle tavsiye edilen tüketim tarihi aynı şey değil", self.text(9))
        self.assertIn("Bu üründe son tüketim tarihi yazıyor", self.text(9))
        self.assertIn("bunu almayalım", self.text(9))
        self.assertIn("recommended", self.gloss(9, 8, "edilen"))

    def test_expired_yogurt_is_to_be_reported_not_hidden_or_reported_as_removed(self):
        self.assertEqual(self.answer(9, 3), "Show staff and notify them to remove it from sale")
        self.assertIn("ürünü görevliye gösterelim", self.text(9))
        self.assertIn("satıştan kaldırmaları için haber verelim", self.text(9))
        self.assertNotIn("geri koyalım", self.text(9))
        self.assertNotIn("kaldırdılar", self.text(9))

    def test_yogurt_smell_appearance_and_storage_limits(self):
        self.assertTrue(self.answer(9, 5).startswith("No;"))
        self.assertEqual(self.answer(9, 6), "Check their dates too")
        self.assertIn("sadece kokuya veya görüntüye bakarak", self.text(9))
        self.assertIn("güvenli olduğuna karar vermeyelim", self.text(9))
        self.assertIn("saklama koşullarına da bakalım", self.text(9))

    def test_organic_taste_is_subjective_not_a_health_or_pesticide_guarantee(self):
        self.assertEqual(self.answer(10, 2), "She sometimes prefers it and calls that personal")
        self.assertTrue(self.answer(10, 3).startswith("No;"))
        self.assertIn("kişisel bir tercih", self.text(10))
        self.assertIn("üretim kurallarını ve sertifikayı kontrol etmek gerekir", self.text(10))
        self.assertIn("daha sağlıklı saymamalıyım", self.text(10))
        self.assertEqual(self.gloss(10, 1, "değer"), "is worth (with dative complement)")

    def test_local_does_not_mean_organic_and_not_every_seller_is_grower(self):
        self.assertEqual(self.answer(10, 4), "Local does not necessarily mean organic")
        self.assertIn("Şart değil, kimin yetiştirdiğini", self.text(10))
        self.assertIn("yerel olması organik olduğu anlamına gelmez", self.text(10))
        self.assertEqual(self.gloss(10, 8, "olduğu"), "that it is")
        self.assertEqual(self.gloss(10, 3, "geliyor"), "means (with anlamına)")

    def test_organic_discussion_concludes_informed_choice_not_completed_purchase(self):
        self.assertEqual(self.answer(10, 5), "Budget, variety, product condition, and proper washing")
        self.assertTrue(self.answer(10, 6).startswith("No;"))
        self.assertIn("bütçeme göre karşılaştırabilirim", self.text(10))
        self.assertIn("daha bilinçli sorular sorabilirim", self.text(10))
        self.assertEqual(self.gloss(10, 6, "durumu"), "its condition")

    def test_online_order_digits_keep_embedded_zero(self):
        self.assertEqual(self.answer(11, 2), "7890234")
        t = self.drafts[10]["turns"][2]
        self.assertEqual(t["text"], "Yedi sekiz dokuz, sıfır iki üç dört.")
        self.assertEqual(t["translation"]["en"], "Seven eight nine, zero two three four.")
        self.assertEqual(self.gloss(11, 3, "sıfır"), "zero")

    def test_online_order_three_elapsed_five_window_two_more_not_already_overdue(self):
        self.assertEqual(self.answer(11, 3), "Three days into a five-day window")
        self.assertIn("henüz belirtilen süre dolmamış", self.text(11))
        self.assertIn("iki gün daha geçip paket gelmezse", self.text(11))
        self.assertEqual(self.gloss(11, 4, "günlük"), "-day (a five-day window)")

    def test_two_hours_is_planned_update_not_confirmed_delivery(self):
        self.assertEqual(self.answer(11, 4), "A status update, not delivery")
        self.assertIn("bilgisi vermeyi planlıyorum", self.text(11))
        self.assertIn("teslimat saatini henüz doğrulayamıyorum", self.text(11))
        self.assertIn("teslimat değil, durum güncellemesi", self.text(11))
        self.assertEqual(self.gloss(11, 6, "edeceğim"), "I will do; with kontrol: I will check")

    def test_order_remedy_is_specific_conditional_and_respects_local_rights(self):
        self.assertIn("two more days", self.answer(11, 5))
        self.assertIn("Bu sipariş için sunduğumuz çözüme göre", self.text(11))
        self.assertIn("tam iade veya yeniden gönderim", self.text(11))
        self.assertIn("ayrıntıları yazılı ileteceğim", self.text(11))
        self.assertIn("yerel tüketici haklarınız ve sipariş koşulları da geçerlidir", self.text(11))
        self.assertEqual(self.gloss(11, 10, "iade"), "refund")

    def test_order_case_remains_unresolved_even_with_clear_next_step(self):
        self.assertEqual(self.answer(11, 1), "Not yet arrived and unresolved")
        self.assertEqual(self.answer(11, 6), "Completed delivery, refund, or reshipment")
        self.assertIn("henüz sonuçlanmadığını biliyorum", self.text(11))
        self.assertIn("sonraki adım netleşti", self.text(11))
        self.assertEqual(self.gloss(11, 15, "adım"), "step")

    def test_food_waste_plan_inventory_and_list_sequence(self):
        self.assertEqual(self.answer(12, 2), "Check what is at home")
        self.assertIn("Önce evdekileri kontrol et, sonra", self.text(12))
        self.assertIn("kullanılmadan bozuluyor", self.text(12))
        self.assertEqual(self.gloss(12, 4, "et"), "do; with kontrol: check (informal imperative)")
        self.assertNotEqual(self.gloss(12, 4, "et"), "meat")

    def test_fresh_and_frozen_food_options_are_needs_based_not_fixed_shelf_life(self):
        self.assertEqual(self.answer(12, 3), "Fresh as needed for the first few days, suitable frozen options later")
        self.assertIn("İlk birkaç gün", self.text(12))
        self.assertIn("ihtiyacın kadar taze al", self.text(12))
        self.assertIn("bazen planlasam da", self.text(12))
        self.assertNotIn("İlk üç gün", self.text(12))
        self.assertNotIn("taze her zaman daha iyidir", self.text(12))

    def test_freezing_is_not_ice_cream_and_has_safe_storage_caveat(self):
        self.assertEqual(self.gloss(12, 8, "dondurma"), "freezing")
        self.assertEqual(self.answer(12, 4), "Follow safe cooling, freezing, and reheating instructions")
        self.assertIn("soğutma, dondurma ve yeniden ısıtma", self.text(12))
        self.assertIn("açıldıktan sonraki saklama koşullarını kontrol et", self.text(12))
        self.assertEqual(self.gloss(12, 7, "porsiyonları"), "the portions (object)")

    def test_food_waste_trial_is_future_without_measured_savings(self):
        self.assertTrue(self.answer(12, 5).startswith("No;"))
        for fragment in ("deneyeceğim", "ne kadar attığımı da not edeceğim", "sonucu sana anlatacağım"):
            self.assertIn(fragment, self.text(12))
        self.assertEqual(self.gloss(12, 11, "edeceğim"), "I will do; with not: I will note")
        self.assertEqual(self.gloss(12, 15, "sana"), "to you (informal)")
        self.assertNotRegex(self.text(12), r"yarıya|yüzde|avro")

    def test_food_waste_support_is_informal_gradual_and_not_guaranteed(self):
        self.assertEqual(self.answer(12, 6), "Gradual expectations and a sustainable routine; informal address")
        for fragment in ("ihtiyacın", "kontrol et", "bekleme", "sürdürebileceğin", "sana", "katkı sağlayabilir", "zamanla birikebilir"):
            self.assertIn(fragment, self.text(12))
        self.assertNotRegex(self.text(12), r"(?:tavsiyeleriniz|söylersiniz|yapın|sizin)")

    def test_no_known_bad_turkish_forms_or_live_editorial_placeholders(self):
        bad = ["Sabahınız hayırlı", "Kilosı", "gününize", "süt seri", "koridorün", "sol rafla",
               "Hangisi önerirsiniz", "raflinin", "birer birer okuyorum", "beklentim için", "baguette",
               "ekmeğin iki tane", "iris kıyılmış", "kofta", "bir buket", "refaktele", "Her ikisini de var",
               "ücretlidir", "bu gün", "bunun için koyarım", "hiçbir şey unutmaz", "gelmek çok seviyorum",
               "fırın çarşıdan", "refakteler", "pestisitleri daha azdır", "fikrin oldum", "süreacağını",
               "taşıma ofisi", "tam iadede", "tur tane", "Karşılık alışveriş", "çabana değerdir"]
        for d in self.drafts:
            tr = " ".join(t["text"] for t in d["turns"])
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, tr)
            self.assertNotRegex(json.dumps(d, ensure_ascii=False), r"(?i)TODO|TBD|placeholder|faulty|malformed|incoherent|نامعیار|معیوب|خطای منبع")

    def test_studio_only_rejects_first_short_dialogue(self):
        for n, d in enumerate(self.drafts, 1):
            if n == 1:
                with self.assertRaises(InvalidDraft):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_source_translation_coverage_and_evidence_mutations_are_rejected(self):
        with self.assertRaisesRegex(InvalidDraft, "differs from source"):
            validate(self.draft(), "Seller: Wrong text.")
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
            self.assertEqual(main(["--language", "tr", "--category", "06", "--require-complete"]), 0)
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
