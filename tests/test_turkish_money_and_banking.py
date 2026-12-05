"""Turkish chapter 08: synchronized teaching and reviewed contextual distinctions."""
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

CHAPTER = TURKISH / "08 - پول و بانک"
TURN_COUNTS = [10, 12, 13, 12, 14, 12, 12, 14, 14, 16, 16, 16]
GENDERS = [
    ["man", "woman"], ["woman", "man"], ["man", "woman"], ["woman", "man"],
    ["man", "woman"], ["man", "woman"], ["woman", "man"], ["man", "woman"],
    ["woman", "man"], ["woman", "man"], ["man", "woman"], ["woman", "man"],
]
SOURCE_HASHES = {
    "01": "cc94a657bb813bd0c1a6c474163ea105a4c61bd319f667214fc6e2cc244bb039",
    "02": "d2cb6e69105ded371004db9452eb0279d57584052dad1eef909b9f2f71692cfb",
    "03": "a8819df0f86ca916cba674569186280908ad758e22ad6c6285c41050afbc4aa6",
    "04": "8dd04744a7d0c6c5c1b92d0ff5e37aa60f21ba473671bf1251fc0456ce4820ff",
    "05": "3016f02832525fd93f59667557da389e03790c82a63698cc3202baa930ec02b3",
    "06": "582c05af0926bcdab881457f03ef649617ef4e9fe7ab2bc069d30d51c458eb06",
    "07": "c6735e8bd15b4082d75f56807c0e34f85c2c17f414baa725fc59a126a90c1dd7",
    "08": "06394562ddd08f706a4c901403535788334309a87451f20f5021de07a664f4da",
    "09": "16dc934c115027cf1d3ca2da8cca2d66379cd85d09e1b2ca8b122b2505f56d7d",
    "10": "38a51b6b9bfd4eccdd80c8767120f4a31708aa35b715924ed6d230ce0ab015cd",
    "11": "08a4fb3c6dd7c18f35c4d0e62e4c0e25d45340aed3b117d1f0d8a4920f8a43eb",
    "12": "7a333087e5b8d58321d06f622c18382ddd9c6162d38265d5d77a97afa2b5d15d"
}


