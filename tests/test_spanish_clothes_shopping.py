"""Spanish clothes shopping: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "07 - خرید لباس"
COUNTS = [8, 10, 10, 10, 12, 11, 12, 12, 12, 14, 14, 16]
GENDERS = [['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman']]
SOURCE_HASHES = {'01': '8f4c9d71b01f1a35d1330c62c9947f6aa4f6f04af060524ed33d926e1179e0fa',
 '02': 'da368af5821b528c87ccef1ce7dc3f9f26b4772dcada602d8323fc3897f35ca4',
 '03': '0537cb6b2b590c0bce0e7f68035ae2c4667c6877f96b23b3e3fcd581be1e9893',
 '04': 'd6a1a973dac3016b4c40b278b35bbbaab05bfdec52a13a4ecacbe45b10061922',
 '05': '6f47f3fb296b6cf2f0adef3fc293e607782921c3047481c88a2245b5200c1928',
 '06': 'c9fc490c5ce091af0d6fbf696d293bc932e059ad70f8a08681714b646d0a1e6e',
 '07': '55844ddc47476ab0bd13319da015fce9788c95c3228590e97fa5620e411354e0',
 '08': 'a82d313a9d32ab752bca14cd6ec901f986d7dd76d348e38be2981543cb36f8c9',
 '09': '21135a885cc51cb4f12ec83317ee9ee9d7788e67c319aea939d34c8bf62a3bc0',
 '10': 'e8468f335d2d48a1cbb413c71fed9e8a7140bc0398d5e0d5392d996fabba9dec',
 '11': '68b25d7a6a1a455b02cc19b17a111e2413b1bceed1a692d493893f43c17503fe',
 '12': '67ec12cf4802287081613328f219c5b06eb34b5839645e6235ed2ef3b93ac857'}


class SpanishClothesShoppingTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+73}"])
                self.assertEqual(d["dialogueId"], f"es-t07-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("clothes-shopping", "es", "es-419"))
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
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 141)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1193)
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

    def test_shirt_price_is_ten_illustrative_units(self):
        self.assertEqual(self.answer(1,2), "Ten units")
        self.assertIn("cuesta diez unidades",self.text(1))
        self.assertEqual(self.gloss(1,3,"cuesta"),["costs"])

    def test_shirt_color_prices_and_choice(self):
        self.assertIn("azul, blanco y gris claro, todos al mismo precio",self.text(1))
        self.assertEqual(self.answer(1,4),"Blue")
        self.assertIn("offers money",self.answer(1,5))

    def test_shirt_softness_is_not_a_comfort_guarantee(self):
        self.assertIn("puede probársela y revisar la etiqueta de cuidado",self.text(1))
        self.assertEqual(self.gloss(1,5,"suave"),["soft"])
        self.assertEqual(self.gloss(1,6,"la"),["it; the shirt"])

    def test_medium_jacket_colors_and_chosen_black(self):
        self.assertEqual(self.answer(2,2),"Black and brown; black")
        self.assertIn("¿puedo probármela?",self.text(2))
        self.assertIn("tómese su tiempo",self.text(2))

    def test_wind_resistant_is_not_waterproof(self):
        self.assertIn("Según la etiqueta",self.text(2))
        self.assertIn("no es lo mismo que impermeable",self.text(2))
        self.assertIn("me resulta cómoda",self.text(2))
        self.assertIn("explicitly distinguishes",self.answer(2,4))

    def test_jacket_checkout_remains_proposed(self):
        self.assertIn("podemos pasar a la caja cuando esté listo",self.text(2))
        self.assertIn("checkout is proposed",self.answer(2,5))

    def test_fitting_room_larger_size_and_privacy(self):
        self.assertEqual(self.answer(3,2),"Large")
        self.assertIn("esperaré fuera",self.text(3))
        self.assertIn("puedo moverme con libertad",self.text(3))

    def test_fitting_color_is_personal_not_skin_rule(self):
        self.assertIn("lo importante es que le guste a usted",self.text(3))
        self.assertNotIn("piel",self.text(3))
        self.assertIn("Maryam’s preference",self.answer(3,4))

    def test_decision_perfect_and_wrapping_future(self):
        self.assertIn("Ya me he decidido",self.text(3))
        self.assertNotIn("me decide,",self.text(3))
        self.assertIn("lo envolveré y lo llevaré a la caja",self.text(3))
        self.assertEqual(self.gloss(3,10,"lo"),["it; the dress"]*2)

    def test_shoe_size_and_plural_pronouns(self):
        self.assertIn("talla cuarenta y dos",self.text(4))
        self.assertIn("¿quiere probárselos?",self.text(4))
        self.assertEqual(self.gloss(4,1,"los"),["them; the shoes"])

    def test_shoe_sole_differs_from_insole(self):
        self.assertEqual(self.answer(4,2),"Flexible sole and cushioned insole")
        self.assertEqual(self.gloss(4,3,"suela"),["sole"])
        self.assertEqual(self.gloss(4,3,"plantilla"),["insole"])

    def test_shoe_walk_trial_and_current_comfort(self):
        self.assertIn("Voy caminando al trabajo",self.text(4))
        self.assertIn("sin dar por hecho que la talla garantiza comodidad",self.text(4))
        self.assertEqual(self.gloss(4,5,"trabajo"),["work; noun"])
        self.assertEqual(self.answer(4,4),"Comfortable and light")

    def test_polish_suitability_still_pending(self):
        self.assertIn("consultaré si este abrillantador es adecuado antes de comprarlo",self.text(4))
        self.assertIn("still needs checking",self.answer(4,5))
        self.assertEqual(self.gloss(4,6,"por"),["around here; in por aquí","part of dar por hecho: taking for granted"])

    def test_sale_plural_and_end_of_season(self):
        self.assertIn("Han empezado las rebajas de fin de temporada",self.text(5))
        self.assertEqual(self.gloss(5,1,"fin"),["end; in fin de temporada"])

    def test_sixty_percent_not_a_known_final_amount(self):
        self.assertEqual(self.answer(5,2),"Sixty percent off the stated price")
        self.assertIn("confirmar el precio en la caja",self.text(5))
        self.assertIn("no base price or final amount",self.draft(5)["learning"]["grammar"][2]["explanation"]["en"])

    def test_sale_budget_need_and_unknown_sellout(self):
        self.assertIn("una rebaja no siempre implica ahorro",self.text(5))
        self.assertIn("no sabemos cuánto durará la oferta ni qué tallas quedarán",self.text(5))
        self.assertEqual(self.answer(5,4),"Coat and two sweaters; Arman is only looking")

    def test_sale_friends_keep_informal_register(self):
        self.assertIn("Podrías llevártelo si te convence",self.text(5))
        self.assertIn("Déjame mirar",self.text(5))
        self.assertNotIn("Déjeme",self.text(5))

    def test_gift_birthday_and_silk_suggestion(self):
        self.assertEqual(self.answer(6,1),"Roya, birthday next week")
        self.assertIn("Una bufanda de seda podría ser una opción",self.text(6))
        self.assertEqual(self.gloss(6,3,"le"),["to her; Roya"])

    def test_gift_bright_request_and_reply_match(self):
        self.assertEqual(self.text(6).count("colores vivos"),2)
        self.assertEqual(self.answer(6,3),"Bright colors in both")

    def test_gift_wrapping_pronoun_and_command_corrected(self):
        self.assertIn("podemos ponerla en una caja de regalo",self.text(6))
        self.assertIn("envuélvala con una cinta",self.text(6))
        self.assertNotIn("ponérmela",self.text(6))
        self.assertNotIn("por favor la envuelva",self.text(6))

    def test_gift_cost_is_store_specific_and_not_given_yet(self):
        self.assertIn("Cuesta ocho unidades y aquí",self.text(6))
        self.assertIn("sin coste adicional",self.text(6))
        self.assertIn("todavía no se la he dado",self.text(6))
        self.assertIn("liking is hoped",self.answer(6,5))

    def test_trousers_plural_and_fit_experience(self):
        self.assertIn("hacerlos más cómodos según el ajuste",self.text(7))
        self.assertIn("ahora puedo moverme y sentarme",self.text(7))
        self.assertIn("pruébeselos",self.text(7))
        self.assertEqual(self.gloss(7,1,"quedan"),["fit; of trousers"])

    def test_trousers_formal_agreement_and_tentative_return(self):
        self.assertIn("Tiene razón",self.text(7))
        self.assertNotIn("Tienes razón",self.text(7))
        self.assertIn("Quizá vuelva",self.text(7))
        self.assertIn("return tentative",self.answer(7,5))

    def test_trousers_past_perfect_and_stretch_referent(self):
        self.assertIn("No lo había notado",self.text(7))
        self.assertEqual(self.gloss(7,7,"lo"),["it; the fabric’s stretch"])
        self.assertIn("if comfortable",self.answer(7,4))

    def test_return_request_explicitly_changes_to_exchange(self):
        self.assertIn("Quisiera devolver",self.text(8))
        self.assertIn("He cambiado de idea",self.text(8))
        self.assertIn("en vez de pedir el reembolso",self.text(8))
        self.assertEqual(self.answer(8,1),"From refund to color exchange")

    def test_exchange_eligibility_is_this_checked_case(self):
        self.assertIn("no lo he usado y conserva las etiquetas",self.text(8))
        self.assertIn("podemos hacer ese cambio en este caso",self.text(8))
        self.assertIn("terms",self.draft(8)["turns"][11]["translation"]["en"])

    def test_exchange_equal_price_has_no_cash_refund(self):
        self.assertIn("no hay diferencia que pagar ni devolver",self.text(8))
        self.assertIn("no he recibido un reembolso de dinero",self.text(8))
        self.assertEqual(self.answer(8,4),"Zero; no extra payment or money returned")

    def test_exchange_completed_with_beige_and_new_receipt(self):
        self.assertIn("El cambio está hecho, aquí tiene el suéter beige y el nuevo ticket",self.text(8))
        self.assertIn("Completed exchange",self.answer(8,5))

    def test_wedding_next_week_formal_invitation(self):
        self.assertIn("boda la próxima semana",self.text(9))
        self.assertEqual(self.answer(9,2),"Formal dress")
        self.assertEqual(self.gloss(9,1,"qué"),["what; interrogative in what to wear"])

    def test_evening_alone_does_not_require_tie(self):
        self.assertIn("el horario por sí solo no determina",self.text(9))
        self.assertIn("preguntaré para confirmar",self.text(9))
        self.assertTrue(self.answer(9,3).startswith("No;"))

    def test_wedding_keeps_tu_and_personal_grooming(self):
        self.assertIn("Si eliges traje, busca",self.text(9))
        self.assertIn("no tienes que afeitarte",self.text(9))
        self.assertIn("si quiero arreglarme la barba",self.text(9))
        self.assertIn("aún me falta confirmar",self.text(9))

    def test_delivery_tracking_digits_and_date_not_duration(self):
        self.assertEqual(self.answer(10,2),"123456789")
        self.assertIn("el día doce",self.text(10))
        self.assertNotIn("hace doce días",self.text(10))

    def test_delivery_record_is_not_verified_receipt(self):
        self.assertIn("yo no lo he recibido",self.text(10))
        self.assertIn("según sé, no había nadie en casa",self.text(10))
        self.assertIn("ese registro por sí solo no aclara quién recibió",self.text(10))
        self.assertEqual(self.gloss(10,5,"había"),["there was; in no había nadie"])

    def test_delivery_three_day_refund_is_not_promised(self):
        self.assertIn("no puedo prometer un reembolso automático en tres días",self.text(10))
        self.assertIn("no three-day guarantee",self.answer(10,4))

    def test_replacement_requires_cost_stock_authorization_checks(self):
        self.assertIn("comprobaré disponibilidad, posibles costes y autorización",self.text(10))
        self.assertIn("aún no está aprobada",self.text(10))
        self.assertIn("no hemos confirmado un reemplazo ni su envío",self.text(10))

    def test_order_reference_and_investigation_still_missing(self):
        self.assertIn("todavía necesito la referencia del pedido",self.text(10))
        self.assertIn("quedan pendientes la referencia y la investigación",self.text(10))
        self.assertIn("no replacement or dispatch confirmed",self.answer(10,5))

    def test_shrinkage_replaces_wrong_fading_topic(self):
        self.assertIn("se ha encogido, ahora mide menos",self.text(11))
        self.assertNotIn("destinto",self.text(11))
        self.assertNotIn("desteñido",self.text(11))
        self.assertEqual(self.answer(11,1),"Fabric shrank after washing")

    def test_shrinkage_wash_report_and_month_since_purchase(self):
        self.assertEqual(self.answer(11,2),"Cold water and mild detergent; a month ago")
        self.assertEqual(self.gloss(11,3,"suave"),["mild; of detergent"])
        self.assertIn("he seguido las indicaciones",self.text(11))

    def test_shrinkage_cause_not_instantly_confirmed(self):
        self.assertIn("examinarla y comparar las medidas",self.text(11))
        self.assertIn("aún no puedo confirmar un defecto de fabricación ni atribuir la causa",self.text(11))
        self.assertTrue(self.answer(11,3).startswith("No;"))

    def test_shrinkage_refund_request_not_approved_or_paid(self):
        self.assertIn("Prefiero solicitar el reembolso",self.text(11))
        self.assertIn("no significa que el reembolso esté aprobado o pagado",self.text(11))
        self.assertIn("approval and payment unconfirmed",self.answer(11,4))

    def test_shrinkage_handover_conditional_and_supplier_reply_pending(self):
        self.assertIn("si la dejo aquí",self.text(11))
        self.assertEqual(self.gloss(11,11,"la"),["the; feminine singular","the; feminine singular","it; the fabric"])
        self.assertIn("aún no tenemos su respuesta",self.text(11))
        self.assertIn("todavía no sé cuál será la solución",self.text(11))

    def test_thin_fabric_does_not_establish_exact_lifespan(self):
        self.assertIn("no sé cuánto durará",self.text(12))
        self.assertIn("sin fijar una vida útil exacta solo por el aspecto",self.text(12))
        self.assertEqual(self.gloss(12,3,"fina"),["thin; feminine"])

    def test_price_alone_does_not_prove_unfair_or_fair_conditions(self):
        self.assertIn("No por sí solo",self.text(12))
        self.assertIn("tampoco basta un precio alto para garantizar condiciones justas",self.text(12))
        self.assertIn("información verificable sobre la cadena de suministro",self.text(12))
        self.assertEqual(self.gloss(12,5,"pago"),["pay; payment, noun"])

    def test_sustainable_options_depend_on_feasibility(self):
        self.assertIn("cuando te resulte viable",self.text(12))
        self.assertIn("duración real dependerá del uso, del cuidado",self.text(12))
        self.assertIn("sin juzgar las posibilidades de compra de otras personas",self.text(12))
        self.assertEqual(self.gloss(12,12,"uso"),["use; noun"])

    def test_no_measured_savings_impact_or_completed_shirt_purchase(self):
        self.assertIn("no hemos medido aquí un ahorro ni una reducción de impacto",self.text(12))
        self.assertIn("todavía no hemos decidido comprar esta camisa",self.text(12))
        self.assertIn("no measured savings or impact",self.answer(12,5))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","07","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_one_short_preserved_sources(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):result=main(["--language","es","--category","07","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("1 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t07-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
