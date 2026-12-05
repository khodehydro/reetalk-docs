"""Turkish chapter 07: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "07 - خرید لباس"
TURN_COUNTS = [8, 10, 10, 10, 12, 11, 12, 12, 12, 14, 14, 16]
GENDERS = [
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
    ["woman", "man"], ["man", "woman"], ["man", "woman"], ["woman", "man"],
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
]
SOURCE_HASHES = {
    "01": "c32c5206c9e185b8449a30b6c0808dd2d8561ad07c55182a2c2aa3589527c6c8",
    "02": "06898a0fff9093275693ee49dd51837e7d0f07b04b006b122341b281c5225971",
    "03": "71a4568fbbec92beccb56269382bbb25295d0a953829b28cec3d750fe1ec95bc",
    "04": "001c58e7f6a6d3de6fbe0cdfe751267d8e7c67f6e9b8b0cde8715d7a75c730a9",
    "05": "c935aab32c798cd7dc1c4abb9edb6bcf08ef5ac7779aa53301374471c15cf836",
    "06": "c69dc7319bc7923a4fc5a2c852ad8fff7ef1ed8248a49f76f4486fca55d1748f",
    "07": "53cfc1f2c4bb66bccae277103fdefd745fa3917de0212f5cd91e0fb40b19a7b7",
    "08": "b02a848920cbea7fe276bfdc27234dc40ff6e96282c0ac219d4115ec132aa652",
    "09": "c3e872f89bf84255035c1a5c743ea7672a8a7479ba7204cd0ded5f2629ce3d6e",
    "10": "c55b85ba071464e503c62c860abc66fafa08f459731ce1dfe947dd17460347f1",
    "11": "814cb340015dd2eaf3f6216d11ec34c0d64d7815faf98762e50f8839a194ac25",
    "12": "a6738ae23badc56c7411890b4d16a33a074863c7b2c8eaf356cb7538a2259482"
}


class TurkishClothesShoppingTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t07-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 73}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("clothes-shopping", "tr", "tr-TR"))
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
        for key, vowel in (("kış", "ɯ"), ("günler", "y"), ("görünüyor", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("büyüğünü", "doğru", "beğendim"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_shirt_price_color_and_money_offered(self):
        self.assertEqual(self.answer(1, 1), "The blue one for ten euros")
        self.assertIn("On avro", self.text(1))
        self.assertIn("buyurun on avro", self.text(1))
        self.assertIn("Mavisini alacağım", self.text(1))
        self.assertEqual(self.gloss(1, 8, "mavisini"), "the blue one (object)")

    def test_shirt_collection_fabric_and_label_not_universal_wash_guarantee(self):
        self.assertEqual(self.answer(1, 2), "The shirt is from the new collection")
        self.assertEqual(self.answer(1, 3), "Soft cotton; on the label")
        self.assertIn("yıkama talimatı da etiketinde", self.text(1))
        self.assertEqual(self.gloss(1, 5, "yıkama"), "washing (action noun)")
        self.assertTrue(self.answer(1, 5).startswith("The shirt stays unchanged"))
        self.assertNotIn("yıkanırken de iyidir", self.text(1))

    def test_shirt_three_colors_same_price(self):
        self.assertEqual(self.answer(1, 4), "Blue, white, and light gray; equally priced")
        self.assertIn("Mavi, beyaz ve açık gri", self.text(1))
        self.assertIn("hepsi aynı fiyat", self.text(1))
        self.assertEqual(self.gloss(1, 7, "açık"), "light (of color)")

    def test_jacket_m_black_and_brown_then_black_chosen(self):
        self.assertEqual(self.answer(2, 1), "Black, size M, for winter")
        self.assertEqual(self.answer(2, 2), "Black and brown")
        self.assertIn("ikisi de M beden", self.text(2))
        self.assertEqual(self.gloss(2, 1, "arıyorum"), "I am looking for")
        self.assertEqual(self.gloss(2, 1, "m"), "M; medium size")
        self.assertEqual(self.gloss(3, 3, "l"), "L; large size")

    def test_jacket_fitting_permission_not_purchase_before_fitting(self):
        self.assertEqual(self.answer(2, 3), "The fitting room is there; take your time")
        self.assertIn("deneyebilir miyim", self.text(2))
        self.assertIn("acele etmeyin", self.text(2))
        self.assertIn("Bedeni tam oldu", self.text(2))

    def test_jacket_wind_resistance_not_waterproof(self):
        self.assertEqual(self.answer(2, 4), "It fits; wind-resistant, not waterproof")
        self.assertIn("rüzgâra dayanıklı, ama su geçirmez değil", self.text(2))
        self.assertEqual(self.gloss(2, 6, "dayanıklı"), "resistant (to wind)")
        self.assertEqual(self.answer(2, 5), "Checking the care instructions on the label")
        self.assertEqual(self.gloss(2, 8, "edebilirsiniz"), "you can do; with kontrol: you can check")

    def test_fitting_room_m_to_l_and_larger_actually_brought(self):
        self.assertEqual(self.answer(3, 1), "M is tight; she chooses the more comfortable L")
        self.assertEqual(self.answer(3, 2), "L; one size above M")
        self.assertIn("M beden, ama bu elbise dar, L beden lazım", self.text(3))
        self.assertIn("L bedeni getirdim", self.text(3))
        self.assertIn("bir beden büyük", self.text(3))

    def test_fitting_room_privacy_comfort_and_personal_opinion(self):
        self.assertEqual(self.answer(3, 3), "Outside; she can move more freely")
        self.assertEqual(self.answer(3, 4), "The seller says I think it suits her")
        self.assertIn("dışarıda bekliyorum", self.text(3))
        self.assertIn("Bence bu sıcak renk", self.text(3))
        self.assertEqual(self.gloss(3, 8, "sıcak"), "warm (of a color)")
        self.assertEqual(self.gloss(2, 6, "sıcak"), "warm (with tutmak: keep warm)")

    def test_dress_wrapping_and_checkout_are_plans_not_paid_purchase(self):
        self.assertTrue(self.answer(3, 5).startswith("No;"))
        self.assertIn("paketleyip kasaya götüreceğim", self.text(3))
        self.assertNotIn("Ödeme tamam", self.text(3))

    def test_shoe_size_pair_and_polish(self):
        self.assertEqual(self.answer(4, 1), "Size forty-two shoes and suitable polish")
        self.assertIn("Kırk iki numara bir çift ayakkabı", self.text(4))
        self.assertIn("Ayakkabıları ve uygun kremi alacağım", self.text(4))
        self.assertEqual(self.gloss(4, 8, "kremi"), "polish (compound form with ayakkabı)")
        self.assertEqual(self.gloss(4, 9, "kremi"), "the polish (object)")

    def test_shoe_cushioning_walking_and_toes(self):
        self.assertEqual(self.answer(4, 2), "Cushioned and designed for walking")
        self.assertEqual(self.answer(4, 3), "He walks to work every day")
        self.assertEqual(self.answer(4, 4), "Put both on and walk a few steps; they fit and feel light")
        self.assertIn("parmaklarım da sıkışmıyor", self.text(4))
        self.assertEqual(self.gloss(4, 6, "adım"), "step")
        self.assertEqual(self.gloss(4, 5, "işe"), "to work")

    def test_shoe_polish_optional_and_material_appropriate_not_free_or_compulsory(self):
        self.assertEqual(self.answer(4, 5), "It is offered as optional and suitable for the material, then chosen")
        self.assertIn("isterseniz bu malzemeye uygun ayakkabı kremi", self.text(4))
        self.assertEqual(self.gloss(4, 8, "uygun"), "suitable")
        self.assertEqual(self.gloss(4, 8, "malzemeye"), "for the material")
        self.assertNotIn("ücretsiz", self.text(4))

    def test_sale_sixty_not_six_percent_or_final_price(self):
        self.assertEqual(self.answer(5, 3), "Sixty percent")
        self.assertIn("yüzde altmış indirim", self.text(5))
        self.assertNotIn("yüzde altı indirim", self.text(5))
        self.assertNotIn("avro", self.text(5))
        self.assertEqual(self.gloss(5, 5, "altmış"), "sixty")

    def test_sale_laila_coat_two_sweaters_arman_undecided(self):
        self.assertEqual(self.answer(5, 1), "Laila chooses a coat and two sweaters; Arman is just looking for now")
        self.assertEqual(self.answer(5, 2), "Next winter")
        self.assertIn("bir şeye karar vermedim", self.text(5))
        self.assertEqual(self.gloss(5, 10, "bakıyorum"), "I am looking; I am browsing")
        self.assertEqual(self.gloss(5, 9, "alacak"), "will buy; with mısın: are you going to buy?")

    def test_sale_need_fit_quality_and_budget_not_pressure(self):
        self.assertEqual(self.answer(5, 4), "Need, previous price, quality, and fit")
        self.assertTrue(self.answer(5, 5).startswith("No;"))
        self.assertIn("almak zorunda değilsin", self.text(5))
        self.assertIn("bedenler tükenebilir ama bütçeni de düşün", self.text(5))
        self.assertEqual(self.gloss(5, 4, "et"), "do; with kontrol: check (informal imperative)")
        self.assertNotRegex(self.text(5), r"\b(?:siz|almalısınız|alacaksınız|beklemeyin)\b")

    def test_gift_recipient_birthday_and_color_preference(self):
        self.assertEqual(self.answer(6, 1), "A blue scarf for Roya's birthday next week")
        self.assertEqual(self.answer(6, 2), "Roya's liking for bright colors; the recipient's taste matters")
        self.assertIn("Roya'ya", self.text(6))
        self.assertIn("onun zevkine göre", self.text(6))
        self.assertEqual(self.gloss(6, 2, "kitapları"), "the books (object)")
        self.assertEqual(self.gloss(6, 6, "onun"), "her (possessive)")
        self.assertEqual(self.gloss(6, 1, "günü"), "day (with doğum: birthday)")

    def test_gift_box_free_for_this_scarf_not_scarf_free(self):
        self.assertEqual(self.answer(6, 3), "Scarf eight euros; box free for this scarf")
        self.assertIn("Sekiz avro, bu eşarp için hediye kutusu ücretsiz", self.text(6))
        self.assertNotIn("herkese uyar", self.text(6))

    def test_gift_wrapping_planned_and_reaction_unknown(self):
        self.assertEqual(self.answer(6, 4), "Putting it in a box and tying it with a ribbon")
        self.assertEqual(self.answer(6, 5), "No; Reza only hopes she likes it")
        self.assertIn("bağlayacağım", self.text(6))
        self.assertIn("umarım Roya beğenir", self.text(6))
        self.assertNotIn("eminim", self.text(6))

    def test_trousers_one_size_larger_no_invented_number(self):
        self.assertEqual(self.answer(7, 1), "He tries and chooses a larger size")
        self.assertEqual(self.answer(7, 2), "One size larger")
        self.assertIn("rahatça oturamıyorum", self.text(7))
        self.assertIn("bir beden büyüğünü", self.text(7))
        self.assertNotIn("kırk", self.text(7))

    def test_trousers_ability_changes_and_previous_unawareness(self):
        self.assertEqual(self.answer(7, 3), "He can move and sit; he had not noticed the stretch before")
        self.assertIn("oturabiliyorum", self.text(7))
        self.assertIn("fark etmemiştim", self.text(7))
        self.assertEqual(self.gloss(7, 7, "etmemiştim"), "I had not done; with fark: I had not noticed")
        self.assertEqual(self.gloss(7, 10, "uygun"), "suitable (of size)")

    def test_trousers_movement_trial_and_conditional_future_visit(self):
        self.assertEqual(self.answer(7, 4), "Sitting and walking in the trousers")
        self.assertEqual(self.answer(7, 5), "An intention conditional on needing clothes again")
        self.assertIn("giysi lazım olursa", self.text(7))
        self.assertEqual(self.gloss(7, 8, "yürüyerek"), "while walking")
        self.assertEqual(self.gloss(7, 11, "önce"), "first")

    def test_refund_request_changes_to_exchange_not_both_remedies(self):
        self.assertEqual(self.answer(8, 1), "First a refund; finally an exchange for beige")
        self.assertIn("para iadesi istiyorum", self.text(8))
        self.assertIn("para iadesi yerine bej olanla değiştirelim", self.text(8))
        self.assertIn("Değişimi tamamladım", self.text(8))
        self.assertEqual(self.gloss(8, 10, "değişimi"), "the exchange (object)")

    def test_exchange_receipt_unworn_and_attached_tags(self):
        self.assertEqual(self.answer(8, 2), "Receipt, unworn sweater, and attached tags")
        self.assertIn("hiç giymedim", self.text(8))
        self.assertIn("etiketleri de takılı", self.text(8))
        self.assertEqual(self.gloss(8, 3, "etiketleri"), "its labels; its tags")
        self.assertEqual(self.gloss(8, 4, "ettim"), "I did; with kontrol: I checked")

    def test_exchange_specific_transaction_not_universal_policy(self):
        self.assertEqual(self.answer(8, 3), "This checked purchase; refund or exchange")
        self.assertIn("bu işlem için iade veya değişim", self.text(8))
        self.assertNotIn("her mağazada", self.text(8))

    def test_exchange_equal_price_new_receipt_keep_it(self):
        self.assertEqual(self.answer(8, 4), "The beige one has the same price")
        self.assertEqual(self.answer(8, 5), "The exchange; keeping the new receipt")
        self.assertIn("fark ödemenize gerek yok", self.text(8))
        self.assertIn("yeni fişinizi de saklayın", self.text(8))
        self.assertEqual(self.gloss(8, 8, "fark"), "price difference")
        self.assertNotEqual(self.gloss(7, 7, "fark"), self.gloss(8, 8, "fark"))

    def test_wedding_dress_code_before_universal_assumptions(self):
        self.assertEqual(self.answer(9, 2), "The invitation, wedding style, and host if unclear")
        self.assertIn("davetiyedeki kıyafet kuralına", self.text(9))
        self.assertIn("kesin bir kural yoksa ev sahibine sorabiliriz", self.text(9))
        self.assertEqual(self.gloss(9, 4, "yoksa"), "if there is no")
        self.assertEqual(self.gloss(9, 4, "sahibine"), "to the host (with ev)")
        self.assertEqual(self.gloss(9, 3, "yoksa"), "or (between alternatives)")

    def test_wedding_tie_not_cardigan_and_personal_preference(self):
        self.assertEqual(self.answer(9, 3), "Personal preference; dark blue or gray to suit the suit")
        self.assertIn("kravat takmayı tercih ederim", self.text(9))
        self.assertIn("koyu mavi veya gri", self.text(9))
        self.assertNotIn("hırka", self.text(9))
        self.assertEqual(self.gloss(9, 3, "takmam"), "my wearing (a tie)")
        self.assertEqual(self.gloss(9, 5, "ederim"), "I do; with tercih: I prefer")

    def test_wedding_clean_comfortable_shoes_and_future_grooming(self):
        self.assertEqual(self.answer(9, 4), "A clean, comfortable pair of leather shoes")
        self.assertEqual(self.answer(9, 5), "Hair tidying, shaving, and trying the outfit together")
        self.assertIn("saçımı", self.text(9))
        self.assertIn("tıraş edeceğim", self.text(9))
        self.assertNotIn("saçlarımızı", self.text(9))

    def test_wedding_plan_is_not_ready_or_attended(self):
        self.assertEqual(self.answer(9, 1), "He has a clearer plan but is not yet ready")
        self.assertEqual(self.answer(9, 6), "Evening weddings always require ties and Arman is ready")
        self.assertIn("henüz hazırlanmadım ama planım var", self.text(9))
        self.assertNotRegex(self.text(9), r"\b(?:sizin|takımınızı|giyeceksiniz)\b")

    def test_missing_order_tracking_nine_digits_and_twelfth(self):
        self.assertEqual(self.answer(10, 2), "123456789")
        self.assertEqual(self.answer(10, 3), "The twelfth of the month; at work")
        self.assertIn("Bir iki üç, dört beş altı, yedi sekiz dokuz.", self.text(10))
        self.assertIn("ayın on ikisinde", self.text(10))
        self.assertEqual(self.gloss(10, 5, "işteydim"), "I was at work")

    def test_missing_order_delivered_status_not_verified_delivery(self):
        self.assertEqual(self.answer(10, 1), "The system shows delivery, but Reza has not received it")
        self.assertIn("bunu doğrulamamız gerekiyor", self.text(10))
        self.assertIn("evde kimse yoktu", self.text(10))
        self.assertIn("komşuma da sordum, onda da değil", self.text(10))
        self.assertEqual(self.gloss(10, 7, "onda"), "with them (the neighbor)")
        self.assertEqual(self.gloss(10, 2, "takip"), "tracking")

    def test_missing_order_refund_three_days_specific_and_in_writing(self):
        self.assertEqual(self.answer(10, 4), "For this order, not found within three days; written terms will follow")
        self.assertIn("Bu sipariş için üç gün içinde bulunamazsa", self.text(10))
        self.assertIn("koşulları yazılı göndereceğim", self.text(10))
        self.assertIn("sonuç henüz belli değil", self.text(10))

    def test_missing_order_customer_chooses_no_extra_fee_reshipment(self):
        self.assertEqual(self.answer(10, 5), "Reshipment at no extra charge")
        self.assertIn("ek ücret almadan yeniden gönderebiliriz", self.text(10))
        self.assertEqual(self.gloss(10, 12, "almadan"), "without taking (a fee here)")
        self.assertEqual(self.gloss(10, 13, "ediyorum"), "I am doing; with tercih: I prefer")

    def test_missing_order_record_created_not_yet_dispatched_or_delivered(self):
        self.assertEqual(self.answer(10, 6), "Reshipment record created; dispatch planned and delivery unconfirmed")
        self.assertIn("kaydını oluşturdum", self.text(10))
        self.assertIn("bugün çıkışını planlıyoruz", self.text(10))
        self.assertIn("teslim tarihi henüz kesin değil", self.text(10))
        self.assertNotIn("gönderildi", self.text(10))

    def test_fabric_shrinkage_and_fading_align_with_title(self):
        self.assertEqual(self.answer(11, 1), "Fabric shrank and faded in the wash; bought a month ago")
        self.assertIn("yıkamada çekti, rengi de soldu", self.text(11))
        self.assertEqual(self.gloss(11, 1, "çekti"), "shrank (of fabric)")
        self.assertIn("shrank", self.drafts[10]["turns"][0]["translation"]["en"])
        self.assertIn("آب رفت", self.drafts[10]["turns"][0]["translation"]["fa"])
        self.assertIn("آب رفت", self.drafts[10]["title"]["fa"])

    def test_fabric_care_report_and_receipt(self):
        self.assertEqual(self.answer(11, 2), "She followed cold-water instructions, used suitable detergent, and has the receipt")
        self.assertIn("talimata göre soğuk suda yıkadım", self.text(11))
        self.assertIn("fişim de burada", self.text(11))
        self.assertEqual(self.gloss(11, 5, "aldım"), "I bought")

    def test_fabric_batch_report_not_definitive_fault_in_this_item(self):
        self.assertEqual(self.answer(11, 3), "Not certain; a batch issue is reported and this item will be inspected")
        self.assertIn("nedenini kesin söyleyemem", self.text(11))
        self.assertIn("üretim sorunu bildirimi var", self.text(11))
        self.assertIn("ürününüzü de incelemeye alacağız", self.text(11))
        self.assertNotIn("sizin hatanız", self.text(11))

    def test_fabric_refund_choice_without_waiting_and_local_rights(self):
        self.assertEqual(self.answer(11, 4), "Full refund or exchange without waiting; customer chooses refund")
        self.assertIn("incelemeyi beklemeden tam iade veya değişim", self.text(11))
        self.assertIn("yerel haklarınız ayrıca geçerli", self.text(11))
        self.assertIn("para iadesini tercih ederim", self.text(11))

    def test_fabric_refund_start_not_account_credit_or_inspection_result(self):
        self.assertEqual(self.answer(11, 5), "Immediate credit to the account")
        self.assertEqual(self.answer(11, 6), "Still pending; request noted and notification will follow")
        self.assertIn("şimdi başlatıyorum", self.text(11))
        self.assertIn("ödeme yönteminize bağlı", self.text(11))
        self.assertIn("sonuç gelince haber vereceğiz", self.text(11))
        self.assertEqual(self.gloss(11, 12, "ettim"), "I did; with not: I noted")
        self.assertEqual(self.gloss(11, 12, "vereceğiz"), "we will give; with haber: we will notify")

    def test_cheap_clothing_price_neither_proves_ethics_nor_durability(self):
        self.assertEqual(self.answer(12, 1), "Price alone does not prove quality, production ethics, or environmental impact")
        self.assertEqual(self.answer(12, 3), "Low price alone is not proof; high price is no guarantee either")
        self.assertIn("Tek başına kanıtlamaz", self.text(12))
        self.assertIn("otomatik olarak etik veya dayanıklı sayılmaz", self.text(12))

    def test_cheap_clothing_thin_fabric_not_fine_mince_or_certain_lifespan(self):
        self.assertEqual(self.answer(12, 2), "It also depends on material, frequency of use, and care")
        self.assertEqual(self.gloss(12, 3, "ince"), "thin (of fabric)")
        self.assertEqual(self.gloss(12, 4, "malzemeye"), "on the material (with bağlı)")
        self.assertEqual(self.gloss(12, 5, "ücret"), "wages")
        self.assertIn("yalnızca bakarak bilemem", self.text(12))
        self.assertNotIn("birkaç aydan fazla dayanmaz", self.text(12))

    def test_cheap_clothing_budget_repair_and_second_hand_not_buy_expensive(self):
        self.assertEqual(self.answer(12, 4), "Review needs and possessions, suitable repair or second-hand options, and compare quality and care")
        self.assertIn("bütçem sınırlıysa", self.text(12))
        self.assertIn("onarım veya ikinci el", self.text(12))
        self.assertIn("bakım etiketini karşılaştırabilirim", self.text(12))
        self.assertEqual(self.gloss(12, 11, "kumaşı"), "the fabric (object)")
        self.assertEqual(self.gloss(12, 3, "kumaşı"), "its fabric")

    def test_cheap_clothing_future_check_no_purchase_or_measured_impact(self):
        self.assertEqual(self.answer(12, 5), "He will not buy the shirt for now and will check later; no definite single-purchase impact is measured")
        self.assertIn("şimdilik bu gömleği almayacağım", self.text(12))
        self.assertIn("etkisini kesin olarak ölçemeyiz", self.text(12))
        self.assertEqual(self.gloss(12, 15, "soruları"), "the questions (object)")

    def test_cheap_clothing_corporate_transparency_and_oversight_not_only_buyer(self):
        self.assertEqual(self.answer(12, 6), "No; company transparency and oversight matter too")
        self.assertIn("önemli olsa da şirketlerin şeffaflığı ve denetim de önemli", self.text(12))
        self.assertEqual(self.gloss(12, 16, "da"), "although (with olsa)")
        self.assertNotIn("her zaman birisi", self.text(12))

    def test_no_known_faulty_turkish_forms_or_editorial_placeholders(self):
        bad = ["kaç birim", "Mavini", "ceketkış", "Istırım", "ayakabı", "Paly", "kalitesi kontrol",
               "çok elegant", "bu kazak dönsün", "lütften", "hırka takımı", "tam iadede", "değiştirme gönderebiliriz",
               "Kumuşu", "sahip olduğumız", "alışverişde", "ilk size gelecek", "doğru bedeli", "çağrın"]
        for d in self.drafts:
            text = " ".join(t["text"] for t in d["turns"])
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, text)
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
            self.assertEqual(main(["--language", "tr", "--category", "07", "--require-complete"]), 0)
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
