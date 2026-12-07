"""Spanish city transport: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "09 - حمل‌ونقل شهری"
COUNTS = [10, 12, 12, 12, 12, 12, 12, 14, 12, 12, 14, 16]
GENDERS = [['woman', 'man'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman']]
SOURCE_HASHES = {'01': 'd8058b1ce785ed96e524316e26fdb10daf690fbfcce28d48a49f1a1fbcbac065',
 '02': '6ee152c28737eacd7039650641d8e7ea8b71e7ca6624ebfee07f5b6f2ac3a8c2',
 '03': 'd8970bd71b62867ca570b7da5404d2db1a3435d9a92842c5eb1ee1670ea279aa',
 '04': 'edb106087590fb418b792f6cff03937e0ab467413b30a26e5c685eaa86825e55',
 '05': '1f49912f46abe711cbd7ce73b0d1ae207e2d4e6a78300a09ba1e0b68073ad938',
 '06': '9f2abe30ac3c2bbbf47a9baa29142922624c70e6ebbc544522debacd6963e81e',
 '07': '584c3974efa869a1518c1345a4b23da76be7265ca50065812b083e7fb4898527',
 '08': 'cbafe99fd87ce68a7e0880f6354d7d459b3dc495c8cd634949814597578df946',
 '09': '01e67931ce575ae348ad4bf84c7b0dde0c06d2f0792db1fd55d8ee750313920c',
 '10': '1cce8f3d0b348b37effb16ce303edb3e72f7260748e7fc587a68b76374dbfa15',
 '11': '8c2636da8d88b9d159ce09507cd2defa5b2f52a4c96de525447cb19864448087',
 '12': '265c0e5f2d11f02bb934a8626c1cb43b085deae5751a065c81103a112b549ec7'}


class SpanishCityTransportTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+97}"])
                self.assertEqual(d["dialogueId"], f"es-t09-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("city-transport", "es", "es-419"))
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
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 150)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1327)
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

    def test_city_center_fare_singular_and_illustrative(self):
        self.assertEqual(self.answer(1,1),"The city center")
        self.assertIn("Cuesta una unidad en este ejemplo",self.text(1))
        self.assertNotIn("son una unidad",self.text(1))
        self.assertEqual(self.gloss(1,2,"cuesta"),["costs"])

    def test_twenty_minutes_agreement_is_masculine_and_estimated(self):
        self.assertIn("Unos veinte minutos, según el tráfico; es una estimación",self.text(1))
        self.assertNotIn("Unas veinte minutos",self.text(1))
        self.assertEqual(self.answer(1,2),"One unit and about twenty minutes")

    def test_fastest_route_and_meeting_not_guaranteed(self):
        self.assertIn("no puedo asegurar que sea la más rápida hoy",self.text(1))
        self.assertIn("Tengo una reunión en media hora",self.text(1))
        self.assertIn("la hora de llegada puede cambiar",self.text(1))
        self.assertTrue(self.answer(1,3).startswith("No;"))

    def test_center_arrival_and_money_offered_not_confirmed_meeting(self):
        self.assertIn("aquí tiene el dinero del billete",self.text(1))
        self.assertIn("ya hemos llegado al centro",self.text(1))
        self.assertIn("cuando el vehículo esté detenido y sea seguro",self.text(1))
        self.assertIn("not elapsed time or meeting punctuality",self.answer(1,5))

    def test_airport_duration_fare_and_surcharge_scoped(self):
        self.assertIn("calculo unos cuarenta minutos",self.text(2))
        self.assertIn("Para este trayecto acordamos veinte unidades, sin suplemento en este ejemplo",self.text(2))
        self.assertIn("confirmémoslo antes de salir",self.text(2))

    def test_airport_no_unsafe_speed_request_or_busy_road_literalism(self):
        self.assertIn("sin correr riesgos",self.text(2))
        self.assertEqual(self.gloss(2,5,"correr"),["to take; in correr riesgos: take risks"])
        self.assertIn("respetaré las normas",self.text(2))
        self.assertIn("puede estar congestionada",self.text(2))
        self.assertNotIn("carretera del aeropuerto puede estar ocupada",self.text(2))

    def test_flight_timing_includes_procedures_no_guarantee(self):
        self.assertIn("Mi vuelo sale en una hora y media",self.text(2))
        self.assertIn("contar también con los trámites",self.text(2))
        self.assertIn("No puedo garantizar que llegue al vuelo",self.text(2))
        self.assertIn("compañía aérea",self.text(2))

    def test_airport_luggage_seatbelt_and_actual_entrance_arrival(self):
        self.assertIn("Solo esta maleta, ya está en el maletero",self.text(2))
        self.assertIn("lleve puesto el cinturón",self.text(2))
        self.assertIn("Ya hemos llegado a la entrada del aeropuerto",self.text(2))
        self.assertIn("not confirmed flight boarding",self.answer(2,5))
        self.assertEqual(self.gloss(2,10,"puesto"),["on; in llevar puesto el cinturón"])

    def test_isfahan_timetable_is_example_with_three_departures(self):
        self.assertEqual(self.answer(3,1),"Isfahan")
        self.assertIn("En el horario de este ejemplo",self.text(3))
        self.assertEqual(self.answer(3,2),"10:30 a.m., 15:00 and 18:00")
        self.assertEqual(self.gloss(3,2,"mañana"),["morning"])

    def test_train_duration_and_seat_are_qualified(self):
        self.assertIn("unas cuatro horas, pero puede haber cambios o retrasos",self.text(3))
        self.assertIn("entre los asientos disponibles",self.text(3))
        self.assertIn("En este servicio sí",self.text(3))

    def test_train_class_fares_and_selected_three_oclock(self):
        self.assertIn("segunda clase cuesta ocho unidades y primera clase doce",self.text(3))
        self.assertIn("segunda clase para el tren de las tres, si queda una plaza",self.text(3))
        self.assertEqual(self.gloss(3,11,"queda"),["is available; of a seat"])

    def test_train_choice_not_issued_or_handed_over_yet(self):
        self.assertIn("Comprobaré la disponibilidad antes de emitirlo",self.text(3))
        self.assertIn("todavía no he entregado el billete",self.text(3))
        self.assertTrue(self.answer(3,5).startswith("No;"))

    def test_metro_ticket_office_machine_and_forty_unit_example(self):
        self.assertIn("en la taquilla o en la máquina junto a la entrada",self.text(4))
        self.assertIn("En este ejemplo cuesta cuarenta unidades",self.text(4))
        self.assertEqual(self.gloss(4,2,"junto"),["beside; in junto a"])

    def test_metro_zones_exclusions_not_unlimited_everywhere(self):
        self.assertIn("indicadas en sus condiciones; revisemos las zonas y exclusiones",self.text(4))
        self.assertNotIn("sin límites",self.text(4))
        self.assertIn("Este pase es solo de metro",self.text(4))
        self.assertIn("otro título de transporte",self.text(4))

    def test_metro_rechargeable_named_pass_requires_id_checks(self):
        self.assertIn("Es una tarjeta recargable",self.text(4))
        self.assertIn("Este pase es nominativo y requiere identificación",self.text(4))
        self.assertIn("qué documento se acepta antes de tramitarlo",self.text(4))
        self.assertEqual(self.gloss(4,7,"papel"),["paper"])

    def test_metro_validity_not_universal_first_day_and_not_issued(self):
        self.assertIn("cuándo empieza y termina cada periodo de validez",self.text(4))
        self.assertIn("no dé por hecho que empieza siempre el primer día del mes",self.text(4))
        self.assertIn("todavía no hemos emitido ni activado su pase",self.text(4))

    def test_transfer_red_three_green_four(self):
        self.assertIn("línea roja tres paradas y cambie a la verde",self.text(5))
        self.assertEqual(self.answer(5,3),"Four green stops to Universidad")
        self.assertEqual(self.gloss(5,2,"línea"),["transport line"])

    def test_transfer_platform_accent_direction_and_accessibility(self):
        self.assertIn("andén",self.text(5))
        self.assertNotIn(" anden",self.text(5))
        self.assertIn("no suponga que es el mismo andén",self.text(5))
        self.assertIn("dudas sobre accesibilidad o el andén",self.text(5))
        self.assertEqual(self.gloss(5,11,"sentido"),["line direction"])

    def test_transfer_ticket_terms_time_and_revalidation_not_unlimited(self):
        self.assertIn("el tiempo permitido y si debe validar de nuevo",self.text(5))
        self.assertIn("no todos los títulos son iguales",self.text(5))
        self.assertNotIn("tantas veces como quiera",self.text(5))
        self.assertEqual(self.gloss(5,8,"si"),["whether; indirect question"])

    def test_transfer_twenty_five_agreement_estimate_and_no_trip_yet(self):
        self.assertIn("Unos veinticinco minutos como orientación, incluido el cambio",self.text(5))
        self.assertNotIn("unas veinticinco minutos",self.text(5))
        self.assertIn("la espera y las incidencias pueden modificarlo",self.text(5))
        self.assertIn("aún no ha hecho el trayecto",self.text(5))

    def test_cycle_lane_not_safest_by_definition(self):
        self.assertIn("un carril junto al río",self.text(6))
        self.assertIn("reviso su estado y las conexiones",self.text(6))
        self.assertNotIn("es la ruta más segura",self.text(6))
        self.assertEqual(self.gloss(6,3,"su"),["its; the cycle lane’s condition"])

    def test_cycle_helmet_and_lights_not_zero_risk(self):
        self.assertIn("los cruces, la visibilidad y las normas locales",self.text(6))
        self.assertIn("el casco y las luces no eliminan todos los riesgos",self.text(6))
        self.assertTrue(self.answer(6,2).startswith("No;"))

    def test_cycle_habit_some_days_and_natural_weekend_expression(self):
        self.assertIn("Voy algunos días, según el tiempo y la ruta",self.text(6))
        self.assertIn("los fines de semana salgo por placer si puedo",self.text(6))
        self.assertNotIn("en el fin de semana",self.text(6))
        self.assertEqual(self.gloss(6,7,"tiempo"),["weather"])

    def test_cycle_fit_learning_and_gradual_start(self):
        self.assertIn("tallas, frenos y ajuste",self.text(6))
        self.assertIn("valorar mi comodidad y experiencia",self.text(6))
        self.assertIn("empezar poco a poco en un lugar adecuado para mi nivel",self.text(6))

    def test_cycle_shop_visit_proposed_not_purchase_or_first_ride(self):
        self.assertIn("visitar una tienda este fin de semana para informarnos",self.text(6))
        self.assertIn("sin obligación de comprar",self.text(6))
        self.assertIn("todavía no he comprado la bicicleta ni hemos hecho el primer paseo",self.text(6))

    def test_bus_wait_is_twenty_minutes_not_certain_timetable_delay(self):
        self.assertIn("Llevamos veinte minutos esperando",self.text(7))
        self.assertIn("no sabemos la causa ni cuánto falta",self.text(7))
        self.assertNotIn("veinte minutos de retraso",self.text(7))

    def test_bus_app_location_does_not_diagnose_breakdown(self):
        self.assertIn("¿estará averiado?",self.text(7))
        self.assertIn("No podemos concluirlo solo por esa ubicación",self.text(7))
        self.assertIn("puede estar desactualizada",self.text(7))
        self.assertIn("may be outdated",self.answer(7,2))

    def test_bus_taxi_not_only_guaranteed_option_and_safe_pickup(self):
        self.assertIn("depende también del tráfico y de cuándo llegue",self.text(7))
        self.assertEqual(self.gloss(7,8,"llegue"),["it arrives; third-person subjunctive, the taxi"])
        self.assertIn("comprobar coste y disponibilidad",self.text(7))
        self.assertIn("crucemos solo donde esté permitido y sea seguro",self.text(7))
        self.assertNotIn("es la única forma",self.text(7))

    def test_taxi_request_five_minute_estimate_not_arrived(self):
        self.assertIn("He solicitado un taxi; la app estima cinco minutos",self.text(7))
        self.assertIn("todavía no ha llegado",self.text(7))
        self.assertIn("not yet arrived",self.answer(7,4))

    def test_bus_meeting_and_next_punctuality_unconfirmed(self):
        self.assertIn("Avisaré de que puedo llegar tarde",self.text(7))
        self.assertIn("aún no sabemos si llegaremos a tiempo",self.text(7))
        self.assertIn("sin dar por hecho que el próximo autobús será puntual",self.text(7))

    def test_bag_company_known_taxi_number_missing(self):
        self.assertIn("Me dejé el bolso en el taxi",self.text(8))
        self.assertIn("Recuerdo la empresa, pero no anoté el número del taxi",self.text(8))
        self.assertEqual(self.gloss(8,3,"recuerdo"),["I remember"])

    def test_bag_friends_keep_informal_register(self):
        self.assertIn("¿Recuerdas la empresa",self.text(8))
        self.assertIn("Contacta con la empresa",self.text(8))
        self.assertIn("Anota la referencia",self.text(8))
        self.assertIn("mantén el contacto",self.text(8))
        self.assertNotIn("¿Recuerda la empresa",self.text(8))

    def test_bag_contents_past_tense_and_sensitive_document_caution(self):
        self.assertIn("Llevaba las llaves, la cartera y papeles de trabajo",self.text(8))
        self.assertNotIn("Hay mis llaves",self.text(8))
        self.assertIn("sin divulgar más datos de los necesarios",self.text(8))
        self.assertIn("documentos sensibles",self.text(8))
        self.assertEqual(self.gloss(8,8,"había"),["there were; impersonal in había tarjetas"])

    def test_bag_callback_hour_attempt_not_found_guarantee(self):
        self.assertIn("intentarán identificar el trayecto",self.text(8))
        self.assertIn("Intentarán llamarme dentro de una hora",self.text(8))
        self.assertIn("no han confirmado que lo hayan encontrado",self.text(8))

    def test_bag_prior_journey_twenty_minutes_office_to_home(self):
        self.assertIn("de la oficina a casa y duró unos veinte minutos",self.text(8))
        self.assertIn("office to home about twenty minutes",self.answer(8,4))

    def test_bag_collection_location_id_and_recovery_conditional(self):
        self.assertIn("Si lo localizan, confirma con la empresa dónde recogerlo",self.text(8))
        self.assertIn("qué comprobación de identidad piden",self.text(8))
        self.assertIn("no han confirmado que esté allí",self.text(8))
        self.assertIn("no podemos prometer que se recupere ni cuándo",self.text(8))

    def test_rental_title_names_reza_not_arash(self):
        self.assertEqual(self.draft(9)["title"]["fa"],"ماشین کرایه‌ای رضا")
        self.assertEqual(self.draft(9)["speakers"][0]["name"],"Reza")
        self.assertIn("He alquilado un coche",self.text(9))

    def test_rental_mountain_weather_and_duration_not_guaranteed(self):
        self.assertIn("Me gustaría ir a una zona montañosa",self.text(9))
        self.assertIn("revisaré el tiempo y el estado de las carreteras",self.text(9))
        self.assertIn("Calculo una hora y media",self.text(9))
        self.assertIn("no es una hora de llegada garantizada",self.text(9))
        self.assertEqual(self.gloss(9,3,"tiempo"),["weather"])

    def test_rental_natural_ven_and_trae_commands(self):
        self.assertIn("Ven tú y trae agua",self.text(9))
        self.assertNotIn("solo trae tú",self.text(9))
        self.assertEqual(self.gloss(9,7,"ven"),["come; informal command"])
        self.assertEqual(self.gloss(9,7,"trae"),["bring; informal command"])

    def test_rental_costs_coverage_excess_and_authorized_drivers(self):
        self.assertIn("combustible, peajes, cobertura, franquicia",self.text(9))
        self.assertIn("sin suponer que todo está incluido",self.text(9))
        self.assertIn("la hora, el lugar y los conductores autorizados",self.text(9))

    def test_rental_sunday_return_and_eight_am_meeting_planned(self):
        self.assertIn("el domingo por la noche",self.text(9))
        self.assertIn("en tu casa a las ocho de la mañana, si antes confirmamos",self.text(9))
        self.assertEqual(self.gloss(9,10,"mañana"),["morning"])
        self.assertEqual(self.gloss(9,10,"quedar"),["to arrange to meet"])

    def test_rental_arranged_but_outing_and_return_not_occurred(self):
        self.assertIn("sin usar el teléfono mientras conduzca",self.text(9))
        self.assertIn("el alquiler está hecho, pero la salida y la devolución aún no han ocurrido",self.text(9))
        self.assertEqual(self.answer(9,5),"Rental arranged; outing and return not yet")

    def test_reprint_identity_reference_and_booking_checks(self):
        self.assertIn("comprobar la reserva",self.text(10))
        self.assertIn("mi pasaporte y la referencia",self.text(10))
        self.assertIn("He localizado esta reserva",self.text(10))
        self.assertEqual(self.gloss(10,2,"la"),["the; feminine singular","the; feminine singular","it; the booking reference"])

    def test_reprint_free_only_in_this_case(self):
        self.assertIn("reimpresión sin cargo en este caso",self.text(10))
        self.assertIn("no es una regla de todos los billetes",self.text(10))

    def test_reprint_one_minute_estimate_five_to_departure_no_guarantee(self):
        self.assertIn("Estimo un minuto",self.text(10))
        self.assertIn("Según el horario sale en cinco minutos",self.text(10))
        self.assertIn("no puedo garantizar que llegue al tren",self.text(10))

    def test_reprint_handed_over_left_gate_but_no_boarding(self):
        self.assertIn("La reimpresión está lista, aquí tiene el billete",self.text(10))
        self.assertIn("la puerta indicada está a su izquierda",self.text(10))
        self.assertIn("confirme también el panel",self.text(10))
        self.assertIn("todavía no he embarcado",self.text(10))
        self.assertEqual(self.gloss(10,8,"lista"),["ready; feminine"])

    def test_digital_ticket_not_any_screenshot_or_photo(self):
        self.assertIn("Si su servicio admite billete digital",self.text(10))
        self.assertIn("no todos aceptan cualquier captura",self.text(10))
        self.assertIn("sin suponer que una foto sustituye siempre al billete",self.text(10))
        self.assertIn("boarding unconfirmed",self.answer(10,5))

    def test_collision_reports_from_sidewalk_not_entering_roadway(self):
        self.assertIn("Estoy en la acera, fuera de la calzada",self.text(11))
        self.assertIn("ubicación exacta",self.text(11))
        self.assertIn("si hay peligro donde está, aléjese sin exponerse",self.text(11))

    def test_collision_no_diagnosis_or_entrapment_certainty(self):
        self.assertIn("una persona parece herida",self.text(11))
        self.assertIn("no puedo valorar su estado ni si hay alguien atrapado",self.text(11))
        self.assertEqual(self.gloss(11,3,"si"),["whether; indirect question"])

    def test_collision_witness_does_not_direct_traffic_or_investigate(self):
        self.assertIn("no voy a entrar en la calzada ni a dirigir los coches",self.text(11))
        self.assertIn("No tocaré los vehículos ni me acercaré para investigar",self.text(11))
        self.assertNotIn("les digo a los demás conductores que usen",self.text(11))
        self.assertIn("siga las indicaciones del servicio de emergencias",self.text(11))

    def test_collision_salvo_senses_and_vehicle_positions(self):
        self.assertEqual(self.gloss(11,6,"salvo"),["safe; in a salvo","except; unless"])
        self.assertIn("un coche azul frente a una furgoneta blanca",self.text(11))
        self.assertIn("no sé qué causó la colisión",self.text(11))
        self.assertEqual(self.gloss(11,8,"sus"),["their; the vehicles’ positions"])

    def test_collision_crews_arrive_but_outcome_and_fault_unknown(self):
        self.assertIn("Ahora veo llegar a los equipos de emergencia",self.text(11))
        self.assertIn("me mantendré apartada",self.text(11))
        self.assertIn("no hace falta determinar la culpa para pedir ayuda",self.text(11))
        self.assertIn("no confirma por sí sola la gravedad ni el desenlace",self.text(11))
        self.assertEqual(self.gloss(11,14,"segura"),["safe; feminine, addressing Elham"])

    def test_traffic_llevamos_half_hour_not_incorrect_estamos_durante(self):
        self.assertIn("Llevamos media hora detenidos",self.text(12))
        self.assertNotIn("estamos atrapados durante media hora",self.text(12))
        self.assertIn("no podemos afirmar que haya un accidente",self.text(12))

    def test_traffic_passenger_navigation_driver_no_phone(self):
        self.assertIn("mientras yo me concentro en conducir",self.text(12))
        self.assertIn("yo consultaré la ruta; no mires el teléfono",self.text(12))
        self.assertIn("Yo puedo enviar el aviso como pasajera",self.text(12))
        self.assertIn("tú sigue atento a la vía",self.text(12))

    def test_traffic_actual_signs_safe_turn_and_no_abrupt_return(self):
        self.assertIn("confirma las señales reales antes de girar",self.text(12))
        self.assertIn("Las señales permiten el giro y puedo hacerlo con seguridad",self.text(12))
        self.assertIn("otra opción legal sin maniobras bruscas",self.text(12))
        self.assertIn("sin acelerar por la prisa",self.text(12))

    def test_traffic_conduce_keeps_informal_register(self):
        self.assertIn("Conduce con cuidado",self.text(12))
        self.assertNotIn("conduzca con cuidado",self.text(12))
        self.assertEqual(self.gloss(12,8,"conduce"),["drive; informal command"])

    def test_traffic_counterfactual_unknown_and_not_universal_better_route(self):
        self.assertIn("qué habría pasado si hubiéramos seguido",self.text(12))
        self.assertIn("sin suponer que cambiar de ruta sea siempre mejor que esperar",self.text(12))
        self.assertIn("no demuestra cuánto tiempo ahorraremos",self.text(12))

    def test_traffic_arrival_but_no_measured_savings_or_deadline(self):
        self.assertIn("Ya hemos llegado al centro",self.text(12))
        self.assertIn("no hemos medido el tiempo ahorrado ni confirmado si cumplimos algún horario",self.text(12))
        self.assertIn("hemos completado este trayecto",self.text(12))
        self.assertIn("time saved or deadline compliance unconfirmed",self.answer(12,5))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","09","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_has_no_errors(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):
            result=main(["--language","es","--category","09","--studio","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("0 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t09-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
