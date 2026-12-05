"""Turkish chapter 09: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "09 - حمل‌ونقل شهری"
TURN_COUNTS = [10, 12, 12, 12, 12, 12, 12, 14, 12, 12, 14, 16]
GENDERS = [
    ["woman", "man"], ["woman", "man"], ["man", "woman"], ["man", "woman"],
    ["woman", "man"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
]
SOURCE_HASHES = {
    "01": "07e84b428a4e9b8e0888c9b9549b8b0e70e612448b5dc54d6d21154b92dc2869",
    "02": "fb59f9a18b3632fa2ccdcdbe4e261831eddb84099c3065287538016ef3aa2417",
    "03": "dc9f207380f8dc67f47b558907f08936decea247b2986dde62faf0c06f4ce4e4",
    "04": "e00f24a2bbd17e7c93785a768225581e0a7fa24ae24e3e783fb3396a7277f9be",
    "05": "f3d06bc39f9075fbd4296dc62730064806ff58f66a2719306b44ef9e1acef6e9",
    "06": "1f93118184f9100d268b358df371891cbee83adaedfcc5dee338a804ae074f7e",
    "07": "02c622bdb3d8ecb9b5319ecedaea88b78cc4b09081f59fc7b33a7656abb567b3",
    "08": "03ae921cc613a5ad22b24ec88dff52861fe81ee1b9388c2d2cd4f9a4fbae1065",
    "09": "a3c8ab8a812cf7ccac57b0679e431b3a84a0f95640b435b03e8ea32ef8d2d480",
    "10": "4163ae9bfefcb7beb8bf887ef2558f0b8abcd0d9eb6a9664bdd80cf61e1b6356",
    "11": "47848e4e805ba3c3f81fa3a5ab79a4d200291ac576cc7b8c01faebe90017c3be",
    "12": "dfa0b57536ad772c68396c6dbc034f06887b88f8458743cb1b6f2444397a86dd"
}


class TurkishCityTransportTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t09-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 97}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("city-transport", "tr", "tr-TR"))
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
        for key, vowel in (("sınırına", "ɯ"), ("sürer", "y"), ("dört", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("olduğunu", "doğru", "bağlı"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_bus_fare_and_center_arrival_not_meeting_arrival(self):
        self.assertEqual(self.answer(1, 1), "A one-euro ticket to the center; they have reached the center stop")
        self.assertIn("bu yolculuk için bir avro", self.text(1))
        self.assertIn("merkeze geldik", self.text(1))
        self.assertEqual(self.answer(1, 5), "Whether the passenger made the meeting on time")

    def test_bus_duration_depends_on_traffic(self):
        self.assertEqual(self.answer(1, 2), "About twenty minutes depending on traffic")
        self.assertIn("Trafiğe göre yaklaşık yirmi dakika", self.text(1))
        self.assertEqual(self.gloss(1, 8, "hafif"), "light (of traffic)")

    def test_bus_faster_is_usual_not_universal(self):
        self.assertIn("It usually avoids", self.answer(1, 3))
        self.assertIn("ama süre değişebilir", self.text(1))
        self.assertNotIn("en hızlı yol", self.text(1))

    def test_bus_meeting_in_twenty_minutes_no_guarantee(self):
        self.assertEqual(self.answer(1, 4), "In twenty minutes; no punctuality guarantee")
        self.assertIn("zamanında varmayı garanti edemem", self.text(1))

    def test_airport_destination_not_flight_completion(self):
        self.assertEqual(self.answer(2, 1), "Airport; they have reached its entrance")
        self.assertEqual(self.answer(2, 5), "That the traveler caught or boarded the flight")
        self.assertIn("havalimanı girişine geldik", self.text(2))

    def test_airport_forty_minute_drive_ninety_to_flight(self):
        self.assertEqual(self.answer(2, 2), "About forty minutes driving; an hour and a half until the flight")
        self.assertIn("havalimanındaki işlemler de zaman alır", self.text(2))
        self.assertIn("Uçuşa yetişmenizi garanti edemem", self.text(2))

    def test_airport_fixed_twenty_only_this_trip(self):
        self.assertEqual(self.answer(2, 3), "Fixed twenty euros, no extras, for this trip")
        self.assertIn("Bu yolculuk için sabit ücret yirmi avro", self.text(2))

    def test_airport_obeys_speed_and_one_suitcase_in_trunk(self):
        self.assertEqual(self.answer(2, 4), "Driver obeys speed limit; one suitcase is in the trunk")
        self.assertIn("hız sınırına da uyarım", self.text(2))
        self.assertIn("valiz bagajda", self.text(2))
        self.assertEqual(self.gloss(2, 10, "doğru"), "toward")
        self.assertEqual(self.gloss(2, 1, "beni"), "me (object)")

    def test_train_three_oclock_not_three_hour_duration(self):
        self.assertEqual(self.answer(3, 1), "Three in the afternoon, second class")
        self.assertIn("Öğleden sonra üçteki tren", self.text(3))
        self.assertNotIn("Üç saatlik", self.text(3))
        self.assertIn("three o'clock", self.drafts[2]["turns"][10]["translation"]["en"])

    def test_train_departure_times_and_four_hour_duration(self):
        self.assertEqual(self.answer(3, 2), "Ten thirty morning, three afternoon, and six evening")
        self.assertEqual(self.answer(3, 3), "About four hours")
        self.assertIn("sabah on otuzda", self.text(3))
        self.assertIn("akşam altıda", self.text(3))

    def test_train_numbered_seats_and_selection_pending(self):
        self.assertEqual(self.answer(3, 4), "Numbered; an available seat is selected during purchase")
        self.assertIn("koltuklar numaralı", self.text(3))
        self.assertIn("koltuk seçimini şimdi yapalım", self.text(3))
        self.assertEqual(self.gloss(3, 8, "uygun"), "available; suitable for selection")

    def test_train_second_eight_first_twelve_not_completed_payment(self):
        self.assertEqual(self.answer(3, 5), "Eight euros; ticket being prepared with seat selection still pending")
        self.assertIn("ikinci sınıf sekiz avro, birinci sınıf on iki avro", self.text(3))
        self.assertIn("bileti hazırlıyorum", self.text(3))

    def test_pass_metro_only_not_bus_or_all_transport(self):
        self.assertEqual(self.answer(4, 1), "Metro in this system, not buses")
        self.assertIn("bu sistemdeki bütün metro hatlarında sınırsız", self.text(4))
        self.assertIn("otobüs için ayrı bilet veya abonman gerekiyor", self.text(4))

    def test_pass_counter_or_machine_reload_same_card(self):
        self.assertEqual(self.answer(4, 2), "Counter or machine beside entrance; reloadable card")
        self.assertIn("her ay aynı karta yükleyebilirsiniz", self.text(4))
        self.assertIn("girişin yanındaki bilet makinesinden", self.text(4))

    def test_pass_forty_and_personal_id(self):
        self.assertEqual(self.answer(4, 3), "Forty euros; ID for personal registration")
        self.assertEqual(self.gloss(4, 10, "adınıza"), "in your name")
        self.assertIn("kimlik belgenizi getirin", self.text(4))

    def test_pass_calendar_month_not_rolling_thirty_days(self):
        self.assertEqual(self.answer(4, 4), "First through last day of the relevant calendar month, not thirty days from purchase")
        self.assertIn("takvim ayının ilk gününden son gününe kadar", self.text(4))
        self.assertIn("satın aldığınız günden itibaren otuz gün değil", self.text(4))

    def test_pass_future_check_not_already_bought_or_activated(self):
        self.assertEqual(self.answer(4, 5), "No; he plans to go to the counter and check terms")
        self.assertIn("gişeye gidip koşulları kontrol edeceğim", self.text(4))

    def test_transfer_three_red_four_green_and_internal_meydan(self):
        self.assertEqual(self.answer(5, 1), "Three red stops to Meydan, then four green to Üniversite")
        self.assertEqual(self.answer(5, 2), "Inside Meydan without exiting gates; a different platform")
        self.assertIn("Meydan istasyonunda yeşil hatta geçin", self.text(5))
        self.assertIn("peron farklı", self.text(5))
        self.assertEqual(self.gloss(5, 2, "hatta"), "onto the line (dative of hat)")

    def test_transfer_ticket_validity_scoped_to_this_journey(self):
        self.assertEqual(self.answer(5, 3), "One ticket for this trip; stay within validity")
        self.assertIn("biletin geçerlilik süresini aşmayın", self.text(5))

    def test_transfer_waiting_varies_twenty_five_minute_estimate(self):
        self.assertEqual(self.answer(5, 4), "About twenty-five minutes, varying with waiting")
        self.assertEqual(self.gloss(5, 10, "bekleme"), "waiting")

    def test_transfer_follow_signs_and_platform_direction(self):
        self.assertEqual(self.answer(5, 5), "Green-line signs and direction on the platform")
        self.assertIn("gideceğiniz yönü de perondaki tabeladan kontrol edin", self.text(5))
        self.assertEqual(self.gloss(5, 4, "edin"), "do; with takip: follow")

    def test_cycling_conditional_commute_and_no_purchase(self):
        self.assertEqual(self.answer(6, 1), "Reza commutes in suitable weather; Laila will try first and has not bought one")
        self.assertIn("Hava uygunsa işe bisikletle giderim", self.text(6))
        self.assertIn("henüz bisiklet almadım", self.text(6))

    def test_cycling_riverside_path_still_watch_junctions(self):
        self.assertEqual(self.answer(6, 2), "The riverside cycle path while watching junctions")
        self.assertIn("kavşaklara dikkat ediyorum", self.text(6))
        self.assertNotIn("en güvenli yol bu", self.text(6))

    def test_cycling_helmet_lights_rules_do_not_remove_all_risk(self):
        self.assertEqual(self.answer(6, 3), "They are used or checked, but do not remove all risk")
        self.assertIn("kask takıyorum", self.text(6))
        self.assertIn("bunlar riski tamamen kaldırmıyor", self.text(6))

    def test_cycling_size_brakes_safe_practice_not_obligation(self):
        self.assertEqual(self.answer(6, 4), "Size, brakes, quiet route; practice in a safe place")
        self.assertEqual(self.answer(6, 5), "A completed purchase or obligation to buy")
        self.assertIn("hemen almak zorunda değilsin", self.text(6))
        self.assertEqual(self.gloss(6, 6, "boş"), "free (of time)")

    def test_delayed_bus_twenty_minutes_taxi_five_estimate_not_arrived(self):
        self.assertEqual(self.answer(7, 1), "The requested taxi, which has not arrived")
        self.assertEqual(self.answer(7, 2), "Twenty bus delay; five taxi estimate")
        self.assertIn("tahmini beş dakika", self.text(7))
        self.assertIn("taksi henüz gelmedi", self.text(7))

    def test_bus_app_possibly_stale_not_proof_of_breakdown(self):
        self.assertEqual(self.answer(7, 3), "A definite breakdown or definite arrival time")
        self.assertIn("bilgi eski olabilir", self.text(7))
        self.assertIn("bozulduğunu kesin göstermez", self.text(7))
        self.assertEqual(self.gloss(7, 6, "eski"), "old; stale (of information)")

    def test_bus_alternative_crossing_and_safe_wait(self):
        self.assertEqual(self.answer(7, 4), "Use the crossing to the taxi rank; wait in a safe place")
        self.assertIn("Yaya geçidinden", self.text(7))
        self.assertNotIn("tek yol", self.text(7))

    def test_bus_possible_meeting_lateness_and_future_notification(self):
        self.assertEqual(self.answer(7, 5), "No punctuality guarantee; Niloufar plans to report possible lateness")
        self.assertIn("geç kalabileceğimi de haber vereceğim", self.text(7))
        self.assertIn("garanti edemeyiz", self.text(7))

    def test_lost_bag_contents_not_yet_recovered(self):
        self.assertEqual(self.answer(8, 1), "Bag with keys, wallet, work papers; not found yet")
        self.assertIn("Anahtarlarım, cüzdanım ve iş evraklarım", self.text(8))
        self.assertIn("henüz bulunmadı", self.text(8))
        self.assertEqual(self.gloss(8, 1, "bıraktım"), "I left behind")

    def test_lost_bag_company_known_vehicle_not_noted_call_already_done(self):
        self.assertEqual(self.answer(8, 2), "Company name, not vehicle number; called the company")
        self.assertIn("araç numarasını not etmedim", self.text(8))
        self.assertIn("Aradım, kaydı", self.text(8))
        self.assertEqual(self.gloss(8, 4, "ara"), "call (informal imperative)")
        self.assertEqual(self.gloss(8, 5, "söylediler"), "they said")

    def test_lost_bag_update_within_hour_not_return_guarantee(self):
        self.assertEqual(self.answer(8, 3), "Status-update call, not guaranteed bag return")
        self.assertIn("Bir saat içinde durum bilgisiyle geri arayacaklarını", self.text(8))
        self.assertIn("bu henüz çantanın bulunduğu anlamına gelmiyor", self.text(8))

    def test_lost_bag_office_home_twenty_minutes_and_conditional_collection(self):
        self.assertEqual(self.answer(8, 4), "Office to home, about twenty minutes")
        self.assertEqual(self.answer(8, 5), "Confirm collection if found; contact bank officially if needed")
        self.assertIn("Çanta bulunursa", self.text(8))
        self.assertIn("bankanla resmî kanaldan görüş", self.text(8))
        self.assertEqual(self.gloss(8, 4, "saat"), "time of day")

    def test_rental_correct_person_title_and_completed_rental_not_outing(self):
        self.assertEqual(self.drafts[8]["title"]["fa"], "ماشین کرایه‌ای رضا")
        self.assertEqual(self.drafts[8]["speakers"][0]["name"], "Reza")
        self.assertEqual(self.answer(9, 1), "Car rented; joint outing still planned and weather-dependent")
        self.assertIn("araba kiraladım", self.text(9))

    def test_rental_mountain_hour_and_half_estimate_subject_to_weather(self):
        self.assertEqual(self.answer(9, 2), "Mountain area; about one and a half hours depending on weather and traffic")
        self.assertIn("Trafiğe ve havaya göre yaklaşık bir buçuk saat", self.text(9))
        self.assertIn("yola çıkmadan hava durumunu kontrol edelim", self.text(9))

    def test_rental_reza_rental_and_fuel_sara_water(self):
        self.assertEqual(self.answer(9, 3), "Reza rental and fuel; Sara some water")
        self.assertIn("Kirayı ve yakıtı ben karşılayacağım", self.text(9))
        self.assertIn("sen sadece biraz su getir", self.text(9))

    def test_rental_return_by_sunday_evening_exact_terms_pending(self):
        self.assertEqual(self.answer(9, 4), "By Sunday evening; exact time and fuel condition still to be checked in contract")
        self.assertIn("kesin saati ve yakıt koşulunu sözleşmeden kontrol edeceğim", self.text(9))
        self.assertEqual(self.gloss(9, 9, "pazar"), "Sunday")

    def test_rental_meeting_sunday_eight_at_rezas_home(self):
        self.assertEqual(self.answer(9, 5), "Sunday at eight in the morning at Reza's home")
        self.assertIn("pazar sabahı sekizde evinde buluşalım", self.text(9))
        self.assertEqual(self.gloss(9, 10, "evinde"), "at your home (informal)")

    def test_rental_checks_still_future_weather_conditional(self):
        self.assertEqual(self.answer(9, 6), "All rental and weather checks and the trip are complete")
        self.assertIn("hava uygun olmazsa yeniden düşünürüz", self.text(9))
        self.assertIn("kiralama koşullarını kontrol edeceğim", self.text(9))

    def test_reprint_same_ticket_free_after_record_check(self):
        self.assertEqual(self.answer(10, 1), "After booking check, the same ticket is reprinted free and ready")
        self.assertIn("Kaydı buldum", self.text(10))
        self.assertIn("yeni yolculuk satın almıyorsunuz", self.text(10))
        self.assertEqual(self.gloss(10, 4, "kaydı"), "the record (object)")

    def test_reprint_passport_not_universal_eligibility(self):
        self.assertEqual(self.answer(10, 2), "Used with a booking check, not a guarantee to print any ticket")
        self.assertIn("yeniden basım mümkün mü bakalım", self.text(10))

    def test_reprint_one_minute_not_five_to_departure_or_boarding(self):
        self.assertEqual(self.answer(10, 3), "About one minute for printing; five until train departure")
        self.assertIn("Yaklaşık bir dakika", self.text(10))
        self.assertIn("Tren beş dakika sonra kalkıyor", self.text(10))

    def test_reprint_gate_left_and_ready_ticket_not_boarded(self):
        self.assertEqual(self.answer(10, 4), "On the left; gate closing time")
        self.assertEqual(self.answer(10, 6), "Whether Hossein actually made and boarded the train")
        self.assertIn("Biletiniz hazır, kapı solunuzda", self.text(10))
        self.assertIn("yetişmeniz kapının kapanış saatine bağlı", self.text(10))

    def test_reprint_digital_copy_conditional_on_this_service(self):
        self.assertEqual(self.answer(10, 5), "If accepted on this service; conditions should be checked")
        self.assertIn("Dijital kopya bu seferde kabul ediliyorsa", self.text(10))
        self.assertEqual(self.gloss(10, 10, "seferde"), "on this service; scheduled journey")

    def test_collision_teams_arrived_injury_outcome_unknown(self):
        self.assertEqual(self.answer(11, 1), "Two vehicles collided; teams arrived, but injury outcomes are unknown")
        self.assertIn("Ekipler olay yerine ulaştı", self.text(11))
        self.assertIn("sonucu henüz bilmiyorum", self.text(11))

    def test_collision_location_and_observational_limits(self):
        self.assertEqual(self.answer(11, 2), "Park and Okul junction; one seems injured and interiors are not fully visible")
        self.assertIn("Park Caddesi ile Okul Sokağı kavşağı", self.text(11))
        self.assertIn("bir kişi yaralanmış gibi", self.text(11))
        self.assertIn("araçların içini tam göremiyorum", self.text(11))

    def test_collision_do_not_approach_or_direct_traffic(self):
        self.assertEqual(self.answer(11, 3), "Stay safe away from traffic, do not approach or stop traffic herself")
        self.assertIn("trafiği kendiniz durdurmaya çalışmayın", self.text(11))
        self.assertIn("resmî talimatları izleyin", self.text(11))
        self.assertIn("araçlara yaklaşmadım", self.text(11))
        self.assertIn("Yaralıyı hareket ettirmiyorum", self.text(11))

    def test_collision_blue_car_white_truck_cause_unknown(self):
        self.assertEqual(self.answer(11, 4), "Blue car and white truck in the junction; cause unknown")
        self.assertIn("çarpışmanın nedenini bilmiyorum", self.text(11))
        self.assertEqual(self.gloss(11, 8, "araçları"), "the vehicles (object)")

    def test_collision_dispatch_then_arrival_do_not_block_responders(self):
        self.assertEqual(self.answer(11, 5), "Dispatch first, arrival later; witness must not block access")
        self.assertIn("Ekip yönlendirildi", self.text(11))
        self.assertIn("girişlerini engellemeyin", self.text(11))
        self.assertEqual(self.gloss(11, 10, "yerine"), "to the place (with olay: to the scene)")

    def test_collision_hope_not_treatment_or_cause_confirmation(self):
        self.assertEqual(self.answer(11, 6), "Everyone is unharmed and the collision cause is known")
        self.assertIn("Umarım herkes gerekli yardımı alır", self.text(11))
        self.assertEqual(self.gloss(11, 13, "alır"), "receives (help)")

    def test_reroute_arrival_confirmed_but_congestion_cause_unknown(self):
        self.assertEqual(self.answer(12, 1), "After rerouting they arrive on time, but the original congestion cause is unknown")
        self.assertIn("Ulaştık, randevu saatinden önce buradayız", self.text(12))
        self.assertIn("yoğunluğun nedenini hâlâ bilmiyoruz", self.text(12))

    def test_reroute_half_hour_elapsed_does_not_prove_crash(self):
        self.assertEqual(self.answer(12, 2), "They have been in traffic half an hour; stopping alone proves no crash")
        self.assertIn("Yarım saattir", self.text(12))
        self.assertIn("tek başına kaza olduğunu kanıtlamaz", self.text(12))

    def test_reroute_passenger_checks_driver_focuses_legal_safe_turn(self):
        self.assertEqual(self.answer(12, 3), "Passenger checks; driver turns subject to signs, permission, and safety")
        self.assertIn("Ben yolcuyum", self.text(12))
        self.assertIn("sen yola odaklan", self.text(12))
        self.assertIn("Dönüşe izin varsa", self.text(12))
        self.assertIn("Güvenli olduğunda sinyal verip dönüyorum", self.text(12))

    def test_reroute_narrow_street_pedestrians_and_parked_cars(self):
        self.assertEqual(self.answer(12, 4), "Pedestrians, parked vehicles, and people emerging")
        self.assertIn("araç aralarından biri çıkabilir", self.text(12))
        self.assertIn("acele etmeyeceğim", self.text(12))
        self.assertEqual(self.gloss(12, 8, "et"), "do; with dikkat: pay attention")
        self.assertEqual(self.gloss(12, 7, "açık"), "open; unobstructed")
        self.assertEqual(self.gloss(12, 8, "dar"), "narrow")

    def test_reroute_unmeasured_saving_not_always_fastest(self):
        self.assertEqual(self.answer(12, 5), "Measured time savings or universal route superiority")
        self.assertEqual(self.answer(12, 6), "They arrived on time, but savings are unmeasured and the congestion cause unknown")
        self.assertIn("ne kadar zaman kazandığımızı ölçmedik", self.text(12))
        self.assertIn("tek bir rota hep en iyi değildir", self.text(12))
        self.assertIn("güvenlik süre kazanmaktan daha önemli", self.text(12))

    def test_no_known_faulty_forms_or_live_editorial_placeholders(self):
        bad = ["airport'a", "bagaj katta", "neyi sürer", "Express", "Üç saatlik tren",
               "aylık geçiş", "kimlik belge ", "aylık geçiti", "kaska takıyorum", "sürüşümi",
               "taxi", "durakda", "varaacağız", "taksi'de", "taksi'yi", "taksi'dedir",
               "Rahatlatdığınız", "hangi yoldan giderse"]
        for d in self.drafts:
            text = " ".join(t["text"] for t in d["turns"])
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, text)
            self.assertNotRegex(json.dumps(d, ensure_ascii=False), r"(?i)TODO|TBD|placeholder|faulty form|malformed|incoherent|نامعیار|معیوب|خطای منبع")

    def test_all_chapter_dialogues_meet_studio_minimum(self):
        for d in self.drafts:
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
            self.assertEqual(main(["--language", "tr", "--category", "09", "--require-complete"]), 0)
        self.assertIn("12/12 drafts; 0 remaining; 0 errors", out.getvalue())
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["--language", "tr", "--category", "09", "--require-complete", "--studio"]), 0)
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
