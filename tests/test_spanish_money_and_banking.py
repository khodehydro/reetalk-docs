"""Spanish money and banking: synchronized teaching and editorial regressions."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import unittest

from tools.validate_image_prompts import read_workbook
from tools.validate_reetalk import (
    ROOT, SPANISH, ENGLISH, InvalidDraft,
    lesson_paths, load, main, validate, word_key,
)

CHAPTER = SPANISH / "08 - پول و بانک"
COUNTS = [10, 12, 13, 12, 14, 12, 12, 14, 14, 16, 16, 16]
GENDERS = [['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man']]
SOURCE_HASHES = {'01': '6a2697079ffd59236f34b031e9572c5cd7be2d53e5ed5c0f45c6a3c75dda90cc',
 '02': '4281e2e477ad20bc59cc19e8b51fd6119d15d50a1ee99917165960c40dccd497',
 '03': '01d8752ac59941fe4f34070e07a8be0b5be13b697fbedff569aaefd140fa1e2d',
 '04': 'a529b5702a2744902f2209e6fdcaf1f8bf0bc3c35b6de10281c5c8bb604955d4',
 '05': '86fd1c96c9a1baaeef8389c30fd2f3e663e5d14da93d0ce137a05433c3ab4ca2',
 '06': '4c51a24bf6ac4c1eff41dfaf9147ff88f3e00798302b38c646440500b3e2285d',
 '07': 'dc65db8696f79297d3b4a20ee0680acf2aeaf70e30a8a327f7b1a79af40f6e77',
 '08': 'c83bd0e7e601d1db5c7145a0ceeb948f0736933bba34053e448930eb22380755',
 '09': 'b5afd1758c5d532e72a14080d1bfaf7d63c20adeec37b89dd2cd4ee565121fff',
 '10': '1e96e3d4db11e076077a31250376d1123f1b2d1798202a00c66a16d075597cb5',
 '11': 'bfdcc797f1d2724d51f9d89241abc384584ad5f6f75be2e33fa46018bc1749b1',
 '12': 'fb32b731ce0fd179514e869312cf693908f91725bdea96c21089cdaf705a2588'}


class SpanishMoneyAndBankingTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+85}"])
                self.assertEqual(d["dialogueId"], f"es-t08-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("money-and-banking", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_every_source_meets_studio_without_padding(self):
        for d in self.drafts:
            validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 161)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1453)
        for d in self.drafts:
            self.assertEqual(len(d["learning"]["grammar"]), 6)
            self.assertEqual(len(d["learning"]["phrases"]), 6)
            self.assertEqual(len(d["learning"]["questions"]), 5)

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

    def test_spanish_token_normalization_preserves_accents_and_email_dots(self):
        for value,expected in [("¿Cómo?","cómo"),("¡Sí!","sí"),("cafe\u0301,","café"),("nima.rezaei","nima.rezaei"),("páginas;","páginas")]:
            self.assertEqual(word_key(value,"es"),expected)
        self.assertNotEqual(word_key("sí","es"), word_key("si","es"))
        self.assertNotEqual(word_key("tu","es"), word_key("tú","es"))

    def test_profiles_match_parallel_source_roles(self):
        for p,d in zip(lesson_paths(ENGLISH / CHAPTER.name,"json"),self.drafts):
            self.assertEqual(d["speakers"],load(p)["speakers"])

    def test_exchange_rate_is_explicit_example_not_live(self):
        self.assertEqual(self.answer(1,2),"Ninety euro cents")
        self.assertIn("En este ejemplo",self.text(1))
        self.assertIn("puede variar",self.text(1))
        self.assertNotIn("la oficial",self.text(1))
        self.assertEqual(self.gloss(1,1,"tipo"),["rate; in tipo de cambio"])

    def test_exchange_fee_is_this_transaction_only(self):
        self.assertIn("aquí no añadimos comisión en esta operación",self.text(1))
        self.assertIn("confirme el importe final y las comisiones",self.text(1))
        self.assertIn("only to this transaction",self.answer(1,3))

    def test_passport_is_reviewed_not_universal_limit_or_acceptance(self):
        self.assertIn("comprobar el importe antes de confirmar si podemos cambiarlo",self.text(1))
        self.assertIn("sirve para empezar la revisión",self.text(1))
        self.assertEqual(self.gloss(1,6,"si"),["whether; indirect question"])
        self.assertEqual(self.gloss(1,8,"lo"),["it; the passport"])

    def test_exchange_handover_is_not_euros_or_final_receipt(self):
        self.assertIn("aquí tiene los dólares y mi pasaporte para revisarlos",self.text(1))
        self.assertIn("todavía no hemos completado el cambio ni entregado euros",self.text(1))
        self.assertTrue(self.answer(1,5).startswith("No;"))
        self.assertEqual(self.gloss(1,10,"contaré"),["I will count"])

    def test_parisa_title_and_profile_match_workbook(self):
        self.assertEqual(self.draft(2)["title"]["fa"],"اولین حساب بانکی پریسا")
        self.assertEqual(self.draft(2)["speakers"][0]["name"],"Parisa")
        self.assertEqual(self.draft(2)["speakers"][0]["gender"],"woman")

    def test_account_documents_are_start_not_exhaustive(self):
        self.assertIn("documento de identidad y un comprobante de domicilio",self.text(2))
        self.assertIn("si hace falta algo más",self.text(2))
        self.assertIn("possibly more",self.answer(2,2))

    def test_student_account_waiver_requires_eligibility(self):
        self.assertIn("Esta cuenta no exige depósito mínimo",self.text(2))
        self.assertIn("si cumple los requisitos de estudiante",self.text(2))
        self.assertIn("comprobaremos si los cumple",self.text(2))
        self.assertEqual(self.gloss(2,6,"si"),["if","whether; indirect question"])

    def test_card_free_first_year_does_not_mean_activated_or_free_forever(self):
        self.assertIn("tarjeta sin cuota el primer año",self.text(2))
        self.assertIn("revisemos la cuota posterior y cómo se activa",self.text(2))
        self.assertEqual(self.gloss(2,8,"cuota"),["card fee"]*2)
        self.assertNotIn("usarla de inmediato",self.text(2))

    def test_account_digital_terms_and_no_opening_yet(self):
        self.assertIn("límites, comisiones y requisitos de acceso",self.text(2))
        self.assertIn("antes de solicitar la apertura",self.text(2))
        self.assertIn("todavía no hemos abierto la cuenta",self.text(2))
        self.assertEqual(self.gloss(2,1,"cuenta"),["bank account"])

    def test_atm_retention_is_natural_spanish_and_thirteen_source_turns(self):
        self.assertIn("El cajero automático ha retenido mi tarjeta",self.text(3))
        self.assertNotIn("fue tragada",self.text(3))
        self.assertEqual(len(self.draft(3)["turns"]),13)
        self.assertEqual(self.draft(3)["turns"][-1]["speakerId"],"nima")

    def test_atm_verified_channel_and_no_pin_sharing(self):
        self.assertIn("app oficial o un número verificado del banco",self.text(3))
        self.assertIn("no dé su PIN a nadie",self.text(3))
        self.assertEqual(self.gloss(3,2,"use"),["use; formal command"])

    def test_atm_app_confirms_blocking_not_zero_risk(self):
        self.assertIn("La app confirma el bloqueo",self.text(3))
        self.assertIn("No puedo garantizarlo, revise los movimientos",self.text(3))
        self.assertNotIn("completamente seguro",self.text(3))
        self.assertEqual(self.answer(3,2),"Blocking in the app")

    def test_atm_replacement_cost_and_time_pending(self):
        self.assertIn("el plazo se confirmará cuando se tramite",self.text(3))
        self.assertIn("no está enviada aún",self.text(3))
        self.assertIn("antes de confirmar el coste",self.text(3))
        self.assertIn("not sent yet",self.answer(3,4))

    def test_atm_card_blocking_is_not_necessarily_account_blocking(self):
        self.assertIn("no equivale necesariamente a bloquear la cuenta",self.text(3))
        self.assertIn("qué canales tiene habilitados",self.text(3))
        self.assertNotIn("o otra tarjeta",self.text(3))

    def test_atm_no_tampering_or_unverified_retrieval_guarantee(self):
        self.assertIn("No manipule el cajero ni acepte ayuda que le pida claves",self.text(3))
        self.assertIn("reemplazo y la recuperación siguen pendientes",self.text(3))
        self.assertIn("retrieval pending",self.answer(3,5))

    def test_fees_scope_is_offer_not_every_bank(self):
        self.assertIn("Según la oferta que revisamos",self.text(4))
        self.assertIn("Esta oferta no exige saldo mínimo ni cobra por saldo bajo",self.text(4))
        self.assertIn("se lo mostraré por escrito",self.text(4))
        self.assertEqual(self.gloss(4,4,"se"),["to you; replaces le before lo"])

    def test_other_atm_fees_checked_before_acceptance(self):
        self.assertIn("no tienen comisión de este banco",self.text(4))
        self.assertIn("en otros cajeros confirme los cargos antes de aceptar",self.text(4))
        self.assertEqual(self.gloss(4,5,"retiro"),["I withdraw; first-person verb"])

    def test_transfer_question_and_first_ten_monthly_not_ten_units(self):
        self.assertIn("¿Cuánto cuesta cada transferencia a otro banco?",self.text(4))
        self.assertNotIn("¿por transferencia",self.text(4))
        self.assertIn("las primeras diez transferencias nacionales al mes",self.text(4))
        self.assertIn("después se aplica la tarifa indicada",self.text(4))

    def test_digital_access_does_not_include_unlimited_free_operations(self):
        self.assertIn("revisemos por separado los límites y el coste de cada operación",self.text(4))
        self.assertIn("no iniciaré la apertura sin su decisión",self.text(4))
        self.assertTrue(self.answer(4,5).startswith("No;"))

    def test_lost_card_blocking_confirmed_but_no_replacement_date(self):
        self.assertIn("La app confirma que está bloqueada",self.text(5))
        self.assertIn("todavía no puedo confirmar una fecha de entrega",self.text(5))
        self.assertIn("posibles costes",self.text(5))
        self.assertEqual(self.gloss(5,3,"la"),["the; feminine singular"])

    def test_lost_card_security_channels_and_pin_generalization_rejected(self):
        self.assertIn("Depende de los canales habilitados",self.text(5))
        self.assertIn("no todas las operaciones requieren PIN",self.text(5))
        self.assertIn("Es posible",self.text(5))
        self.assertEqual(self.gloss(5,5,"espero"),["I wait"])

    def test_lost_card_fraud_adverbial_corrected_and_hypothetical(self):
        self.assertIn("¿Y si se usó de forma fraudulenta antes de que la bloqueara?",self.text(5))
        self.assertNotIn("se usó fraudulenta antes",self.text(5))
        self.assertEqual(self.gloss(5,9,"la"),["it; the card"])

    def test_lost_card_no_automatic_refund_or_universal_police_rule(self):
        self.assertIn("sin prometer ahora un reembolso",self.text(5))
        self.assertIn("Compruebe las indicaciones locales y del banco",self.text(5))
        self.assertIn("los requisitos pueden variar",self.text(5))
        self.assertIn("replacement and dispute pending",self.answer(5,5))

    def test_transfer_for_mother_not_guaranteed_same_day(self):
        self.assertEqual(self.answer(6,1),"Reza’s mother")
        self.assertIn("Depende del tipo de transferencia, la hora y los bancos",self.text(6))
        self.assertIn("no puedo garantizarlo aún",self.text(6))
        self.assertEqual(self.gloss(6,3,"la"),["it; the transfer or money"])

    def test_transfer_cost_total_and_exchange_rate_before_confirmation(self):
        self.assertIn("el importe, las comisiones y el total antes de que confirme",self.text(6))
        self.assertIn("si hay cambio de moneda, revise también el tipo",self.text(6))
        self.assertIn("usar la app no implica que la transferencia sea gratuita",self.text(6))

    def test_recipient_details_verified_without_universal_card_number_transfer(self):
        self.assertIn("cuenta destinataria que solicite el servicio",self.text(6))
        self.assertIn("con ella por un canal conocido y no comparta claves",self.text(6))
        self.assertNotIn("directamente a su número de tarjeta",self.text(6))
        self.assertEqual(self.gloss(6,10,"solicite"),["requires; third-person subjunctive"])

    def test_transfer_not_sent_or_received_yet(self):
        self.assertIn("aún no he enviado el dinero",self.text(6))
        self.assertIn("ahora no está confirmada",self.text(6))
        self.assertIn("not sent and receipt unconfirmed",self.answer(6,5))

    def test_budget_receipts_transactions_and_no_double_counting(self):
        self.assertIn("sin contar dos veces la misma compra",self.text(7))
        self.assertIn("no anoté todos los importes",self.text(7))
        self.assertIn("antes de atribuir toda la diferencia a gastos pequeños",self.text(7))

    def test_budget_realistic_categories_and_basic_needs(self):
        self.assertIn("gastos necesarios, variables e irregulares",self.text(7))
        self.assertIn("límite realista para comer fuera, sin descuidar las necesidades básicas",self.text(7))
        self.assertEqual(self.gloss(7,1,"menos"),["less"])

    def test_budget_automatic_saving_checks_dates_and_balance(self):
        self.assertIn("Antes de programar un ahorro automático",self.text(7))
        self.assertIn("fechas de los cobros y pagos y el saldo disponible",self.text(7))
        self.assertIn("Income/payment dates",self.answer(7,4))

    def test_budget_missing_data_and_no_saving_result(self):
        self.assertIn("faltan algunos datos",self.text(7))
        self.assertIn("no significa que ya hayamos ahorrado",self.text(7))
        self.assertIn("aún no hemos fijado una cantidad de ahorro",self.text(7))
        self.assertIn("no savings amount is fixed",self.answer(7,5))

    def test_car_loan_numbers_are_illustrative_not_affordability(self):
        self.assertIn("unas doscientas unidades al mes",self.text(8))
        self.assertIn("cinco mil unidades",self.text(8))
        self.assertIn("no una evaluación de capacidad de pago",self.text(8))
        self.assertEqual(self.gloss(8,4,"pago"),["payment; noun in capacidad de pago"])

    def test_car_loan_down_payment_principal_and_emergency_needs(self):
        self.assertIn("La entrada puede reducir el capital solicitado",self.text(8))
        self.assertIn("sin quedarse sin dinero para necesidades previstas e imprevistas",self.text(8))
        self.assertEqual(self.gloss(8,5,"entrada"),["down payment"])

    def test_fixed_rate_does_not_fix_all_costs(self):
        self.assertIn("Un tipo fijo mantiene el tipo pactado",self.text(8))
        self.assertIn("no elimina todos los costes ni garantiza que la cuota total sea siempre igual",self.text(8))
        self.assertIn("lea el contrato",self.text(8))

    def test_longer_loan_and_early_repayment_need_comparison(self):
        self.assertIn("Un plazo mayor puede bajar la cuota y aumentar el coste total",self.text(8))
        self.assertIn("compruebe si hay cargos por amortización anticipada",self.text(8))
        self.assertIn("intereses, comisiones y productos vinculados",self.text(8))
        self.assertEqual(self.gloss(8,10,"si"),["whether; indirect question"])

    def test_car_loan_no_application_acceptance_offer_or_approval(self):
        self.assertIn("todavía no he solicitado ni aceptado un préstamo",self.text(8))
        self.assertIn("no constituye una oferta ni una aprobación",self.text(8))
        self.assertTrue(self.answer(8,5).startswith("No;"))

    def test_unrecognized_purchase_amount_date_and_card_still_held(self):
        self.assertIn("fecha de ayer y son trescientas unidades",self.text(9))
        self.assertIn("La tengo conmigo",self.text(9))
        self.assertIn("nombre comercial del extracto",self.text(9))
        self.assertEqual(self.gloss(9,5,"la"),["it; the card"])

    def test_unrecognized_does_not_prove_fraud_cause_or_ten_day_deadline(self):
        self.assertIn("sin concluir todavía cómo ocurrió la operación",self.text(9))
        self.assertIn("No puedo confirmar ese plazo ni el resultado ahora",self.text(9))
        self.assertEqual(self.answer(9,3),"Customer’s question, not a timeline or outcome promise")

    def test_agent_never_collects_or_changes_customer_secrets(self):
        self.assertIn("No me dé su PIN ni códigos",self.text(9))
        self.assertIn("sin comunicármelos; yo no debo pedirle esos secretos",self.text(9))
        self.assertNotIn("cambio todos sus datos de acceso ahora",self.text(9))
        self.assertIn("not disclosed to agent",self.answer(9,4))

    def test_dispute_registration_protection_and_refund_not_done(self):
        self.assertIn("cuando se registre la reclamación",self.text(9))
        self.assertIn("aún debemos confirmar las medidas y el registro",self.text(9))
        self.assertIn("todavía no hay un reembolso confirmado",self.text(9))
        self.assertIn("no hemos determinado la causa ni el resultado",self.text(9))

    def test_savings_needs_goal_and_loss_capacity_first(self):
        self.assertIn("cuándo podría necesitar el dinero y qué pérdidas podría asumir",self.text(10))
        self.assertIn("no quiero perder capital y quizá necesite una parte pronto",self.text(10))
        self.assertEqual(self.gloss(10,5,"quiera"),["I wish; first-person subjunctive"])

    def test_low_risk_fund_not_a_deposit_or_guarantee(self):
        self.assertIn("distinguir depósitos de inversiones",self.text(10))
        self.assertIn("un fondo de bajo riesgo también puede perder valor",self.text(10))
        self.assertIn("cualquier protección aplicable, con sus límites",self.text(10))
        self.assertEqual(self.gloss(10,4,"fondo"),["investment fund"])

    def test_diversification_and_emergency_amount_not_universal(self):
        self.assertIn("diversificar puede repartir ciertos riesgos, pero no elimina las pérdidas",self.text(10))
        self.assertIn("no hay una cifra universal adecuada para todos",self.text(10))
        self.assertIn("gastos esenciales y de la estabilidad de sus ingresos",self.text(10))
        self.assertNotIn("tres y seis meses",self.text(10))

    def test_compounding_requires_reinvestment_and_time_does_not_guarantee_profit(self):
        self.assertIn("cuando hay rendimientos reinvertidos",self.text(10))
        self.assertIn("el plazo no garantiza beneficios ni evita la inflación",self.text(10))
        self.assertIn("Neither profits nor purchasing power are guaranteed",self.answer(10,4))

    def test_savings_no_product_contract_or_guaranteed_return(self):
        self.assertIn("aún no he elegido un producto",self.text(10))
        self.assertIn("no hemos contratado nada ni calculado una rentabilidad garantizada",self.text(10))
        self.assertIn("no guaranteed return calculated",self.answer(10,5))

    def test_retirement_title_names_farzad_not_bahram(self):
        self.assertEqual(self.draft(11)["title"]["fa"],"نقشه بازنشستگی فرزاد")
        self.assertEqual(self.draft(11)["speakers"][0]["name"],"Farzad")
        self.assertIn("Farzad",self.answer(11,1))

    def test_retirement_benefits_access_dates_and_scenarios_need_verification(self):
        self.assertIn("sin dar por segura una cifra que no hayamos verificado",self.text(11))
        self.assertIn("las condiciones, la fecha de acceso y cómo podrían cambiar los importes",self.text(11))
        self.assertIn("compare escenarios de gastos",self.text(11))

    def test_retirement_risk_liquidity_and_no_guaranteed_amount(self):
        self.assertIn("No podemos garantizarlo",self.text(11))
        self.assertIn("la capacidad de asumir pérdidas y las necesidades de liquidez",self.text(11))
        self.assertIn("cambiar de producto también puede tener costes y riesgos",self.text(11))

    def test_retirement_insurance_exclusions_and_out_of_pocket_costs(self):
        self.assertIn("cobertura, exclusiones y pagos a su cargo",self.text(11))
        self.assertIn("no significa que todos los gastos estén cubiertos",self.text(11))
        self.assertEqual(self.gloss(11,9,"seguro"),["insurance; noun"])
        self.assertTrue(self.answer(11,4).startswith("Not necessarily;"))

    def test_retirement_future_draft_and_no_guaranteed_adequacy(self):
        self.assertIn("Este mes reuniré documentos y prepararé un borrador, no un plan definitivo",self.text(11))
        self.assertIn("aún no sabemos si los recursos bastarán",self.text(11))
        self.assertIn("empezar antes no garantiza por sí solo",self.text(11))

    def test_inflation_personal_basket_not_overall_rate(self):
        self.assertIn("eso no mide por sí solo toda la inflación",self.text(12))
        self.assertIn("una cesta y un periodo definidos",self.text(12))
        self.assertTrue(self.answer(12,1).startswith("No;"))

    def test_inflation_relative_income_and_nominal_real_distinction(self):
        self.assertIn("Si mis ingresos no aumentan al ritmo de los precios",self.text(12))
        self.assertIn("Pueden perder poder adquisitivo aunque el saldo nominal aumente",self.text(12))
        self.assertIn("no es lo mismo saldo que valor real",self.text(12))
        self.assertEqual(self.gloss(12,6,"poder"),["power; in purchasing power"])

    def test_inflation_policy_effects_not_certain_or_immediate(self):
        self.assertIn("sus efectos y plazos son inciertos",self.text(12))
        self.assertIn("no una promesa de recuperación inmediata",self.text(12))
        self.assertIn("sin afirmar que una única política resolverá todos los casos",self.text(12))

    def test_inflation_no_blame_or_universal_individual_capacity(self):
        self.assertIn("no todos pueden reducir gastos o conseguir otra fuente de ingresos",self.text(12))
        self.assertIn("sin culpar a quienes ya han recortado lo posible",self.text(12))
        self.assertIn("medidas públicas y sus costes",self.text(12))

    def test_disinflation_does_not_mean_prices_fall(self):
        self.assertIn("no significa necesariamente que los precios vuelvan al nivel anterior",self.text(12))
        self.assertIn("si siguen subiendo más despacio, la inflación baja pero los precios aún aumentan",self.text(12))
        self.assertIn("Prices may still rise more slowly",self.answer(12,5))

    def test_inflation_sources_and_no_live_rate_or_policy_success(self):
        self.assertIn("informes con fecha, método y fuente",self.text(12))
        self.assertIn("no hemos calculado una tasa real ni demostrado que las medidas ya hayan funcionado",self.text(12))
        self.assertIn("no actual rate or policy success measured here",self.answer(12,5))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","08","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_has_no_errors(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):
            result=main(["--language","es","--category","08","--studio","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("0 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t08-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
