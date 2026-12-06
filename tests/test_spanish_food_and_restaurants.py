"""Spanish food and restaurants: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "05 - غذا و رستوران"
COUNTS = [8, 8, 9, 10, 10, 10, 12, 13, 12, 14, 14, 16]
GENDERS = [['man', 'woman'],
 ['man', 'man'],
 ['woman', 'man'],
 ['man', 'man'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'woman'],
 ['man', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['woman', 'man'],
 ['man', 'woman']]
SOURCE_HASHES = {'01': '078ec69d70cb7e516243d2827401e11ba15c3bc2d7e497808a02b7b9263c3a10',
 '02': '4df62c83aa41bb4cc86c4200b0f31683aae6620257022b10d4f93c3759531dab',
 '03': '9c47d1af219b281cf0586c7b7704e1e6b7381b3b894c12d4d5e530a1f0a546a8',
 '04': '98b8041234c35aa69f92f68375501d4d0148ae377c276b847634cd9b20dfcffa',
 '05': 'e887c2c22ef7173aa08ae17d7ac050d8495b9c50d7b4bc23de644922eff3d552',
 '06': 'c9748a0189902a34ba61e763b3bf895c8b06e6461c4d2d0e2091fa74af1199c6',
 '07': '3c4fbed7965cc7960952dfeb0702b88cd7d825c1531e21e1d8e6a31513a04dfa',
 '08': '38c701e808507d2676e019c6a4323ded188244c452f4c7b6f5dfddcbd771eaf4',
 '09': 'ae1e813c15496c75c368cbcfd885277245d7f8d3ceaee645aaef6b6a53e90837',
 '10': '2c4089aa0894e503532a149f09d9559a5bec23ad29e708bc61dc73a10e4b4437',
 '11': '0a90747a3eb461f85f8def88742eb665ed3b0aeb2e93ab40d5fcb6b3fff07ed9',
 '12': '6c170a1e4ec7fbbfc88d5cc6f622c1909b23418709d6b394999a3bf0dd59fcf0'}


class SpanishFoodAndRestaurantsTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+49}"])
                self.assertEqual(d["dialogueId"], f"es-t05-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("food-and-restaurants", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_studio_does_not_silently_pad_short_sources(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 3:
                with self.assertRaisesRegex(InvalidDraft, "turn count outside accepted range"):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 136)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1025)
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

    def test_coffee_has_hot_milk_and_no_sugar(self):
        self.assertEqual(self.answer(1,2),"Milk, no sugar")
        self.assertEqual(self.answer(1,3),"Hot")
        self.assertIn("prefiere la leche caliente o fría",self.text(1))
        self.assertIn("cuenta con el café",self.text(1))

    def test_departure_and_delivery_not_confused(self):
        self.assertEqual(self.answer(1,4),"In about ten minutes")
        self.assertTrue(self.answer(1,5).startswith("No;"))
        self.assertIn("traeré todo junto",self.text(1))

    def test_bill_is_not_counts(self):
        self.assertEqual(self.gloss(1,4,"cuenta"),["bill"])
        self.assertEqual(self.gloss(3,6,"cuenta"),["bill"])
        self.assertIn("taking into account",self.gloss(10,8,"cuenta")[0])

    def test_lunch_components_and_salad_routine(self):
        self.assertEqual(self.answer(2,2),"Rice, grilled chicken and salad")
        self.assertEqual(self.answer(2,3),"Every morning")
        self.assertEqual(self.gloss(2,4,"mañana"),["morning"])
        self.assertIn("fifteen minutes",self.answer(2,4))

    def test_food_ready_is_not_a_list(self):
        self.assertEqual(self.gloss(2,6,"lista"),["ready; feminine"])
        self.assertEqual(self.gloss(9,10,"lista"),["ready; feminine"])
        self.assertIn("estará lista",self.text(2))

    def test_se_los_refers_to_sina_and_two_ordered_items(self):
        self.assertEqual(self.gloss(2,8,"se"),["to you; replaces le before los"])
        self.assertEqual(self.gloss(2,8,"los"),["them; water and the plate of food"])
        self.assertIn("water and the plate",self.answer(2,5))

    def test_tea_plural_and_sandwich_have_standard_accents(self):
        self.assertIn("dos tés y un sándwich",self.text(3))
        self.assertNotIn("dos tes",self.text(3))
        self.assertNotIn("sandwich",self.text(3))
        self.assertEqual(self.answer(3,2),"Two teas and a sandwich")

    def test_practice_bill_arithmetic_is_explained_without_currency(self):
        self.assertIn("a una unidad cada una",self.text(3))
        self.assertIn("a tres unidades",self.text(3))
        self.assertEqual(self.answer(3,3),"Five units")
        self.assertIn("no real currency",self.draft(3)["learning"]["questions"][2]["explanation"]["en"])

    def test_service_inclusion_is_this_bill_only(self):
        self.assertEqual(self.answer(3,4),"Yes, in this bill")
        self.assertIn("en esta cuenta está incluido",self.text(3))

    def test_card_commands_are_consistently_formal(self):
        self.assertIn("inserte su tarjeta e introduzca el código",self.text(3))
        self.assertNotIn("introduce el código",self.text(3))
        self.assertIn("should not be shared",self.draft(3)["learning"]["grammar"][4]["explanation"]["en"])

    def test_customer_has_receipt_not_issues_receipt(self):
        self.assertIn("después le daré el recibo",self.text(3))
        self.assertIn("el pago está confirmado y ya tengo el recibo",self.text(3))
        self.assertIn("customer has the receipt",self.answer(3,5))
        self.assertEqual(self.gloss(3,9,"pago"),["payment; noun"])

    def test_table_is_four_people_now_with_no_reservation(self):
        self.assertEqual(self.answer(4,1),"A table for four now")
        self.assertEqual(self.answer(4,2),"No")
        self.assertEqual(self.answer(4,3),"Near the window")
        self.assertEqual(self.gloss(4,3,"reserva"),["reservation"])

    def test_menus_not_letters_and_order_still_pending(self):
        self.assertEqual(self.gloss(4,6,"cartas"),["menus"])
        self.assertEqual(self.gloss(4,9,"carta"),["menu"])
        self.assertEqual(self.answer(4,4),"Menus and water for everyone")
        self.assertTrue(self.answer(4,5).startswith("No;"))

    def test_formal_plural_follow_and_address_group(self):
        self.assertIn("síganme",self.text(4))
        self.assertIn("formal plural",self.gloss(4,8,"síganme")[0])
        self.assertEqual(self.gloss(4,4,"les"),["to you; formal plural"])

    def test_dish_ingredients_and_fried_onion_not_all_food(self):
        self.assertEqual(self.answer(5,2),"Rice, lentils and fried onion")
        self.assertIn("does not call every ingredient fried",self.draft(5)["learning"]["grammar"][1]["explanation"]["en"])
        self.assertEqual(self.gloss(5,2,"hecho"),["made"])

    def test_mild_flavor_and_sides_not_medical_health_claim(self):
        self.assertEqual(self.answer(5,3),"Mild with a little seasoning")
        self.assertEqual(self.answer(5,4),"Plain yogurt, fresh vegetables and bread")
        self.assertNotIn("saludable",self.text(5))
        self.assertIn("comes with",self.gloss(5,5,"lleva")[0])

    def test_tasting_and_enjoyment_are_future_not_guaranteed(self):
        self.assertIn("lo voy a probar",self.text(5))
        self.assertIn("Espero que me guste",self.text(5))
        self.assertTrue(self.answer(5,5).startswith("No;"))

    def test_takeaway_pizza_size_and_extras(self):
        self.assertEqual(self.answer(6,1),"A takeaway pizza")
        self.assertIn("Large pepperoni",self.answer(6,2))
        self.assertIn("con queso extra si es posible",self.text(6))
        self.assertEqual(self.answer(6,3),"A bottle of water")

    def test_takeaway_time_is_estimate_and_name_unanswered(self):
        self.assertEqual(self.answer(6,4),"Fifteen units; about twenty minutes")
        self.assertIn("calculamos unos veinte minutos",self.text(6))
        self.assertIn("me dice su nombre",self.text(6))
        self.assertTrue(self.answer(6,5).startswith("No;"))

    def test_tree_nuts_and_almonds_are_named_explicitly(self):
        self.assertIn("alergia a las almendras y a otros frutos de cáscara",self.text(7))
        self.assertIn("cross-contact",self.answer(7,1))
        self.assertNotIn("alergia a las nueces",self.text(7))

    def test_decirlo_drops_incorrect_written_accent(self):
        self.assertIn("Gracias por decirlo",self.text(7))
        self.assertNotIn("decírlo",self.text(7))
        self.assertIn("no written accent",self.gloss(7,2,"decirlo")[0])

    def test_recipe_claim_is_not_completed_label_check(self):
        self.assertIn("la receta no lleva esos frutos",self.text(7))
        self.assertIn("aún tenemos que revisar las etiquetas",self.text(7))
        self.assertTrue(self.answer(7,2).startswith("No;"))
        self.assertEqual(self.gloss(7,4,"productos"),["food products"])

    def test_shared_equipment_prevents_safety_assurance(self):
        self.assertIn("algunos equipos compartidos",self.text(7))
        self.assertIn("no pueden garantizar",self.text(7))
        self.assertIn("Some are shared",self.answer(7,3))
        self.assertNotIn("sin ninguna preocupación",self.text(7))

    def test_nigar_declines_dish_and_no_other_order_is_recorded(self):
        self.assertEqual(self.answer(7,4),"Not to order this dish")
        self.assertIn("no hemos tomado ningún pedido de comida",self.text(7))
        self.assertTrue(self.answer(7,5).startswith("No;"))
        self.assertEqual(self.gloss(7,10,"seguro"),["safe"])

    def test_female_server_is_addressed_with_clara(self):
        self.assertEqual(self.draft(7)["speakers"][1]["gender"],"woman")
        self.assertIn("Gracias por ser clara",self.text(7))

    def test_wrong_order_is_grilled_versus_fried_fish(self):
        self.assertIn("pescado a la parrilla con arroz",self.text(8))
        self.assertIn("este pescado está frito",self.text(8))
        self.assertEqual(self.answer(8,1),"Fried fish arrived instead of grilled fish")

    def test_pedido_noun_and_participle_get_separate_cards(self):
        self.assertEqual(self.gloss(8,2,"pedido"),["order; noun","ordered; participle of pedir"])
        self.assertIn("qué había pedido",self.text(8))

    def test_replacement_timing_and_other_dishes_are_distinct(self):
        self.assertIn("kitchen’s estimate",self.answer(8,2))
        self.assertIn("Ready and can be served",self.answer(8,3))
        self.assertIn("mientras espera",self.text(8))
        self.assertIn("their",self.gloss(8,5,"su")[0])

    def test_charge_adjustment_does_not_make_whole_meal_free(self):
        self.assertIn("solo el que pidió",self.text(8))
        self.assertIn("ordered dish is charged",self.answer(8,4))
        self.assertNotIn("todo gratis",self.text(8))

    def test_replacement_not_delivered_at_end(self):
        self.assertIn("todavía se está preparando",self.text(8))
        self.assertIn("aún no he recibido el plato",self.text(8))
        self.assertTrue(self.answer(8,5).startswith("No;"))

    def test_restaurant_suggestion_comes_from_reviews_not_visit(self):
        self.assertIn("Según esas opiniones",self.text(9))
        self.assertIn("aún no he ido",self.text(9))
        self.assertIn("Reviews she read",self.answer(9,2))

    def test_requested_table_time_ready_time_and_drive_are_distinct(self):
        self.assertEqual(self.answer(9,3),"Seven")
        self.assertIn("Half past six if confirmed",self.answer(9,4))
        self.assertIn("about ten minutes by car",self.answer(9,4))
        self.assertIn("si se confirma la reserva",self.text(9))

    def test_reservation_unconfirmed_and_alternative_conditional(self):
        self.assertIn("todavía no tenemos confirmación",self.text(9))
        self.assertIn("Si no hay mesa",self.text(9))
        self.assertTrue(self.answer(9,5).startswith("No;"))
        self.assertIn("whether",self.gloss(9,6,"si")[0])

    def test_gustar_alternative_choice_is_singular(self):
        self.assertIn("¿Qué te gustó más",self.text(10))
        self.assertNotIn("Qué te gustaron",self.text(10))
        self.assertIn("la carne en sí o los acompañamientos",self.text(10))
        self.assertIn("itself",self.gloss(10,3,"sí")[0])

    def test_steak_doneness_is_preference_not_safety_standard(self):
        self.assertIn("en el punto que pedí",self.text(10))
        self.assertIn("does not define a food-safety standard",self.draft(10)["learning"]["grammar"][1]["explanation"]["en"])

    def test_homemade_ice_cream_is_waiters_report(self):
        self.assertIn("el camarero dijo que el helado era casero",self.text(10))
        self.assertEqual(self.answer(10,3),"The waiter")

    def test_fair_price_differs_from_exactly_table(self):
        self.assertEqual(self.gloss(4,5,"justo"),["exactly"])
        self.assertEqual(self.gloss(10,7,"justo"),["fair; of price"])
        self.assertEqual(self.gloss(10,13,"recuerdo"),["I remember; first-person verb"])

    def test_recommendation_not_guarantee_and_return_only_tentative(self):
        self.assertIn("quizá el próximo mes",self.text(10))
        self.assertIn("no como una garantía",self.text(10))
        self.assertIn("otra visita podría ser diferente",self.text(10))
        self.assertTrue(self.answer(10,5).startswith("No;"))

    def test_engagement_guest_count_is_approximate(self):
        self.assertIn("Más o menos cincuenta",self.text(11))
        self.assertIn("about fifty",self.answer(11,1))
        self.assertIn("approximately",self.gloss(11,3,"menos")[0])

    def test_vegetarian_alternative_does_not_cover_all_needs(self):
        self.assertIn("sin suponer que eso cubra todas las necesidades",self.text(11))
        self.assertIn("confirmemos también una alternativa vegetariana",self.text(11))
        self.assertIn("to confirm",self.answer(11,2))

    def test_drinks_are_choices_not_pressure(self):
        self.assertIn("Agua, té y zumo",self.text(11))
        self.assertIn("sin presionar a nadie",self.text(11))
        self.assertIn("cake and fruit",self.answer(11,3))
        self.assertIn("drinks",self.gloss(11,9,"toma")[0])

    def test_labels_do_not_replace_cross_contact_checks(self):
        self.assertIn("cómo gestionan el contacto cruzado",self.text(11))
        self.assertIn("no sustituyen esa comprobación",self.text(11))
        self.assertTrue(self.answer(11,4).startswith("No;"))

    def test_demoselo_command_and_menu_are_draft_not_final(self):
        self.assertIn("démoselo al restaurante",self.text(11))
        self.assertNotIn("dámoselo",self.text(11))
        self.assertIn("todavía no tenemos un menú final",self.text(11))
        self.assertIn("Draft;",self.answer(11,5))
        self.assertEqual(self.gloss(11,14,"final"),["final"])

    def test_chef_role_not_a_medical_consultation(self):
        self.assertIn("soy el jefe de cocina",self.text(12))
        self.assertIn("Customer feedback to the chef",self.answer(12,1))
        self.assertEqual(self.draft(12)["speakers"][0]["name"],"Dr. Ahmadi")

    def test_fish_sourcing_is_this_morning_and_sauce_is_team_recipe(self):
        self.assertIn("Para el servicio de hoy",self.text(12))
        self.assertIn("esta mañana en el puerto",self.text(12))
        self.assertIn("una receta de nuestro equipo",self.text(12))
        self.assertEqual(self.gloss(12,5,"mañana"),["morning"])
        self.assertIn("not a general safety guarantee",self.draft(12)["learning"]["questions"][2]["explanation"]["en"])

    def test_past_taste_and_attention_idiom_are_contextual(self):
        self.assertIn("hubiera probado antes",self.text(12))
        self.assertEqual(self.gloss(12,8,"tenía"),["had; of the dish’s flavor"])
        self.assertIn("caught",self.gloss(12,6,"llamó")[0])
        self.assertEqual(self.gloss(12,9,"gusto"),["taste; preference"])

    def test_feedback_will_be_passed_on_not_already_delivered(self):
        self.assertEqual(self.answer(12,4),"Passing feedback to the team")
        self.assertIn("Le transmitiré sus palabras al equipo",self.text(12))
        self.assertEqual(self.gloss(12,11,"le"),["to it; the chef’s team"])

    def test_return_is_wish_without_confirmed_future_booking(self):
        self.assertIn("aún no tenemos fecha",self.text(12))
        self.assertIn("sin dar por hecha una reserva futura",self.text(12))
        self.assertIn("no date or confirmed booking",self.answer(12,5))
        self.assertIn("friends",self.gloss(12,16,"les")[0])

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","05","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_three_short_preserved_sources(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):result=main(["--language","es","--category","05","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("3 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t05-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
