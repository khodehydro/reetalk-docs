"""Turkish chapter 10: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "10 - سفر و فرودگاه"
TURN_COUNTS = [9, 10, 11, 12, 11, 12, 12, 12, 14, 14, 14, 16]
GENDERS = [
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
    ["man", "woman"], ["woman", "man"], ["woman", "man"], ["woman", "man"],
    ["woman", "man"], ["man", "woman"], ["man", "woman"], ["woman", "man"],
]
SOURCE_HASHES = {
    "01": "56a73eb92644f8622075bb0e8f6767becc03092adeed93490d3fe555d2d269e5",
    "02": "647c954c4ea3894459ba5654195690eb5044fd9dbf660e455a97ae05f1378549",
    "03": "d3adedfc79c7161666ef6c89a2a046597c22b03378eab2ec038b0b63f0465584",
    "04": "eedec2606f06ddf6db6867657b67b938350d0619c3e686acf65f6c1351543a89",
    "05": "3c9c1645e523426eb0ab059c864ceacdf21246dfd7586f83bb4e6eff858e51f8",
    "06": "b01128d595ea174a009ad7167c304cb576385dbae2eb72f04c3ddc33e602bbda",
    "07": "49f360dc2fad07385c311e012cfc71b4471f3c5cebd50bb3a283938b56513b4e",
    "08": "91ba8887434e81a1e3931e5d2f9013d9ffae2063700d84fb9482d1a5612d4d83",
    "09": "e663b87be54201cdf6c5dc9af970ae870888d2577bb1d661fb167e9ff39cdaf6",
    "10": "b8ae79512fc2985b40dfe0fb579bc5922f9b36f006e32c61d15cd94692e08392",
    "11": "77959fec9033cfab2f056cd6c331b08782ea9f9e545aba028e67e0c04273b541",
    "12": "0cb5b887d595067a6923ae341a862388ae72eb967e54ce7fa67d1b20741ac191"
}


class TurkishTravelAndAirportTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t10-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 109}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("travel-and-airport", "tr", "tr-TR"))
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
        for key, vowel in (("sınırını", "ɯ"), ("sürer", "y"), ("göre", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("olduğunu", "doğru", "bağlı"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_document_check_completed_not_visa_or_boarding(self):
        self.assertEqual(self.answer(1, 1), "Document check; the traveler may proceed toward the gate")
        self.assertIn("Bu kontrol tamam", self.text(1))
        self.assertEqual(self.gloss(1, 5, "tamam"), "complete")
        self.assertEqual(self.gloss(1, 5, "doğru"), "toward")

    def test_document_passport_and_boarding_pass_one_hour_until_flight(self):
        self.assertEqual(self.answer(1, 2), "Passport and boarding pass; in one hour")
        self.assertIn("biniş kartım", self.text(1))
        self.assertIn("uçuşum bir saat sonra", self.text(1))
        self.assertNotIn("uçuşum bir saatte", self.text(1))

    def test_document_gate_fourteen_second_floor_current_info(self):
        self.assertEqual(self.answer(1, 3), "Gate fourteen, second floor, following signs")
        self.assertEqual(self.answer(1, 4), "Current gate information")
        self.assertEqual(self.answer(1, 5), "Reaching the gate or boarding the plane")
        self.assertIn("On dört numaralı kapıya, ikinci katta", self.text(1))

    def test_directions_gate_fourteen_escalator_not_lift(self):
        self.assertEqual(self.answer(2, 2), "Escalator beside the cafe to the second floor")
        self.assertIn("kafenin yanındaki yürüyen merdiveni kullanın", self.text(2))
        self.assertNotIn("asansör", self.text(2))

    def test_directions_five_minute_walk_forty_until_boarding(self):
        self.assertEqual(self.answer(2, 3), "About five minutes walking; forty until boarding starts")
        self.assertIn("biniş kırk dakika sonra başlıyor", self.text(2))
        self.assertIn("Yaklaşık beş dakikalık yürüyüş", self.text(2))

    def test_directions_security_instruction_local_not_every_airport(self):
        self.assertEqual(self.answer(2, 4), "Keep the pass ready; for this check staff ask for shoes to be removed")
        self.assertIn("bu güzergâhta kontrol kapıdan önce", self.text(2))
        self.assertIn("Bu kontrol için görevli", self.text(2))
        self.assertIn("talimatlarına uyacağım", self.text(2))
        self.assertEqual(self.gloss(2, 5, "geçecek"), "will pass; with miyim: will I go through?")

    def test_directions_no_confirmed_security_or_gate_arrival(self):
        self.assertEqual(self.answer(2, 5), "No; route instructions and change checks are given")
        self.assertIn("kapı ve saat değişikliklerini kontrol edin", self.text(2))
        self.assertEqual(self.gloss(2, 10, "saat"), "time of day")

    def test_heavy_bag_help_to_international_counter(self):
        self.assertEqual(self.answer(3, 1), "Carrying a heavy suitcase to international-flight check-in")
        self.assertIn("Dış hatlar uçuşum", self.text(3))
        self.assertIn("uçuş kayıt kontuarına", self.text(3))
        self.assertEqual(self.gloss(3, 1, "eder"), "does; with yardım and misiniz: could you help?")

    def test_heavy_bag_first_floor_right_and_one_suitcase(self):
        self.assertEqual(self.answer(3, 2), "First floor, over there on the right")
        self.assertEqual(self.answer(3, 3), "Only one suitcase")
        self.assertIn("Kontuar birinci katta", self.text(3))
        self.assertIn("kontuarı şurada sağda", self.text(3))

    def test_heavy_bag_scale_help_offered_not_weighed(self):
        self.assertEqual(self.answer(3, 4), "Offered; completed weighing is not reported")
        self.assertIn("tartıya koymanıza da yardım edebilirim", self.text(3))

    def test_heavy_bag_no_exact_weight_or_acceptance(self):
        self.assertEqual(self.answer(3, 5), "Exact weight and baggage acceptance")
        self.assertIn("ağırlığını kontuarda öğreneceğim", self.text(3))
        self.assertNotIn("kilogram", self.text(3))

    def test_cheap_flight_choice_not_completed_purchase(self):
        self.assertEqual(self.answer(4, 1), "He wants the Tuesday-evening option; payment and issuance are incomplete")
        self.assertIn("henüz ödeme ve bilet düzenleme tamamlanmadı", self.text(4))
        self.assertEqual(self.gloss(4, 1, "arıyorum"), "I am looking for")

    def test_cheap_flight_tuesday_evening_eight_not_morning(self):
        self.assertEqual(self.answer(4, 2), "Tuesday at eight in the evening; about two and a half hours")
        self.assertIn("Salı akşamı", self.text(4))
        self.assertIn("Akşam sekizde kalkıyor", self.text(4))
        self.assertNotIn("Sabah sekizde", self.text(4))
        self.assertIn("eight in the evening", self.drafts[3]["turns"][5]["translation"]["en"])

    def test_cheap_flight_thirty_total_twenty_kilograms_checked(self):
        self.assertEqual(self.answer(4, 3), "Thirty euros total with twenty kilograms of checked baggage")
        self.assertIn("toplam otuz avro, yirmi kilogram kayıtlı bagaj dahil", self.text(4))
        self.assertEqual(self.gloss(4, 8, "kayıtlı"), "checked (of baggage)")

    def test_cheap_flight_comparison_current_not_tuesday_universally_cheaper(self):
        self.assertEqual(self.answer(4, 4), "These current options; Tuesday is not always cheapest")
        self.assertIn("şu an baktığımız hafta sonu seçeneğinden daha ucuz", self.text(4))
        self.assertIn("fiyatlar değişebilir", self.text(4))

    def test_cheap_flight_email_after_issue_not_already_received(self):
        self.assertEqual(self.answer(4, 5), "Once issued; issuance is not yet complete")
        self.assertIn("bilet düzenlenince e-postama gönderir misiniz", self.text(4))
        self.assertEqual(self.gloss(4, 8, "onaydan"), "before confirmation (with önce)")
        self.assertEqual(self.gloss(4, 10, "alayım"), "let me take (your details)")

    def test_cafe_two_teas_one_sandwich_not_chair(self):
        self.assertEqual(self.answer(5, 1), "Two teas and one sandwich")
        self.assertIn("İşte iki çay ve sandviç", self.text(5))
        self.assertNotIn("sandalye", self.text(5))
        self.assertIn("sandwich", self.drafts[4]["turns"][8]["translation"]["en"])

    def test_cafe_tea_preference_and_limited_lunch_time(self):
        self.assertEqual(self.answer(5, 2), "Tea; she does not drink coffee before flying")
        self.assertEqual(self.answer(5, 3), "She had little time for lunch")
        self.assertIn("uçuştan önce kahve içmem", self.text(5))
        self.assertEqual(self.gloss(5, 4, "yemeğine"), "for the meal (with öğle: for lunch)")

    def test_cafe_half_hour_to_call_keep_announcements_and_walk_time(self):
        self.assertEqual(self.answer(5, 4), "Display estimate until the call; they also allow time for the gate walk")
        self.assertIn("Ekrana göre yaklaşık yarım saat", self.text(5))
        self.assertIn("kapıya yürümek için de zaman ayıralım", self.text(5))

    def test_cafe_food_present_gate_walk_planned_boarding_not_confirmed(self):
        self.assertEqual(self.answer(5, 5), "Going to the gate; boarding is unconfirmed")
        self.assertIn("saat değişirse daha erken kalkarız", self.text(5))
        self.assertEqual(self.gloss(5, 11, "saat"), "time (of the call)")

    def test_missing_baggage_not_arrived_not_found(self):
        self.assertEqual(self.answer(6, 1), "It has not arrived or been found; follow-up is proposed")
        self.assertIn("valiz henüz bulunmadı", self.text(6))
        self.assertIn("içinde önemli belgelerim var", self.text(6))

    def test_missing_baggage_flight_seven_three_two_istanbul_blue_tag(self):
        self.assertEqual(self.answer(6, 2), "Flight seven three two from Istanbul; numbered blue tag")
        self.assertIn("İstanbul'dan yedi üç iki numaralı uçuşla", self.text(6))
        self.assertIn("numaralı mavi bir çıkartma", self.text(6))

    def test_missing_baggage_other_flight_only_possibility_unknown_duration(self):
        self.assertEqual(self.answer(6, 3), "Bag location unknown; no definite duration given")
        self.assertIn("yüklenmiş olabilir ama henüz bilmiyoruz", self.text(6))
        self.assertIn("Kesin süre veremem", self.text(6))
        self.assertNotIn("birkaç saat sürer", self.text(6))

    def test_missing_baggage_report_form_and_expense_receipts(self):
        self.assertEqual(self.answer(6, 4), "Official form, written terms, and receipts for necessary expenses")
        self.assertIn("Gecikmiş bagaj kaydı açalım", self.text(6))
        self.assertIn("gerekli harcamaların fişlerini saklayın", self.text(6))
        self.assertEqual(self.gloss(6, 6, "kaydı"), "the report (object, delayed-baggage record)")

    def test_missing_baggage_no_automatic_compensation_or_unconditional_assistance(self):
        self.assertEqual(self.answer(6, 5), "Immediate recovery, automatic compensation, or unconditional assistance")
        self.assertIn("tazminat otomatik değil", self.text(6))
        self.assertIn("temel ihtiyaç desteğinin bu durumdaki koşullarını", self.text(6))
        self.assertEqual(self.gloss(6, 11, "gelir"), "arrives (of news)")

    def test_delayed_flight_weather_two_hours_eight_pm_estimated(self):
        self.assertEqual(self.answer(7, 1), "Weather-delayed; estimated eight in the evening, no departure reported")
        self.assertEqual(self.answer(7, 2), "Currently two hours due to weather; estimated eight p.m., subject to change")
        self.assertIn("yeni tahmini kalkış saati akşam sekiz", self.text(7))
        self.assertIn("iki saatlik gecikme bildiriliyor", self.text(7))

    def test_delayed_flight_refreshments_scoped_to_this_delay(self):
        self.assertEqual(self.answer(7, 3), "Light food and drinks beside gate five for this delay")
        self.assertIn("Bu gecikme için havayolu", self.text(7))
        self.assertEqual(self.gloss(7, 8, "bekleme"), "waiting")

    def test_delayed_flight_gate_five_refreshments_not_flight_gate(self):
        self.assertEqual(self.answer(7, 4), "Unchanged for now; its number is not stated")
        self.assertIn("İkramlar beş numaralı kapının yanındaki bekleme alanında", self.text(7))
        self.assertIn("uçuş kapınız şu an değişmedi", self.text(7))

    def test_delayed_flight_hope_not_departure_report_follow_updates(self):
        self.assertEqual(self.answer(7, 5), "Announcements and display; weather improvement is only hoped for")
        self.assertIn("tahmini saat kesin kalkış garantisi değil", self.text(7))
        self.assertIn("Umarım hava düzelir", self.text(7))
        self.assertEqual(self.gloss(7, 10, "geldiğinde"), "when it arrives (of information)")

    def test_customs_completed_inspection_permission_scoped_to_these_items(self):
        self.assertEqual(self.answer(8, 1), "This inspection is complete; these items need no declaration and the traveler may proceed")
        self.assertIn("Bu inceleme tamamlandı", self.text(8))
        self.assertIn("bu eşyalar için beyan gerekmiyor", self.text(8))

    def test_customs_traveler_belief_not_officers_initial_verdict(self):
        self.assertEqual(self.answer(8, 2), "Believes no declaration is needed and will ask if unsure")
        self.assertIn("beyan gerektirmediğini düşünüyorum", self.text(8))
        self.assertIn("emin olmadığım bir şey varsa size soracağım", self.text(8))

    def test_customs_value_and_cash_thresholds_no_invented_legal_numbers(self):
        self.assertEqual(self.answer(8, 3), "Gift value and cash declaration threshold; no figures stated")
        self.assertIn("İzin verilen değeri aşan hediye", self.text(8))
        self.assertIn("beyan sınırını aşan nakit", self.text(8))
        self.assertNotRegex(self.text(8), r"\d|avro|bin")

    def test_customs_clothes_books_not_universal_gift_exemption(self):
        self.assertEqual(self.answer(8, 4), "Clothes and books")
        self.assertEqual(self.answer(8, 5), "Universal gift exemption or identical rules in all countries")
        self.assertIn("ülkeye ve eşyaya göre kurallar değişebilir", self.text(8))
        self.assertEqual(self.gloss(8, 11, "alın"), "take (your belongings with you)")
        self.assertNotEqual(self.gloss(8, 9, "alın"), self.gloss(8, 11, "alın"))

    def test_cancelled_flight_choice_confirmed_not_issuance(self):
        self.assertEqual(self.answer(9, 1), "She confirmed the nine p.m. option, but processing and issuance are incomplete")
        self.assertIn("Bu seçeneği onaylıyorum", self.text(9))
        self.assertIn("şu an işlem tamamlanmadı", self.text(9))

    def test_cancelled_flight_nine_pm_not_same_day_arrival_guarantee(self):
        self.assertEqual(self.answer(9, 2), "Arrival at the destination that same day")
        self.assertIn("Bu gece dokuzda birkaç boş koltuk", self.text(9))
        self.assertIn("bugün varış garantisi veremem", self.text(9))

    def test_cancelled_flight_free_offer_not_automatic_or_universal(self):
        self.assertEqual(self.answer(9, 3), "Offer for this operational cancellation; choice confirmation required")
        self.assertIn("Bu operasyonel iptal için size ücretsiz değişiklik sunuyoruz", self.text(9))
        self.assertIn("seçiminizi onaylamanız gerekiyor", self.text(9))

    def test_cancelled_flight_hotel_eligibility_not_voucher_already_delivered(self):
        self.assertEqual(self.answer(9, 4), "Eligibility to be checked; voucher or hotel not guaranteed")
        self.assertIn("uygunluğu kontrol edeceğiz", self.text(9))
        self.assertIn("varsa kupon", self.text(9))

    def test_cancelled_flight_baggage_not_confirmed_keep_old_tag(self):
        self.assertEqual(self.answer(9, 5), "No; check with baggage unit and keep old tag")
        self.assertIn("Henüz teyit edilmedi", self.text(9))
        self.assertIn("eski etiketinizi saklayın", self.text(9))

    def test_cancelled_flight_request_received_ticket_sent_only_once_issued(self):
        self.assertEqual(self.answer(9, 6), "After issuance; receiving a request is not receiving a ticket")
        self.assertIn("Talebinizi aldım, bilet düzenlenince telefonunuza göndereceğiz", self.text(9))
        self.assertIn("diğer seçeneklerinizin koşullarını", self.text(9))
        self.assertEqual(self.gloss(9, 13, "edeceğim"), "I will do; with takip: I will monitor")

    def test_missed_flight_person_two_hours_late_traffic_no_notification(self):
        self.assertEqual(self.answer(10, 1), "Traffic; arrived two hours late and could not notify before departure")
        self.assertIn("Dün gece uçmam gerekiyordu", self.text(10))
        self.assertIn("havalimanına iki saat geç vardım", self.text(10))

    def test_missed_flight_title_no_unstated_frankfurt_and_tomorrow_seven(self):
        self.assertEqual(self.drafts[9]["title"]["fa"], "جاماندن از پرواز")
        self.assertNotIn("Frankfurt", self.text(10))
        self.assertEqual(self.answer(10, 2), "Five euros total for this offer; seven tomorrow morning")
        self.assertIn("sıradaki uygun uçuş yarın sabah yedide", self.text(10))
        self.assertIn("Bilet koşullarınıza göre", self.text(10))

    def test_missed_flight_suitcase_with_traveler_not_automatic_transfer(self):
        self.assertEqual(self.answer(10, 3), "With Farzad; counter baggage processing needed")
        self.assertIn("valizim yanımda", self.text(10))
        self.assertIn("otomatik aktarıldığını varsaymayın", self.text(10))
        self.assertEqual(self.gloss(10, 7, "etmem"), "my checking in (with teslim)")

    def test_missed_flight_counter_security_allowance_and_early_arrival_plan(self):
        self.assertEqual(self.answer(10, 4), "Counter and security; he plans an early arrival tomorrow")
        self.assertIn("Bu durumda evet", self.text(10))
        self.assertIn("kontuar ve güvenlik sürelerini de planınıza katın", self.text(10))

    def test_missed_flight_payment_confirmation_issuance_not_done(self):
        self.assertEqual(self.answer(10, 5), "After payment and confirmation; not yet complete")
        self.assertEqual(self.answer(10, 6), "Ticket date, time, and baggage information")
        self.assertIn("ödeme ve onaydan sonra yeni bilet düzenlenecek", self.text(10))
        self.assertEqual(self.gloss(10, 14, "tarih"), "date")

    def test_visa_tomorrow_prepared_not_approved(self):
        self.assertEqual(self.answer(11, 1), "Interview tomorrow; better prepared but outcome unknown")
        self.assertIn("Yarın vize görüşmem var", self.text(11))
        self.assertIn("sonucu henüz bilmiyorum", self.text(11))

    def test_visa_reservation_not_required_nonrefundable_ticket_purchase(self):
        self.assertEqual(self.answer(11, 2), "This list asks for confirmed reservation; ticket purchase does not follow")
        self.assertIn("Bu listede onaylı uçuş rezervasyonu", self.text(11))
        self.assertIn("satın alınmış biletle rezervasyonu ayırın", self.text(11))

    def test_visa_statement_financial_example_extra_documents_possible(self):
        self.assertEqual(self.answer(11, 3), "Statement is an example of financial evidence; extra documents may be required")
        self.assertIn("banka hesap dökümü gibi", self.text(11))
        self.assertIn("ek belge istenebilir", self.text(11))
        self.assertEqual(self.gloss(11, 6, "gibi"), "such as (giving an example)")

    def test_visa_fifteen_twenty_estimate_arrival_plan_and_entry_instructions(self):
        self.assertEqual(self.answer(11, 4), "About fifteen to twenty minutes, possibly longer; plans half-hour early arrival and checks entry instructions")
        self.assertIn("bekleme ve ek sorular süreyi uzatabilir", self.text(11))
        self.assertIn("giriş saatine ilişkin randevu talimatını", self.text(11))

    def test_visa_possible_topics_honesty_clarification_no_guarantee(self):
        self.assertEqual(self.answer(11, 5), "Travel purpose, work, return; honest answers and clarification when needed")
        self.assertEqual(self.answer(11, 6), "Visa issuance")
        self.assertIn("karar değerlendirmeye bağlı", self.text(11))
        self.assertIn("dürüst cevap verin", self.text(11))
        self.assertIn("anlamadığınız soruyu açıklamalarını isteyin", self.text(11))

    def test_three_cities_draft_not_booked_or_completed(self):
        self.assertEqual(self.answer(12, 1), "Adjustable draft; times and reservations still need verification")
        self.assertIn("Bu henüz bir taslak", self.text(12))
        self.assertIn("rezervasyonları doğrulayıp karar vereceğim", self.text(12))
        self.assertEqual(self.gloss(12, 15, "vereceğim"), "I will give; with karar: I will decide")

    def test_three_cities_order_connections_transfer_time_price_cancellation(self):
        self.assertEqual(self.answer(12, 2), "Connections and travel time, price, cancellation terms, transfer time")
        self.assertIn("ulaşım bağlantılarına ve yol sürelerine göre", self.text(12))
        self.assertIn("iptal koşulları ve aktarma süresini", self.text(12))

    def test_three_cities_two_each_six_nights_not_automatic_fit(self):
        self.assertEqual(self.answer(12, 3), "Six nights; fit with travel and return must be checked")
        self.assertIn("Üç şehirde ikişer gece altı gece eder", self.text(12))
        self.assertIn("dönüş günüyle takvimde kontrol edelim", self.text(12))
        self.assertEqual(self.gloss(12, 6, "ikişer"), "two each")
        self.assertEqual(self.gloss(12, 6, "eder"), "makes; amounts to")
        self.assertNotEqual(self.gloss(3, 1, "eder"), self.gloss(12, 6, "eder"))

    def test_three_cities_flexibility_rest_queues_accessibility(self):
        self.assertEqual(self.answer(12, 4), "Priorities with flexibility; compare price, accessibility, actual travel time")
        self.assertIn("dinlenme, kuyruk ve beklenmedik durumlar için esneklik bırak", self.text(12))
        self.assertIn("fiyatı, erişilebilirliği ve gerçek ulaşım süresini", self.text(12))

    def test_three_cities_local_food_not_always_cheaper_and_plan_no_guarantee(self):
        self.assertEqual(self.answer(12, 5), "That it is always cheap")
        self.assertEqual(self.answer(12, 6), "Drop a city and update the plan; planning does not remove every setback")
        self.assertIn("yerel olan her zaman ucuz değildir", self.text(12))
        self.assertIn("fiyat, hijyen ve beslenme ihtiyaçlarına göre", self.text(12))
        self.assertIn("plan yükü azaltabilir ama her aksiliği önlemez", self.text(12))
        self.assertIn("gerekirse bir şehri çıkarmak", self.text(12))

    def test_no_known_faulty_forms_or_live_editorial_placeholders(self):
        bad = ["binek kart", "bir saatte", "on dört kapı", "buramıyorum", "hazalar",
               "check-in kontur", "konturna", "skalasına", "koyurum", "konutur", "Uçaklamadan",
               "uçamadan", "yemekisiniz", "sandalye", "numaralanlı", "tracing", "talepte eder",
               "size çağıracağız", "açık uçak bilet", "hiçbir şey yapman gerekir", "uçması gerekiyordum",
               "uçaka", "sabah sette", "varaacağım", "banka ekspres", "gezilecek yereller", "bir few"]
        for d in self.drafts:
            text = " ".join(t["text"] for t in d["turns"])
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, text)
            self.assertNotRegex(json.dumps(d, ensure_ascii=False), r"(?i)TODO|TBD|placeholder|faulty form|malformed|incoherent|نامعیار|معیوب|خطای منبع")

    def test_studio_short_source_preserved_other_eleven_meet_minimum(self):
        with self.assertRaisesRegex(InvalidDraft, "turn count outside accepted range"):
            validate(self.drafts[0], studio=True)
        for d in self.drafts[1:]:
            validate(d, studio=True)

    def test_source_translation_coverage_and_evidence_mutations_are_rejected(self):
        with self.assertRaisesRegex(InvalidDraft, "differs from source"):
            validate(self.draft(), "Reza: Wrong text.")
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
            self.assertEqual(main(["--language", "tr", "--category", "10", "--require-complete"]), 0)
        self.assertIn("12/12 drafts; 0 remaining; 0 errors", out.getvalue())
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["--language", "tr", "--category", "10", "--require-complete", "--studio"]), 1)
        self.assertIn("12/12 drafts; 0 remaining; 1 errors", out.getvalue())
        self.assertIn("turn count outside accepted range", err.getvalue())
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
