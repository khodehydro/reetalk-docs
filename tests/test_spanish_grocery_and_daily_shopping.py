"""Spanish grocery and daily shopping: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "06 - خرید روزانه و سوپرمارکت"
COUNTS = [8, 10, 10, 10, 10, 10, 10, 10, 12, 12, 14, 16]
GENDERS = [['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman']]
SOURCE_HASHES = {'01': '8eb05412da28e72b3170adc31c6af93879a7b7f20e64793a80cad1a1facf6efe',
 '02': '279e48b3dc7a2ef4ef39e90ded8aa8cf3c6362f089291d00afa8e5a8f57ee800',
 '03': '4eb3d6451655451c672956f38dd3cde3ef9a1699ecd9cfddba7eb711424b6419',
 '04': '794a2a6e83f817033411eec70672b0eb5202085763a177e63635d06d5479be02',
 '05': 'd193f801b85559d372e3e2fe8c80fdc753faff4c29cc6b1584789ab2b0793539',
 '06': 'f2ace20d2357090c9147433295783016da3a3697b127eecc1aa8d24176b87512',
 '07': '6041e081fc116610640c6270d51db18ed8b59cce421a1a97d73a5c3fede1b39a',
 '08': 'd95fc14fe17ad919b0129a690cf83954bbcb5e07f67a556e5a71fa0defefd5c2',
 '09': 'eadd0147a3c360d9988dd8bbcfe4604a411d07078cecd34918dae040488a3a82',
 '10': '7dcdee77645771356e9b43e58b515450ec92877c1a8000a2d2e7207e394a3d71',
 '11': '80c488cdadbdd3601becb62d880077355bad88c81e76595227c0a2de042d9811',
 '12': '6e4d3da7f6ed1e7171f8eb38853a6066336b550a88279d5174ba5cbe76f70424'}


class SpanishGroceryAndDailyShoppingTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+61}"])
                self.assertEqual(d["dialogueId"], f"es-t06-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("grocery-and-daily-shopping", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_studio_does_not_silently_pad_short_sources(self):
        for n, d in enumerate(self.drafts, 1):
            if n == 1:
                with self.assertRaisesRegex(InvalidDraft, "turn count outside accepted range"):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 132)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1038)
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

    def test_apple_quantity_unit_price_and_total_are_distinct(self):
        self.assertEqual(self.answer(1,1),"A kilogram of apples")
        self.assertEqual(self.answer(1,2),"Both are three units")
        self.assertIn("¿a cuánto está el kilogramo?",self.text(1))
        self.assertIn("no real currency",self.draft(1)["learning"]["questions"][1]["explanation"]["en"])

    def test_apple_arrival_is_this_morning_not_tomorrow(self):
        self.assertEqual(self.answer(1,3),"This morning")
        self.assertEqual(self.gloss(1,3,"mañana"),["morning"])
        self.assertEqual(self.gloss(1,3,"llegaron"),["arrived"])
        self.assertNotIn("jardín",self.text(1))

    def test_apple_bag_pronoun_and_handovers_are_explicit(self):
        self.assertEqual(self.gloss(1,5,"las"),["them; the apples"])
        self.assertIn("aquí tiene el dinero",self.text(1))
        self.assertIn("aquí tiene su bolsa",self.text(1))
        self.assertIn("hands over the bag",self.answer(1,5))

    def test_pasteurized_milk_location_and_glass_bottle(self):
        self.assertIn("sección de refrigerados, al fondo del pasillo",self.text(2))
        self.assertIn("botellas de vidrio a la izquierda",self.text(2))
        self.assertIn("Refrigerated section",self.answer(2,2))
        self.assertEqual(self.answer(2,4),"Two units")

    def test_milk_types_are_both_packaged_not_raw_fresh_dichotomy(self):
        self.assertIn("ambos tipos vienen en envases",self.text(2))
        self.assertIn("La UHT está en el estante central",self.text(2))
        self.assertNotIn("leche fresca además de la leche empaquetada",self.text(2))
        self.assertTrue(self.answer(2,3).startswith("No;"))
        self.assertEqual(self.gloss(2,4,"tipos"),["types"])

    def test_milk_label_checks_and_purchase_are_not_complete(self):
        self.assertIn("indicaciones de conservación",self.text(2))
        self.assertIn("voy a buscar una y a revisar la etiqueta",self.text(2))
        self.assertTrue(self.answer(2,5).startswith("No;"))
        self.assertEqual(self.gloss(2,8,"cuesta"),["costs"])

    def test_checkout_request_and_attached_plural_object(self):
        self.assertIn("puede cobrarme estos artículos",self.text(3))
        self.assertNotIn("tomar mis artículos",self.text(3))
        self.assertIn("póngalos aquí en el mostrador",self.text(3))
        self.assertEqual(self.gloss(3,2,"los"),["them; the items"])

    def test_eight_items_two_promotions_and_twelve_total(self):
        self.assertEqual(self.answer(3,2),"Eight items; two on promotion")
        self.assertEqual(self.answer(3,3),"Twelve units")
        self.assertEqual(self.gloss(3,4,"aplicado"),["applied; of a discount"])
        self.assertNotIn("diligent",str(self.draft(3)["learning"]["words"]))

    def test_card_selected_and_receipt_after_confirmation(self):
        self.assertEqual(self.answer(3,4),"Card or cash; card chosen")
        self.assertIn("ticket cuando se confirme el pago",self.text(3))
        self.assertIn("El pago ya está confirmado y tengo el ticket",self.text(3))
        self.assertEqual(self.answer(3,5),"Payment confirmed and customer has receipt")
        self.assertEqual(self.gloss(3,8,"use"),["use; formal command"])

    def test_bread_prices_are_one_and_one_and_half(self):
        self.assertEqual(self.answer(4,2),"One unit and one and a half units")
        self.assertEqual(self.answer(4,1),"Two loaves of warm bread")
        self.assertEqual(self.answer(4,3),"Two units; paper")

    def test_wrapping_is_paper_not_social_role_or_warmth_guarantee(self):
        self.assertEqual(self.gloss(4,6,"papel"),["paper"])
        self.assertEqual(self.gloss(4,6,"las"),["them; the two loaves"])
        self.assertNotIn("mantengan calientes",self.text(4))

    def test_bakery_time_not_guaranteed_future_stock(self):
        self.assertEqual(self.answer(4,4),"Four in the morning")
        self.assertIn("En esta panadería",self.text(4))
        self.assertIn("preguntar por la disponibilidad",self.text(4))
        self.assertTrue(self.answer(4,5).startswith("No;"))
        self.assertNotIn("reservamos",self.text(4))

    def test_meat_half_kilo_fine_texture_and_dinner_intention(self):
        self.assertEqual(self.gloss(5,1,"medio"),["half; of a kilogram"])
        self.assertEqual(self.gloss(5,2,"la"),["it; the meat"])
        self.assertEqual(self.answer(5,2),"Finely")
        self.assertIn("esta noche quiero preparar kofta",self.text(5))

    def test_parsley_bunch_not_flower_bouquet_and_total(self):
        self.assertIn("un manojo de perejil fresco y dos cebollas",self.text(5))
        self.assertNotIn("un ramo",self.text(5))
        self.assertEqual(self.answer(5,3),"A bunch of parsley and two onions")
        self.assertEqual(self.answer(5,4),"Five units; four meat and one vegetables")

    def test_meat_freshness_not_substitute_for_storage_directions(self):
        self.assertIn("mantenga la carne refrigerada",self.text(5))
        self.assertIn("conservación y preparación del envase",self.text(5))
        self.assertNotIn("úsela hoy para el mejor sabor",self.text(5))
        self.assertIn("still planned",self.answer(5,5))

    def test_bag_free_policy_is_this_shop_not_universal(self):
        self.assertIn("Aquí ofrecemos",self.text(6))
        self.assertIn("en esta tienda también es gratuita",self.text(6))
        self.assertEqual(self.answer(6,2),"Reusable, including the larger size")
        self.assertIn("universal",self.draft(6)["learning"]["grammar"][1]["explanation"]["en"])

    def test_reusable_impact_depends_on_material_and_use(self):
        self.assertIn("depende del material y del uso",self.text(6))
        self.assertIn("procuraré usarla muchas veces",self.text(6))
        self.assertIn("not automatically better",self.answer(6,3))
        self.assertEqual(self.gloss(6,4,"uso"),["use; noun"])

    def test_bag_reply_is_formal_singular_and_enough_degree(self):
        self.assertIn("aquí tiene una más grande",self.text(6))
        self.assertNotIn("aquí tienen las",self.text(6))
        self.assertEqual(self.gloss(6,7,"lo"),["degree marker in lo bastante: enough"])
        self.assertIn("comfortable carrying needs checking",self.answer(6,5))

    def test_bag_help_is_offer_not_report_of_arrival_home(self):
        self.assertIn("puedo ayudarle a llevarlos hasta la entrada",self.text(6))
        self.assertTrue(self.answer(6,5).startswith("No;"))

    def test_household_basics_and_existing_stock(self):
        self.assertEqual(self.answer(7,2),"Rice, oil, tea and cleaning products")
        self.assertEqual(self.answer(7,3),"Onions and potatoes present; add tomatoes and cucumbers")
        self.assertEqual(self.gloss(7,2,"productos"),["cleaning products"])
        self.assertIn("Hagamos una lista",self.text(7))

    def test_orange_juice_only_if_discounted(self):
        self.assertEqual(self.answer(7,4),"Orange juice")
        self.assertIn("zumo de naranja solo si está en oferta",self.text(7))
        self.assertIn("is needed",self.gloss(7,5,"hace")[0])

    def test_friday_market_not_necessarily_cheaper_and_list_not_guarantee(self):
        self.assertIn("viernes por la mañana",self.text(7))
        self.assertIn("sin suponer que todo sea más barato",self.text(7))
        self.assertIn("La lista puede ayudarnos",self.text(7))
        self.assertIn("Neither lower prices",self.answer(7,5))

    def test_needed_neuter_marker_and_relative_what_are_distinct(self):
        self.assertEqual(self.gloss(7,10,"lo"),[
            "neuter nominal marker in lo necesario: what is needed", "in lo que: what"])

    def test_market_crowd_and_comparison_are_local_observations(self):
        self.assertIn("esta mañana",self.text(8))
        self.assertIn("vayamos despacio y cuidemos las bolsas",self.text(8))
        self.assertIn("quiero comparar sus precios",self.text(8))
        self.assertTrue(self.answer(8,3).startswith("No;"))
        self.assertEqual(self.gloss(8,3,"los"),["the ones; stands for prices"])

    def test_market_food_list_bread_honey_and_carrying(self):
        self.assertIn("fruta, queso y hierbas frescas",self.text(8))
        self.assertEqual(self.answer(8,4),"Two loaves and some honey")
        self.assertIn("Compraré dos barras",self.text(8))
        self.assertEqual(self.answer(8,5),"Niloufar the light ones; Navid the heavy ones")
        self.assertEqual(self.gloss(8,4,"compras"),["you buy; second-person verb"])

    def test_expired_yogurt_is_explicitly_use_by_two_days_past(self):
        self.assertIn("Dice fecha de caducidad y pasó hace dos días",self.text(9))
        self.assertEqual(self.answer(9,2),"Use-by, two days past")
        self.assertIn("no voy a probarlo",self.text(9))

    def test_tell_staff_not_put_expired_yogurt_back_on_sale(self):
        self.assertIn("Avisemos al personal",self.text(9))
        self.assertIn("no lo dejemos otra vez a la venta",self.text(9))
        self.assertEqual(self.gloss(9,4,"personal"),["staff; noun"])
        self.assertIn("Do not taste",self.answer(9,3))

    def test_best_before_and_use_by_differ_and_no_purchase_yet(self):
        self.assertIn("consumo preferente no significa lo mismo",self.text(9))
        self.assertIn("Aún no hemos comprado ningún yogur",self.text(9))
        self.assertTrue(self.answer(9,5).startswith("No;"))

    def test_other_yogurt_week_remaining_not_storage_guarantee(self):
        self.assertIn("una semana hasta la fecha de caducidad",self.text(9))
        self.assertIn("no garantiza por sí solo",self.text(9))
        self.assertIn("no solo su posición",self.text(9))
        self.assertIn("no guarantee",self.answer(9,4))

    def test_yes_and_itself_in_one_turn_have_different_glosses(self):
        self.assertEqual(self.gloss(9,7,"sí"),["yes","itself; in por sí solo: by itself"])
        self.assertIn("itself",self.gloss(11,6,"sí")[0])

    def test_yogurt_spelling_and_informal_address_fixed(self):
        self.assertIn("pasarlo por alto",self.text(9))
        self.assertNotIn("pasarrlo",self.text(9))
        self.assertIn("comprueba también las fechas",self.text(9))
        self.assertNotIn("compruebe también las fechas",self.text(9))

    def test_organic_not_pesticide_free_or_guaranteed_healthier(self):
        self.assertIn("sin suponer que orgánico signifique ausencia de pesticidas",self.text(10))
        self.assertIn("no demuestra que un alimento sea más seguro o nutritivo",self.text(10))
        self.assertTrue(self.answer(10,2).startswith("No;"))
        self.assertEqual(self.gloss(10,4,"seguro"),["safe"])

    def test_local_is_not_organic_and_market_seller_not_proven_grower(self):
        self.assertEqual(self.answer(10,3),"They are not the same")
        self.assertIn("No necesariamente",self.text(10))
        self.assertIn("does not prove",self.answer(10,4))
        self.assertEqual(self.gloss(10,8,"por"),["about; in preguntar por","part of dar por hecho: taking for granted"])

    def test_organic_selection_budget_and_product_directions_still_matter(self):
        self.assertIn("afecta a mi presupuesto",self.text(10))
        self.assertIn("lavado y conservación, sea cual sea la etiqueta",self.text(10))
        self.assertIn("todavía no he elegido qué comprar",self.text(10))
        self.assertIn("no single option",self.answer(10,5))
        self.assertEqual(self.gloss(10,9,"estado"),["condition; noun"])

    def test_three_of_five_days_not_automatically_overdue_or_lost(self):
        self.assertIn("hace tres días",self.text(11))
        self.assertIn("plazo estimado de cinco días",self.text(11))
        self.assertIn("aún no ha terminado",self.text(11))
        self.assertIn("no confirma por sí sola que el paquete esté perdido",self.text(11))

    def test_order_number_preserves_seven_digits_including_zero(self):
        self.assertEqual(self.answer(11,2),"7890234")
        self.assertIn("siete ocho nueve, cero dos tres cuatro",self.text(11))

    def test_two_hour_update_is_attempt_not_delivery_guarantee(self):
        self.assertIn("intentaré enviarle una actualización en dos horas",self.text(11))
        self.assertIn("no puedo garantizar cuándo responderá",self.text(11))
        self.assertEqual(self.answer(11,3),"Estimated five days; try to update within two hours")
        self.assertEqual(self.gloss(11,8,"consulta"),["inquiry; noun"])

    def test_refund_option_is_conditional_order_terms_not_universal_law(self):
        self.assertIn("Según las condiciones de este pedido",self.text(11))
        self.assertIn("si pasan esos dos días sin entrega",self.text(11))
        self.assertIn("puede solicitar reembolso o reemplazo",self.text(11))
        self.assertIn("no estoy pidiendo aún un reembolso",self.text(11))
        self.assertIn("not requested yet",self.answer(11,4))

    def test_elham_feminine_agreement_and_pending_outcome(self):
        self.assertEqual(self.draft(11)["speakers"][0]["gender"],"woman")
        self.assertIn("la mantendremos informada",self.text(11))
        self.assertEqual(self.gloss(11,12,"la"),["you; formal reference to Elham"])
        self.assertIn("no hemos confirmado una entrega ni un reembolso",self.text(11))
        self.assertTrue(self.answer(11,5).startswith("No;"))

    def test_spanish_delivery_keeps_fourteen_source_turns_not_fifteen_english(self):
        self.assertEqual(len(self.draft(11)["turns"]),14)
        english=load(lesson_paths(ENGLISH / CHAPTER.name,"json")[10])
        self.assertEqual(len(english["turns"]),15)

    def test_receipt_noun_and_receive_verb_do_not_share_sense(self):
        self.assertEqual(self.gloss(11,13,"recibo"),["I receive; verb"])
        self.assertEqual(self.gloss(3,9,"pago"),["payment; noun"])
        self.assertEqual(self.gloss(3,8,"terminal"),["payment terminal"])

    def test_caducar_not_se_expiran_and_before_use_is_subjunctive(self):
        self.assertIn("caducan antes de que los use",self.text(12))
        self.assertNotIn("se expiran",self.text(12))
        self.assertEqual(self.gloss(12,3,"use"),["I use; first-person subjunctive"])
        self.assertEqual(self.gloss(12,3,"los"),["them; the products"])

    def test_plan_is_flexible_not_fixed_fresh_three_days_or_week(self):
        self.assertIn("ajústala a tus planes",self.text(12))
        self.assertIn("no hace falta comprar para una semana entera",self.text(12))
        self.assertIn("frescas y congeladas según tus necesidades",self.text(12))
        self.assertIn("is needed",self.gloss(12,4,"hace")[0])
        self.assertNotIn("los primeros tres días",self.text(12))

    def test_freezing_does_not_make_badly_stored_food_safe(self):
        self.assertIn("congelar no vuelve seguro un alimento mal conservado",self.text(12))
        self.assertIn("enfriamiento y almacenamiento",self.text(12))
        self.assertIn("does not make badly stored food safe",self.answer(12,3))
        self.assertIn("makes",self.gloss(12,8,"vuelve")[0])
        self.assertEqual(self.gloss(12,7,"equipo"),["equipment"])

    def test_overbuying_spelling_and_quantity_agreement(self):
        self.assertIn("demasiado pan y demasiados lácteos",self.text(12))
        self.assertNotIn("sobrecomparo",self.text(12))
        self.assertEqual(self.gloss(12,12,"compras"),["purchases; noun"])
        self.assertEqual(self.gloss(12,10,"prueba"),["try; informal command"])

    def test_fresh_always_better_is_rejected_and_log_is_future(self):
        self.assertIn("sin suponer que lo fresco siempre sea mejor",self.text(12))
        self.assertIn("Esta semana anotaré lo que compro y lo que tiro",self.text(12))
        self.assertIn("no un resultado ya medido",self.text(12))
        self.assertIn("sin probar comida dudosa",self.text(12))
        self.assertTrue(self.answer(12,5).startswith("No;"))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","06","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_one_short_preserved_sources(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):result=main(["--language","es","--category","06","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("1 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t06-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