class TurkishMoneyAndBankingTests(unittest.TestCase):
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
            self.assertEqual(d["dialogueId"], f"tr-t08-s{n:02}")
            self.assertEqual(d["level"], cells[f"H{n + 85}"])
            self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("money-and-banking", "tr", "tr-TR"))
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
        for key, vowel in (("sınır", "ɯ"), ("yüz", "y"), ("görünüyor", "ø"), ("iki", "i")):
            self.assertIn(vowel, entries[key]["ipa"])
        for key in ("olacağını", "doğru", "olduğu"):
            self.assertNotIn("ɡ", entries[key]["ipa"])
        for d in self.drafts:
            for item in d["learning"]["words"] + d["learning"]["phrases"]:
                self.assertRegex(item["pronunciation"]["faReading"], r"[\u0600-\u06ff]")
                self.assertNotRegex(item["pronunciation"]["ipa"], r"[çğışüöİĞŞÜÖÇ']")

    def test_exchange_direction_rate_and_payout(self):
        self.assertEqual(self.answer(1, 1), "One hundred dollars for ninety euros")
        self.assertEqual(self.answer(1, 2), "Ninety euro cents per dollar; no commission")
        self.assertIn("Doları avroya çevirmek", self.text(1))
        self.assertIn("doksan avro senti", self.text(1))
        self.assertIn("İşlemi tamamladım, doksan avro", self.text(1))

    def test_exchange_limit_not_selected_amount_and_passport_only_this_transaction(self):
        self.assertEqual(self.answer(1, 3), "Limit five hundred dollars; chosen amount one hundred dollars")
        self.assertEqual(self.answer(1, 4), "Passport; sufficient for this transaction")
        self.assertIn("sınır beş yüz dolar", self.text(1))
        self.assertIn("Bu işlem için yeterli", self.text(1))
        self.assertEqual(self.gloss(1, 6, "yüz"), "hundred")
        self.assertEqual(self.gloss(1, 9, "yüz"), "hundred")
        self.assertEqual(self.gloss(1, 5, "sınır"), "limit")

    def test_exchange_rate_not_universal_or_live_market_claim(self):
        self.assertEqual(self.answer(1, 5), "No; rates can differ")
        self.assertIn("Kurlar değişebilir", self.text(1))
        self.assertIn("bu işlem için komisyon yok", self.text(1))
        self.assertNotIn("resmî kurdur", self.text(1))
        self.assertNotIn("daha iyi", self.text(1))
        self.assertIn("not a live market rate", self.drafts[0]["learning"]["grammar"][1]["explanation"]["en"])

    def test_account_application_not_open_or_ready(self):
        self.assertEqual(self.answer(2, 1), "She is starting an application; the account is not open yet")
        self.assertIn("hesap henüz açılmadı", self.text(2))
        self.assertIn("inceleme tamamlanınca haber vereceğiz", self.text(2))
        self.assertNotIn("birkaç dakika", self.text(2))

    def test_account_documents_starting_point_not_exhaustive(self):
        self.assertEqual(self.answer(2, 2), "They are a starting point; more may be requested")
        self.assertIn("ek belge istenebilir", self.text(2))
        self.assertNotIn("bu kadar", self.text(2))
        self.assertEqual(self.gloss(2, 3, "hesabı"), "the account (object)")

    def test_account_minimum_opening_deposit_and_conditional_student_waiver(self):
        self.assertEqual(self.answer(2, 3), "No minimum opening deposit for this account; monthly waiver depends on student conditions")
        self.assertIn("asgari açılış tutarı yok", self.text(2))
        self.assertIn("öğrenci koşulları sağlanırsa aylık ücret yok", self.text(2))
        self.assertIn("vadesiz öğrenci hesabını", self.text(2))
        self.assertNotIn("çağrı hesabı", self.text(2))
        self.assertEqual(self.gloss(2, 3, "yatırmam"), "my depositing")

    def test_account_card_first_year_tariff_activation_and_app_access(self):
        self.assertEqual(self.answer(2, 4), "Free first year; later fees in tariff; activation required")
        self.assertEqual(self.answer(2, 5), "After access is enabled; transfer conditions must also be checked")
        self.assertIn("kullanmadan önce etkinleştirmeniz gerekir", self.text(2))
        self.assertIn("erişiminiz açıldıktan sonra", self.text(2))
        self.assertEqual(self.gloss(2, 10, "açıldıktan"), "after being enabled (with sonra)")
        self.assertEqual(self.gloss(2, 12, "vereceğiz"), "we will give; with haber: we will notify")

    def test_atm_retained_card_blocked_replacement_pending(self):
        self.assertEqual(self.answer(3, 1), "ATM retained the card; it is blocked and the new one has not arrived")
        self.assertIn("ATM kartımı alıkoydu", self.text(3))
        self.assertIn("Uygulamadan bloke ettim", self.text(3))
        self.assertIn("yeni kartı bekleyeceğim", self.text(3))
        self.assertEqual(self.gloss(3, 3, "ettim"), "I did; with bloke: I blocked")

    def test_atm_official_channels_and_no_tampering_or_secret_sharing(self):
        self.assertEqual(self.answer(3, 2), "Official bank app or line; report ATM location")
        self.assertIn("resmî uygulamasından", self.text(3))
        self.assertIn("makineye müdahale etmeyin", self.text(3))
        self.assertIn("PIN veya tek kullanımlık kod paylaşmayın", self.text(3))
        self.assertEqual(self.gloss(3, 11, "çalışmalı"), "should try; with mıyım: should I try?")
        self.assertEqual(self.gloss(3, 12, "etmeyin"), "do not do; with müdahale: do not tamper")

    def test_atm_blocking_not_reversal_or_guarantee_of_safety(self):
        self.assertEqual(self.answer(3, 3), "No; it reduces risk and unfamiliar transactions must be reported")
        self.assertIn("önceki işlemleri geri almaz", self.text(3))
        self.assertIn("tanımadığınız işlemleri bildirin", self.text(3))
        self.assertNotIn("tamamen güvenli", self.text(3))

    def test_atm_estimated_three_to_five_business_days_and_specific_waiver(self):
        self.assertEqual(self.answer(3, 4), "Estimated three to five business days; free for this application")
        self.assertIn("tahmini üç ila beş iş gününde", self.text(3))
        self.assertIn("kesin tarih değil", self.text(3))
        self.assertIn("Bu başvuruda yeni kart ücretsiz", self.text(3))
        self.assertEqual(self.gloss(3, 5, "gelir"), "arrives; comes")
        self.assertEqual(self.gloss(3, 6, "tarih"), "date")

    def test_atm_account_access_is_separate_and_conditional(self):
        self.assertEqual(self.answer(3, 5), "Check account access separately; do not tamper or share codes")
        self.assertIn("Hesabınızın durumuna göre", self.text(3))
        self.assertIn("erişimi ayrıca kontrol edelim", self.text(3))

    def test_fees_no_monthly_fee_does_not_make_every_transaction_free(self):
        self.assertEqual(self.answer(4, 1), "No monthly fee does not mean all transactions are free")
        self.assertIn("aylık ücret olmaması", self.text(4))
        self.assertIn("her işlemin ücretsiz olduğu anlamına gelmiyor", self.text(4))
        self.assertEqual(self.gloss(4, 11, "olduğu"), "that it is")

    def test_fees_minimum_balance_and_low_balance_absent_for_this_account(self):
        self.assertEqual(self.answer(4, 2), "This account has neither")
        self.assertIn("Asgari bakiye veya düşük bakiye ücreti", self.text(4))
        self.assertIn("Bu hesapta ikisi de yok", self.text(4))

    def test_fees_own_atm_free_other_atm_may_charge_check_before_confirming(self):
        self.assertEqual(self.answer(4, 3), "May have fees; check the screen before confirming")
        self.assertIn("Kendi ATM'lerimizde bu çekimler ücretsiz", self.text(4))
        self.assertIn("onaylamadan önce ekrana bakın", self.text(4))
        self.assertNotIn("avro", self.text(4))
        self.assertEqual(self.gloss(4, 5, "çekersem"), "if I withdraw")

    def test_fees_ten_domestic_per_month_then_tariff(self):
        self.assertEqual(self.answer(4, 4), "First ten domestic transfers monthly for this account")
        self.assertIn("ayda ilk on yurt içi transfer ücretsiz", self.text(4))
        self.assertIn("sonrası tarifeye göre ücretli", self.text(4))
        self.assertEqual(self.gloss(4, 7, "içi"), "inside; with yurt: domestic")

    def test_fees_included_app_access_not_waiver_of_transaction_fee(self):
        self.assertEqual(self.answer(4, 5), "A possible transaction fee")
        self.assertIn("Erişim bu hesaba dahil", self.text(4))
        self.assertIn("işlemin ücreti ayrıca geçerli olabilir", self.text(4))
        self.assertEqual(self.gloss(4, 10, "hesaba"), "to the account")
        self.assertNotIn("açamadan", self.text(4))

    def test_lost_card_blocking_and_request_not_delivery(self):
        self.assertEqual(self.answer(5, 1), "Lost card; blocking and new-card request recorded")
        self.assertIn("Yeni kart talebinizi kaydettim", self.text(5))
        self.assertIn("tahmini birkaç iş günü", self.text(5))
        self.assertNotIn("kartınız geldi", self.text(5))

    def test_lost_card_account_access_and_found_card_not_immediate_reuse(self):
        self.assertEqual(self.answer(5, 2), "No; access depends on account status")
        self.assertEqual(self.answer(5, 3), "Check with the bank before reuse; it may be cancelled")
        self.assertIn("kart iptal edilmiş olabilir", self.text(5))
        self.assertEqual(self.gloss(5, 6, "açık"), "enabled; available")

    def test_lost_card_pre_block_dispute_not_automatic_refund(self):
        self.assertEqual(self.answer(5, 4), "Report promptly; outcome and rights depend on review and local rules")
        self.assertIn("otomatik sonuç sözü veremem", self.text(5))
        self.assertIn("yerel kurallara ve duruma bağlı", self.text(5))
        self.assertEqual(self.gloss(5, 10, "iade"), "refund")

    def test_lost_card_local_police_process_and_never_share_codes(self):
        self.assertEqual(self.answer(5, 5), "Follow local process and keep a report if required; share no PIN or code")
        self.assertIn("polis bildirimi gerekiyorsa", self.text(5))
        self.assertIn("kodunuzu kimseyle paylaşmayın", self.text(5))
        self.assertEqual(self.gloss(5, 12, "bildirimi"), "report (compound form with polis)")
        self.assertEqual(self.gloss(5, 13, "edeceğim"), "I will do; with takip: I will follow up")

    def test_transfer_to_mother_domestic_euros_not_yet_sent(self):
        self.assertEqual(self.answer(6, 1), "Euros to his mother in the same country; not sent yet")
        self.assertIn("İkimiz de aynı ülkedeyiz", self.text(6))
        self.assertIn("para henüz gönderilmedi", self.text(6))
        self.assertNotIn("kart numarasına", self.text(6))

    def test_transfer_estimate_and_fee_shown_before_sending(self):
        self.assertEqual(self.answer(6, 2), "Estimate on confirmation screen; timing and business days matter")
        self.assertEqual(self.answer(6, 3), "Fee and total before sending; app access differs from transfer fees")
        self.assertIn("onay ekranında göreceksiniz", self.text(6))
        self.assertIn("henüz bir işlem yapmadık", self.text(6))
        self.assertEqual(self.gloss(6, 4, "saat"), "time of day")

    def test_transfer_recipient_name_and_iban_not_pin_or_otp(self):
        self.assertEqual(self.answer(6, 4), "Recipient name and IBAN; not a PIN or one-time code")
        self.assertIn("alıcının adını ve IBAN bilgisini doğrulayın", self.text(6))
        self.assertIn("PIN veya tek kullanımlık kod istemeyin", self.text(6))
        self.assertEqual(self.gloss(6, 10, "ıban"), "IBAN; international bank account number")

    def test_transfer_whether_received_is_future_question_not_completion(self):
        self.assertEqual(self.answer(6, 5), "That money has now been sent or received")
        self.assertIn("ulaşıp ulaşmadığını soracağım", self.text(6))
        self.assertIn("bu hizmet hesabınızda açıksa", self.text(6))
        self.assertIn("dekontu saklayın", self.text(6))

    def test_budget_future_trial_no_measured_savings(self):
        self.assertEqual(self.answer(7, 1), "Review and try a plan; savings amount not known yet")
        self.assertIn("henüz ne kadar tasarruf edeceğimiz belli değil", self.text(7))
        self.assertNotIn("avro", self.text(7))
        self.assertEqual(self.gloss(7, 10, "belli"), "clear; with değil: unknown")

    def test_budget_large_items_small_unrecorded_spending_and_limit(self):
        self.assertEqual(self.answer(7, 2), "Rent, electricity, food, coffee, and snacks")
        self.assertEqual(self.answer(7, 3), "An eating-out limit while allowing essentials")
        self.assertIn("zorunlu ihtiyaçları da hesaba katalım", self.text(7))
        self.assertEqual(self.gloss(7, 4, "etmedim"), "I did not do; with not: I did not note")
        self.assertEqual(self.gloss(7, 7, "hesaba"), "into account (with katmak: take into account)")

    def test_budget_automatic_saving_keeps_money_for_payments_and_no_blame(self):
        self.assertEqual(self.answer(7, 4), "Suitable amount with enough left for payments")
        self.assertEqual(self.answer(7, 5), "No; understand spending and adjust through monthly review")
        self.assertIn("ödemelere yetecek para kalmalı", self.text(7))
        self.assertIn("amaç kendimizi suçlamak değil", self.text(7))
        self.assertNotRegex(self.text(7), r"\b(?:yazın|sizin|harcayınız)\b")

    def test_loan_research_not_chosen_approved_or_signed(self):
        self.assertEqual(self.answer(8, 1), "Research and collecting offers; no selection or signing")
        self.assertIn("henüz bir kredi seçmedim", self.text(8))
        self.assertIn("onay veya uygunluk garantisi vermiyoruz", self.text(8))
        self.assertIn("bugün sözleşme imzalamıyoruz", self.text(8))

    def test_loan_two_hundred_monthly_five_thousand_car_not_loan_amount_or_rate(self):
        self.assertEqual(self.answer(8, 2), "About two hundred euros monthly and five thousand euros car price")
        self.assertIn("iki yüz avro ayırabilirim diye düşünüyorum", self.text(8))
        self.assertIn("Araba yaklaşık beş bin avro", self.text(8))
        self.assertNotIn("yüzde", self.text(8))
        self.assertEqual(self.gloss(8, 3, "yüz"), "hundred")

    def test_loan_affordability_extra_costs_and_emergency_reserve(self):
        self.assertEqual(self.answer(8, 3), "Income, essential and unexpected costs, insurance, maintenance, and emergency reserve")
        self.assertIn("acil ihtiyaçlar için de pay bırakın", self.text(8))
        self.assertEqual(self.gloss(8, 4, "bakım"), "maintenance (of a vehicle)")

    def test_loan_comparable_offers_total_cost_and_early_payment_not_always_free(self):
        self.assertEqual(self.answer(8, 4), "Same amount and term, rate type, total repayment, fees, and terms")
        self.assertIn("aynı tutar ve vade", self.text(8))
        self.assertIn("erken ödeme her zaman ücretsiz değildir", self.text(8))
        self.assertIn("değişken faiz artarsa", self.text(8))
        self.assertEqual(self.gloss(8, 14, "sorun"), "ask (polite imperative)")
        self.assertEqual(self.answer(8, 5), "Loan approval and suitability are guaranteed")

    def test_dispute_discovery_today_recorded_yesterday_three_hundred_euros(self):
        self.assertEqual(self.answer(9, 2), "Noticed today; dated yesterday; three hundred euros")
        self.assertIn("Bugün fark ettim, tarih dün, tutar üç yüz avro", self.text(9))
        self.assertEqual(self.gloss(9, 3, "tarih"), "date")
        self.assertEqual(self.gloss(9, 3, "fark"), "notice (with etmek: notice)")

    def test_dispute_customer_has_card_shared_no_details_and_agent_requests_no_secret(self):
        self.assertEqual(self.answer(9, 3), "She has the card and has shared no details")
        self.assertIn("PIN veya kod söylemeyin", self.text(9))
        self.assertIn("bilgilerini de kimseyle paylaşmadım", self.text(9))
        self.assertIn("şüpheli bağlantılardan giriş yapmayın", self.text(9))

    def test_dispute_block_completed_not_refund_completed(self):
        self.assertEqual(self.answer(9, 1), "Card blocked; dispute/review unresolved and no refund made")
        self.assertEqual(self.answer(9, 6), "Blocking the card")
        self.assertIn("Kartı şimdi bloke ettim", self.text(9))
        self.assertIn("henüz iade yapılmadığını", self.text(9))
        self.assertIn("incelemenin sürdüğünü", self.text(9))
        self.assertEqual(self.gloss(9, 6, "ettim"), "I did; with bloke: I blocked")

    def test_dispute_provisional_and_final_may_differ_no_fixed_ten_days(self):
        self.assertEqual(self.answer(9, 4), "Local rules and transaction type matter; provisional and final decisions may differ")
        self.assertIn("geçici ve nihai karar farklı olabilir", self.text(9))
        self.assertNotIn("on gün", self.text(9))
        self.assertEqual(self.gloss(9, 7, "işler"), "works; operates")
        self.assertEqual(self.gloss(9, 8, "etkiler"), "affects")

    def test_dispute_official_channels_no_codes_monitor_and_keep_record(self):
        self.assertEqual(self.answer(9, 5), "Official channel, avoid suspicious links, share no codes, report other issues")
        self.assertIn("itiraz kaydını saklayın", self.text(9))
        self.assertIn("resmî kanaldan bildireceğiz", self.text(9))

    def test_savings_plan_not_investment_purchase(self):
        self.assertEqual(self.answer(10, 1), "Plan emergency savings; no investment chosen today")
        self.assertIn("bugün yatırım seçmedim", self.text(10))
        self.assertIn("erişilebilir bir acil durum birikimi planlayacağım", self.text(10))

    def test_savings_deposit_and_fund_not_same_low_risk_not_risk_free(self):
        self.assertEqual(self.answer(10, 2), "They differ; deposit protection is country-dependent and funds can lose value")
        self.assertIn("Mevduatla yatırım fonu aynı değil", self.text(10))
        self.assertIn("düşük risk de risksiz demek değildir", self.text(10))
        self.assertIn("fonlarda değer kaybı olabilir", self.text(10))
        self.assertNotIn("avro", self.text(10))

    def test_savings_diversification_not_eliminate_risk_and_emergency_guide_not_rule(self):
        self.assertEqual(self.answer(10, 3), "Eliminating loss risk completely")
        self.assertEqual(self.answer(10, 4), "A guide used by some; depends on income and circumstances")
        self.assertIn("üç ila altı aylık zorunlu gideri örnek alır", self.text(10))
        self.assertEqual(self.gloss(10, 10, "aylık"), "months of (in a three-to-six-month range)")
        self.assertEqual(self.gloss(10, 10, "alır"), "takes; with örnek: uses as a guide")

    def test_savings_compounding_not_guaranteed_cost_tax_inflation_and_past_results(self):
        self.assertEqual(self.answer(10, 5), "No; returns, costs, taxes, and inflation matter and past results are no guarantee")
        self.assertIn("geçmiş performans gelecek için garanti değildir", self.text(10))
        self.assertEqual(self.gloss(10, 11, "kazandırır"), "produces gains")
        self.assertEqual(self.gloss(10, 12, "geçmiş"), "past")

    def test_savings_documents_authorized_professional_and_reassess(self):
        self.assertEqual(self.answer(10, 6), "Read documents, seek authorized advice if needed, reassess as circumstances change")
        self.assertIn("yetkili bir uzmandan", self.text(10))
        self.assertIn("koşullarınız değiştikçe yeniden değerlendirin", self.text(10))

    def test_retirement_correct_person_title_and_no_transfer(self):
        self.assertEqual(self.drafts[10]["title"]["fa"], "نقشه بازنشستگی فرزاد")
        self.assertEqual(self.drafts[10]["speakers"][0]["name"], "Farzad")
        self.assertEqual(self.answer(11, 1), "Planning retirement; no transfer today and no guaranteed outcome")
        self.assertIn("bugün para aktarmıyorum", self.text(11))

    def test_retirement_pension_amount_start_and_adequacy_not_confirmed(self):
        self.assertEqual(self.answer(11, 2), "Expected amount and start date from official documents")
        self.assertIn("yeterli olacağından emin değilim", self.text(11))
        self.assertNotIn("yeterli olacağını emin", self.text(11))
        self.assertEqual(self.gloss(11, 3, "bekliyorum"), "I expect (a pension)")

    def test_retirement_scenarios_no_single_certain_savings_number(self):
        self.assertEqual(self.answer(11, 3), "Scenarios depend on costs, inflation, and retirement length")
        self.assertIn("farklı varsayımlarla senaryolar kurabiliriz", self.text(11))
        self.assertIn("tek bir kesin rakam yok", self.text(11))
        self.assertNotIn("avro", self.text(11))

    def test_retirement_risk_inflation_longevity_and_insurance_exclusions(self):
        self.assertEqual(self.answer(11, 4), "No; needs, horizon, inflation, and longevity risk matter too")
        self.assertEqual(self.answer(11, 5), "Coverage, exclusions, out-of-pocket costs; separate essentials and flexible goals")
        self.assertIn("uzun ömür riskini kaldırmaz", self.text(11))
        self.assertIn("sigorta her masrafı karşılamayabilir", self.text(11))
        self.assertEqual(self.gloss(11, 12, "esnek"), "flexible")

    def test_retirement_review_and_no_guaranteed_comfort(self):
        self.assertEqual(self.answer(11, 6), "Regular review as conditions change; planning helps but does not guarantee")
        self.assertIn("rahat bir emekliliği garanti etmez", self.text(11))
        self.assertEqual(self.gloss(11, 16, "etmez"), "does not do; with garanti: does not guarantee")

    def test_inflation_general_level_not_personal_basket_or_one_item(self):
        self.assertEqual(self.answer(12, 1), "Single-item versus general prices, slower inflation versus falling prices, nominal versus real")
        self.assertEqual(self.answer(12, 2), "It reflects her own basket and is not identical to the official rate")
        self.assertIn("genel fiyat düzeyindeki artıştır", self.text(12))
        self.assertIn("herkesin harcama sepeti farklı", self.text(12))

    def test_inflation_slowdown_not_necessarily_falling_prices(self):
        self.assertEqual(self.answer(12, 3), "Still rise, but more slowly")
        self.assertIn("enflasyon yavaşlasa bile fiyatlar düşmeyebilir", self.text(12))
        self.assertIn("daha yavaş artabilir", self.text(12))
        self.assertNotIn("mutlaka düşmez", self.text(12))

    def test_inflation_nominal_real_fees_tax_and_meaning_of_gelir(self):
        self.assertEqual(self.answer(12, 4), "Fees, taxes, and inflation affect the real outcome")
        self.assertIn("nominal olarak artması", self.text(12))
        self.assertEqual(self.gloss(12, 7, "gelir"), "means (with anlamına)")
        self.assertEqual(self.gloss(7, 9, "gelir"), "income")
        self.assertNotEqual(self.gloss(3, 5, "gelir"), self.gloss(7, 9, "gelir"))

    def test_inflation_personal_constraints_policies_and_institutions(self):
        self.assertEqual(self.answer(12, 5), "Individuals can review spending, but essential needs and institutional roles remain")
        self.assertIn("zorunlu ihtiyaçları tamamen kesemem", self.text(12))
        self.assertIn("kurumların rolünü ortadan kaldırmaz", self.text(12))
        self.assertEqual(self.gloss(12, 9, "dar"), "limited (of options)")

    def test_inflation_hope_not_forecast_and_information_not_certainty(self):
        self.assertEqual(self.answer(12, 6), "A definite stabilization date or complete removal of uncertainty")
        self.assertIn("kesin tahmin değil", self.text(12))
        self.assertIn("kaynakların tarihini kontrol edelim", self.text(12))
        self.assertIn("belirsizliği tamamen ortadan kaldırmaz", self.text(12))
        self.assertNotIn("yüzde", self.text(12))

    def test_acronym_pronunciations_and_no_secrets_in_examples(self):
        words = {w["text"]: w for d in self.drafts for w in d["learning"]["words"]}
        self.assertEqual(words["atm"]["pronunciation"]["ipa"], "/a te me/")
        self.assertEqual(words["pın"]["pronunciation"]["ipa"], "/pin/")
        self.assertEqual(words["ıban"]["pronunciation"]["ipa"], "/iban/")
        for d in self.drafts:
            # Rates, fees and durations are written as words; there are no credential samples.
            self.assertNotRegex(" ".join(t["text"] for t in d["turns"]), r"\d{4,}")

    def test_no_known_faulty_forms_or_live_editorial_placeholders(self):
        bad = ["euro'ya", "çağrı hesabı", "alırım mı", "kartını elinde", "siz hiçbir şey yapmanıza",
               "açamadan önce", "ücret yapı", "bankomatlerinden", "dolandırıcılık 방식", "iadede",
               "aldılığını", "devlet edeceğim", "Fikrime katılıyorum", "Vekalananı", "yönetecimizi",
               "yanınızdımı", "yapmalıyımı", "acil fondu", "acil fond", "needed", "solid", "insanı zarar ettiğini"]
        for d in self.drafts:
            text = " ".join(t["text"] for t in d["turns"])
            for form in bad:
                with self.subTest(dialogue=d["dialogueId"], form=form):
                    self.assertNotIn(form, text)
            self.assertNotRegex(json.dumps(d, ensure_ascii=False), r"(?i)TODO|TBD|placeholder|faulty|malformed|incoherent|نامعیار|معیوب|خطای منبع")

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
            self.assertEqual(main(["--language", "tr", "--category", "08", "--require-complete"]), 0)
        self.assertIn("12/12 drafts; 0 remaining; 0 errors", out.getvalue())
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["--language", "tr", "--category", "08", "--require-complete", "--studio"]), 0)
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
