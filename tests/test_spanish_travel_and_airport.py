"""Spanish travel and airport: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "10 - سفر و فرودگاه"
COUNTS = [9, 10, 11, 12, 11, 12, 12, 12, 14, 14, 14, 16]
GENDERS = [['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['woman', 'man'],
 ['woman', 'man'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man']]
SOURCE_HASHES = {'01': 'b19cd3fd4a109235a44eca0208a8c9c2048deb1e54d3808f39d25272795329cc',
 '02': '10166df4fb2bd3706fc50391da6199b68e29933030821856f575c6ae9801090f',
 '03': '3e4b75a213950c898b05c21e993a6e7abc7813a437244f9107d787f9b32e9004',
 '04': 'b33fb7ef79d2ff28a194f2a4f3adc40125e89b5b03bbf268e44cc4a71a0b874a',
 '05': '9821a0b8ec3281f811a068dae08f5b834c3bf8b870bce128c23635b0336d7fad',
 '06': '3a3c8c76c04fe3dfd57dc1233e3f7e855f450c205d9c49ba43ad92864f21159d',
 '07': 'ea809fef2ab0c09c52851bd6447d3e96e8f3ca3c849c2de7421ced1b06843217',
 '08': '4b66f4035a316e0539a0e08ecef40f503aec740d33c234ff866ae0f7b3d9581d',
 '09': 'b370a17b6fdfae452ff2f2776dcc524132c6cbf91389f8def2d28b7ca10fe2b2',
 '10': '79fe4fe368d05ac0d7d5c1793550bf15e527d2af3a6817f292a2f23fdb648356',
 '11': 'c154b5498e3ac8a49b1a0e0c549f7ef9d713abfea7de98f2df1ea217770e13e8',
 '12': '0b718008f2ec3c7a955295400b23dcadb2b078ce3aeb10890e293f9b1075255f'}


class SpanishTravelAndAirportTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+109}"])
                self.assertEqual(d["dialogueId"], f"es-t10-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("travel-and-airport", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_studio_preserves_short_first_source_without_padding(self):
        with self.assertRaises(InvalidDraft):
            validate(self.drafts[0], studio=True)
        for d in self.drafts[1:]:
            validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 147)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1399)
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

    def test_passport_offered_with_boarding_pass(self):
        self.assertEqual(self.answer(1,1),"Passport and boarding pass")
        self.assertEqual(self.gloss(1,2,"lo"),["it; the passport"])
        self.assertIn("mi tarjeta de embarque",self.text(1))

    def test_passport_siga_corrected_and_formal(self):
        self.assertIn("siga las señales",self.text(1))
        self.assertNotIn("sigua",self.text(1))
        self.assertEqual(self.gloss(1,7,"vuelva"),["do again; formal command in vuelva a"])

    def test_passport_timetable_and_gate_are_current_not_universal(self):
        self.assertIn("Según el horario, mi vuelo sale en una hora",self.text(1))
        self.assertIn("catorce, en el segundo piso",self.text(1))
        self.assertIn("por si cambia",self.text(1))
        self.assertEqual(self.gloss(1,4,"sale"),["departs; of a flight"])

    def test_passport_check_complete_not_all_requirements_or_boarding(self):
        self.assertIn("Esta comprobación está terminada",self.text(1))
        self.assertIn("no sustituye los demás requisitos",self.text(1))
        self.assertIn("todavía no he llegado a la puerta ni he embarcado",self.text(1))
        self.assertEqual(self.answer(1,5),"No; neither has happened yet")

    def test_gate_pronoun_and_article_in_same_turn(self):
        self.assertEqual(self.gloss(2,1,"la"),["the; feminine singular","it; gate fourteen"])
        self.assertIn("junto a la zona de la cafetería",self.text(2))

    def test_gate_five_and_forty_are_estimates(self):
        self.assertIn("Calculo unos cinco minutos andando",self.text(2))
        self.assertIn("dentro de cuarenta minutos; ambos datos pueden cambiar",self.text(2))
        self.assertEqual(self.gloss(2,3,"se"),["impersonal marker in se tarda"])

    def test_gate_accessible_route_and_checkpoint_local_instructions(self):
        self.assertIn("ascensores o asistencia",self.text(2))
        self.assertIn("el recorrido depende de esta terminal",self.text(2))
        self.assertIn("no en todos los controles se pide lo mismo",self.text(2))
        self.assertEqual(self.gloss(2,7,"lista"),["ready; feminine"])
        self.assertEqual(self.gloss(2,6,"personal"),["staff"])

    def test_gate_no_guaranteed_spare_time_or_arrival(self):
        self.assertIn("sin dar por seguro que me sobre tiempo",self.text(2))
        self.assertEqual(self.gloss(2,9,"sobre"),["is left over; subjunctive of sobrar"])
        self.assertIn("aún no ha llegado a la puerta",self.text(2))
        self.assertIn("personal autorizado",self.text(2))

    def test_heavy_bag_feminine_light_and_unknown_weight(self):
        self.assertIn("intento viajar ligera",self.text(3))
        self.assertIn("todavía no sé cuánto pesa",self.text(3))
        self.assertNotIn("viajo ligero",self.text(3))

    def test_heavy_bag_perception_not_excess_and_two_pesada_senses(self):
        self.assertIn("notarla pesada no significa que supere el límite permitido",self.text(3))
        self.assertEqual(self.gloss(3,9,"pesada"),["heavy; Sara’s perception"])
        self.assertEqual(self.gloss(3,11,"pesada"),["weighed; participle of pesar"])

    def test_heavy_bag_help_terms_and_counter_route_checked(self):
        self.assertIn("confirmemos el servicio y cualquier coste",self.text(3))
        self.assertIn("comprobaremos el mostrador concreto",self.text(3))
        self.assertIn("prefiero no forzarme",self.text(3))

    def test_heavy_bag_returned_at_counter_not_checked(self):
        self.assertIn("Ya estamos junto al mostrador indicado",self.text(3))
        self.assertIn("aquí le devuelvo la maleta",self.text(3))
        self.assertIn("aún no está pesada ni facturada",self.text(3))
        self.assertEqual(self.gloss(3,10,"la"),["the; feminine singular"]*3)

    def test_istanbul_weekday_not_always_cheaper(self):
        self.assertIn("vuelo a Estambul",self.text(4))
        self.assertIn("sin suponer que viajar entre semana siempre sea más barato",self.text(4))

    def test_istanbul_tuesday_eight_and_duration_with_local_times(self):
        self.assertIn("vuelo del martes por la noche",self.text(4))
        self.assertIn("las ocho de la noche y unas dos horas y media",self.text(4))
        self.assertIn("confirme también las horas locales",self.text(4))

    def test_istanbul_advertised_price_and_baggage_not_final_total(self):
        self.assertIn("treinta unidades y una pieza facturada de hasta veinte kilos",self.text(4))
        self.assertIn("medidas, equipaje de mano, tasas y condiciones finales",self.text(4))
        self.assertIn("no pediré datos sensibles por un canal no verificado",self.text(4))

    def test_istanbul_no_purchase_payment_issue_or_email_confirmed(self):
        self.assertIn("todavía no hemos reservado, cobrado ni emitido un billete",self.text(4))
        self.assertIn("tampoco hemos confirmado su envío por correo",self.text(4))

    def test_tea_accents_and_reflexive_agreement_corrected(self):
        self.assertIn("dos tés",self.text(5))
        self.assertIn("sándwich",self.text(5))
        self.assertIn("tuviéramos que apresurarnos",self.text(5))
        self.assertNotIn("apresurarse",self.text(5))
        self.assertNotIn("dos tes",self.text(5))

    def test_tea_ingredients_and_half_hour_are_checked(self):
        self.assertIn("comprobaré los ingredientes contigo",self.text(5))
        self.assertIn("Anuncia aproximadamente media hora",self.text(5))
        self.assertIn("vigilemos las actualizaciones",self.text(5))

    def test_tea_order_handed_over_and_two_los_functions(self):
        self.assertIn("Aquí tienes los dos tés y el sándwich",self.text(5))
        self.assertIn("ya tenemos lo que pedimos",self.text(5))
        self.assertEqual(self.gloss(5,9,"los"),["the; masculine plural","them; teas and sandwich"])

    def test_tea_no_gate_arrival_and_boarding_priority(self):
        self.assertIn("todavía no hemos llegado a la puerta",self.text(5))
        self.assertIn("sin dar por hecho que terminar el té sea lo primero",self.text(5))
        self.assertEqual(self.gloss(5,8,"llamada"),["boarding announcement"])

    def test_missing_baggage_flight_receipt_and_description(self):
        self.assertIn("vuelo siete tres dos desde Estambul",self.text(6))
        self.assertIn("el resguardo y una descripción",self.text(6))
        self.assertEqual(self.gloss(6,1,"recogida"),["baggage reclaim; collection"])

    def test_missing_baggage_cause_unknown_and_no_recovery_guarantee(self):
        self.assertIn("aún no sabemos dónde está ni por qué no ha salido",self.text(6))
        self.assertIn("No puedo garantizar unas horas ni una compensación automática",self.text(6))
        self.assertIn("consulte plazos, documentación y derechos aplicables a su caso cuanto antes",self.text(6))

    def test_missing_baggage_report_privacy_and_reference_not_completed(self):
        self.assertIn("sin divulgar más datos de los necesarios",self.text(6))
        self.assertIn("canal verificado y solicite la referencia",self.text(6))
        self.assertIn("todavía no hemos completado aquí ese registro ni acordado una entrega",self.text(6))
        self.assertEqual(self.gloss(6,6,"informe"),["report; formal command"])

    def test_missing_baggage_assistance_receipts_not_delivery(self):
        self.assertIn("ayuda para necesidades básicas",self.text(6))
        self.assertIn("conserve los justificantes",self.text(6))
        self.assertIn("la maleta aún no se ha localizado ni entregado",self.text(6))

    def test_delay_current_two_hours_weather_not_fixed(self):
        self.assertIn("Según el aviso actual, hay dos horas de retraso atribuidas al tiempo",self.text(7))
        self.assertIn("todavía pueden cambiar la hora y la información",self.text(7))
        self.assertEqual(self.gloss(7,2,"tiempo"),["weather"])

    def test_delay_eight_is_estimate_not_departure_guarantee(self):
        self.assertIn("a las ocho de la noche como estimación, no como garantía",self.text(7))
        self.assertIn("no puedo prometer que no haya más cambios",self.text(7))
        self.assertIn("no confirma cuándo saldremos",self.text(7))

    def test_delay_refreshments_by_gate_five_not_flight_gate_change(self):
        self.assertIn("El aviso de esta compañía indica refrigerios",self.text(7))
        self.assertIn("la sala junto a la puerta cinco",self.text(7))
        self.assertIn("la puerta de su vuelo no ha cambiado según el panel actual",self.text(7))
        self.assertIn("¿Dónde se ofrecen? ¿Sigue siendo la misma puerta?",self.text(7))

    def test_delay_no_refreshments_received_or_departure_yet(self):
        self.assertIn("aún no he recibido los refrigerios",self.text(7))
        self.assertIn("la salida aún no ha ocurrido",self.text(7))
        self.assertEqual(self.gloss(7,11,"tiempo"),["weather"])

    def test_customs_personal_items_and_gifts_not_automatic_exemption(self):
        self.assertIn("no sé si todos están exentos o requieren declaración",self.text(8))
        self.assertIn("sin suponer que un regalo está siempre permitido",self.text(8))
        self.assertEqual(self.gloss(8,2,"si"),["whether; indirect question"])

    def test_customs_destination_goods_cash_limits_need_check(self):
        self.assertIn("dependen del destino, los bienes y las cantidades",self.text(8))
        self.assertIn("las reglas sobre efectivo",self.text(8))
        self.assertIn("no daré por supuesto un límite de valor o efectivo sin comprobarlo",self.text(8))

    def test_customs_suitcase_opened_clothes_books_and_inspection_complete(self):
        self.assertIn("La abro; en esta maleta hay ropa y libros",self.text(8))
        self.assertIn("La inspección de esta maleta ha terminado",self.text(8))
        self.assertEqual(self.gloss(8,6,"la"),["it; the suitcase"])

    def test_customs_passage_permitted_here_not_general_exemption(self):
        self.assertIn("puede pasar después de esta inspección",self.text(8))
        self.assertIn("no es una exención general para otros bienes o viajes",self.text(8))
        self.assertIn("no sustituye las normas de otros destinos",self.text(8))

    def test_cancellation_nine_option_needs_seats_and_terms(self):
        self.assertIn("Mi vuelo está cancelado",self.text(9))
        self.assertIn("Figura uno a las nueve, pero hay que comprobar plazas y condiciones",self.text(9))
        self.assertIn("mi llegada hoy todavía no están confirmados",self.text(9))

    def test_cancellation_options_rights_and_refund_not_universally_free(self):
        self.assertIn("opciones de transporte o reembolso",self.text(9))
        self.assertIn("no puedo asegurar un cambio gratuito en todos los casos",self.text(9))

    def test_cancellation_hotel_and_voucher_not_authorized(self):
        self.assertIn("conserve justificantes",self.text(9))
        self.assertIn("todavía no hemos autorizado un hotel ni emitido un vale",self.text(9))
        self.assertEqual(self.gloss(9,8,"vale"),["voucher"])

    def test_cancellation_no_baggage_transfer_new_ticket_or_booking(self):
        self.assertIn("no suponga que ya está transferido",self.text(9))
        self.assertIn("aún no hemos emitido otro billete",self.text(9))
        self.assertIn("sin dar por confirmadas ni la nueva reserva ni la entrega de equipaje",self.text(9))

    def test_missed_flight_title_not_unestablished_frankfurt(self):
        self.assertEqual(self.drafts[9]["title"]["fa"],"جاماندن از پرواز")
        self.assertNotIn("Fráncfort",self.text(10))
        self.assertFalse((CHAPTER / "10 - جاماندن در فرانکفورت.txt").exists())
        self.assertIn("Perdí el vuelo de anoche",self.text(10))

    def test_missed_flight_no_show_and_remaining_segments(self):
        self.assertIn("No pude avisar; llegué dos horas tarde",self.text(10))
        self.assertIn("condiciones de no presentación y el estado de los demás tramos",self.text(10))
        self.assertEqual(self.gloss(10,4,"estado"),["status"])

    def test_missed_flight_unchecked_bag_not_automatic_transfer(self):
        self.assertIn("no había facturado la maleta",self.text(10))
        self.assertIn("maleta que todavía llevo conmigo",self.text(10))
        self.assertIn("no hay una transferencia de equipaje ya realizada",self.text(10))
        self.assertIn("Depende del aeropuerto y de dónde se encuentre",self.text(10))

    def test_missed_flight_seven_five_units_not_final_or_accepted(self):
        self.assertIn("las siete de la mañana y una tarifa de cambio de cinco unidades",self.text(10))
        self.assertIn("faltan confirmar plaza, diferencia de precio y total",self.text(10))
        self.assertIn("todavía no he pagado ni aceptado el cambio",self.text(10))
        self.assertIn("ni la plaza de mañana ni el nuevo billete están confirmados",self.text(10))
        self.assertEqual(self.gloss(10,6,"mañana"),["morning; in las siete de la mañana"])
        self.assertEqual(self.gloss(10,5,"mañana"),["tomorrow"])

    def test_visa_checklist_is_destination_type_and_case_specific(self):
        self.assertIn("lista oficial de la autoridad",self.text(11))
        self.assertIn("su tipo de visado",self.text(11))
        self.assertIn("requisitos dependen del destino y de su caso",self.text(11))

    def test_visa_paid_ticket_not_assumed_and_impreso_not_only_valid_participle(self):
        self.assertIn("No suponga que necesita un billete pagado",self.text(11))
        self.assertIn("confirme si piden una reserva o itinerario y qué formato aceptan",self.text(11))
        self.assertIn("he impreso una reserva",self.text(11))
        grammar=" ".join(g["explanation"]["en"] for g in self.drafts[10]["learning"]["grammar"])
        self.assertIn("imprimido",grammar)

    def test_visa_duration_not_universal_and_truthful_answers(self):
        self.assertIn("No hay una duración universal",self.text(11))
        self.assertIn("sin inventar información",self.text(11))
        self.assertIn("pediré una aclaración",self.text(11))
        self.assertEqual(self.gloss(11,12,"se"),["to you; replaces le before la"])

    def test_visa_no_interview_or_approval_yet(self):
        self.assertIn("todavía no ha ocurrido",self.text(11))
        self.assertIn("no garantiza la concesión",self.text(11))
        self.assertIn("approval",self.answer(11,5))

    def test_three_cities_informal_commands_and_feasibility(self):
        self.assertIn("Compara conexiones",self.text(12))
        self.assertIn("tus necesidades",self.text(12))
        self.assertIn("valorar si es viable",self.text(12))
        self.assertNotIn("Revise",self.text(12))

    def test_three_cities_six_nights_not_guaranteed_enough(self):
        self.assertIn("Dos noches en cada ciudad",self.text(12))
        self.assertIn("Seis noches en total pueden servir como borrador",self.text(12))
        self.assertIn("no garantizan tiempo suficiente",self.text(12))
        self.assertIn("las horas de entrada y salida",self.text(12))

    def test_three_cities_rest_accessibility_and_no_central_food_generalization(self):
        self.assertIn("deja descansos y alternativas",self.text(12))
        self.assertIn("reservas necesarias y accesibilidad",self.text(12))
        self.assertIn("no siempre es más barato ni ahorra tiempo",self.text(12))
        self.assertIn("no garantizan calidad, seguridad ni autenticidad",self.text(12))

    def test_three_cities_two_allowed_no_bookings_travel_or_savings(self):
        self.assertIn("dos ciudades en vez de tres",self.text(12))
        self.assertIn("no reservas confirmadas ni un viaje ya realizado",self.text(12))
        self.assertIn("no hemos demostrado ahorro ni garantizado un viaje relajado o memorable",self.text(12))
        self.assertIn("no bookings/travel/proven savings",self.answer(12,5))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","10","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_one_short_source(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):
            result=main(["--language","es","--category","10","--studio","--require-complete"])
        self.assertEqual(result,1)
        self.assertIn("1 errors",out.getvalue())
        self.assertIn("turn count outside accepted range",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t10-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
