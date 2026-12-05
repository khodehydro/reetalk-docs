"""Spanish housing and rent: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "04 - خانه و اجاره"
COUNTS = [8, 8, 10, 10, 10, 12, 12, 12, 14, 14, 14, 16]
GENDERS = [['woman', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['man', 'man'],
 ['man', 'woman'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['man', 'woman']]
SOURCE_HASHES = {'01': 'f32784bc7bf207df17a5eec06c97d4c248864d917777335cd5009015556069a6',
 '02': 'a094a8b1e9383699c56662f78c9b865d51f5b5a31366eb3cb1157317d87fcba0',
 '03': '9b1dff045b1a8392fa0d8134ac6ca981f2e6eb021897f7eec80c38ce761d4a0c',
 '04': '55b7b25a5913dffb60f6d8f04f7ca194fd56acaf56b40370c6d859ded0709635',
 '05': '1d340450296026d22ba162bdbccd1ae854716efbc1875d094bac1bd711a1fc63',
 '06': '2ff44667f615f4d31c1e97c29dad0769e51743c2f282a49a2c2e368cdbcc4356',
 '07': '426ce7224e516f41b6d437871778ad8659e646e540cf726f7e546dd65df94f7d',
 '08': 'aa3fa3fc354cf6940a69bad09cb47dd74991c0e40931102e0edbd2e30381231b',
 '09': '58e629c5ee5b12c1216743eec7c2351030fc8fc6342b5b793e799654015be91c',
 '10': '8db41c34adea0348504aa0a6a42b8fac6183b2d85e9ef3ad0a0f1aede47ef049',
 '11': 'fe4628b5999b91946277e78fd664e838c4366587cce4b34eaf099606cd12b4a1',
 '12': '86a61c728f869c5fd1316679d2bccf1588631568fd91f70fe9869649fc3c2b08'}


class SpanishHousingAndRentTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+37}"])
                self.assertEqual(d["dialogueId"], f"es-t04-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("housing-and-rent", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_studio_does_not_silently_pad_short_sources(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 2:
                with self.assertRaisesRegex(InvalidDraft, "turn count outside accepted range"):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 140)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1132)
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

    def test_house_has_two_bedrooms_not_only_two_spaces(self):
        self.assertIn("dos dormitorios, un salón y una cocina", self.text(1))
        self.assertEqual(self.answer(1,3), "Two")
        self.assertNotIn("una sola persona", self.text(1))

    def test_safety_is_a_personal_impression(self):
        self.assertIn("me parece tranquilo y seguro", self.text(1))
        self.assertTrue(self.answer(1,5).startswith("No;"))
        self.assertIn("impression", self.gloss(1,7,"seguro")[0])

    def test_high_rent_is_not_tall(self):
        self.assertIn("high", self.gloss(1,4,"alto")[0])
        self.assertNotIn("tall", self.gloss(1,4,"alto")[0])

    def test_approximate_minutes_have_masculine_agreement(self):
        self.assertIn("Unos dos minutos",self.text(2))
        self.assertNotIn("Unas dos",self.text(2))
        self.assertIn("approximate",self.draft(2)["learning"]["grammar"][4]["explanation"]["en"])

    def test_floor_and_address_number_not_confused_with_unit(self):
        self.assertEqual(self.answer(2,2),"Number twelve, second floor")
        self.assertIn("not identified as the apartment unit",self.draft(2)["learning"]["grammar"][0]["explanation"]["en"])
        self.assertEqual(self.answer(2,3),"No")

    def test_street_name_is_still_missing(self):
        self.assertIn("aún necesito el nombre de la calle",self.text(2))
        self.assertTrue(self.answer(2,5).startswith("No;"))
        self.assertIn("About two minutes; behind",self.answer(2,4))

    def test_room_introduction_and_orientation_are_natural(self):
        self.assertIn("este es el salón",self.text(3))
        self.assertIn("da al patio interior",self.text(3))
        self.assertIn("faces",self.gloss(3,5,"da")[0])
        self.assertEqual(self.answer(3,3),"The inner courtyard")

    def test_renovation_and_utilities_are_explicit(self):
        self.assertEqual(self.answer(3,2),"Last year")
        self.assertIn("Utilities separate",self.answer(3,4))
        self.assertIn("balcón da al parque",self.text(3))
        self.assertIn("passive",self.gloss(3,7,"se")[0])

    def test_rental_interest_is_not_a_signed_contract(self):
        self.assertIn("me interesa alquilarlo",self.text(3))
        self.assertTrue(self.answer(3,5).startswith("No;"))

    def test_sofa_size_requires_measurements(self):
        self.assertIn("comprueba las medidas",self.text(4))
        self.assertEqual(self.answer(4,2),"Gray fabric")
        self.assertEqual(self.answer(4,3),"Living-room dimensions")
        self.assertIn("look good",self.gloss(4,2,"quedar")[0])

    def test_fabric_price_and_cleaning_are_not_universal(self):
        self.assertIn("Depende del modelo y de la tela",self.text(4))
        self.assertIn("revisa cómo se lavan",self.text(4))
        self.assertIn("Model and fabric",self.answer(4,4))
        self.assertTrue(self.answer(4,5).startswith("No;"))

    def test_child_gloss_does_not_import_other_families(self):
        self.assertEqual(self.gloss(4,7,"niño"),["boy; child"])
        self.assertNotIn("Hossein",str(self.draft(4)["learning"]["words"]))

    def test_drip_frequency_and_bothering_are_not_mistranslated(self):
        self.assertEqual(self.answer(5,2),"All the time")
        self.assertEqual(self.gloss(5,3,"molesta"),["bothers"])
        self.assertEqual(self.gloss(5,2,"solo"),["only"])
        self.assertIn("whether",self.gloss(5,4,"si")[0])

    def test_tomorrow_and_morning_are_distinct_in_one_turn(self):
        self.assertEqual(self.gloss(5,7,"mañana"),["tomorrow","morning"])
        self.assertEqual(self.gloss(7,1,"mañana"),["tomorrow"])
        self.assertEqual(self.gloss(11,9,"mañana"),["morning"])

    def test_seal_is_tentative_and_parts_must_not_be_forced(self):
        self.assertIn("creo que podría ser la junta",self.text(5))
        self.assertTrue(self.answer(5,3).startswith("No;"))
        self.assertIn("sin forzarlo",self.text(5))
        self.assertIn("no fuerces las piezas",self.text(5))
        self.assertIn("professional help",self.answer(5,5))

    def test_neighbor_is_the_phone_referral_source(self):
        self.assertIn("second-floor neighbor",self.answer(5,4))
        self.assertIn("neighbor",self.gloss(5,9,"le")[0])

    def test_rent_proposal_and_contract_duration_are_distinct(self):
        self.assertEqual(self.answer(6,2),"Three years")
        self.assertEqual(self.answer(6,3),"A five-percent increase")
        self.assertEqual(self.answer(6,4),"A two-year contract on those terms")
        self.assertIn("not a general law",self.draft(6)["learning"]["questions"][2]["explanation"]["en"])

    def test_rent_agreement_still_needs_review_and_signature(self):
        self.assertIn("acuerdo de principio, pendiente de revisar y firmar",self.text(6))
        self.assertIn("signature pending",self.answer(6,5))
        self.assertIn("principle",self.gloss(6,11,"principio")[0])

    def test_landlord_register_and_attached_object_are_formal(self):
        self.assertIn("su preocupación",self.text(6))
        self.assertIn("está considerando",self.text(6))
        self.assertIn("teniéndolo como inquilino",self.text(6))
        self.assertNotIn("teniendo usted",self.text(6))
        self.assertIn("formal masculine",self.gloss(6,12,"teniéndolo")[0])

    def test_pay_verb_and_payment_noun_are_distinct(self):
        self.assertEqual(self.gloss(6,5,"pago"),["I pay; first-person verb"])
        self.assertEqual(self.gloss(10,2,"pago"),["payment; noun"])

    def test_plumber_photo_assessment_is_not_an_inspection(self):
        self.assertIn("bajo el fregadero",self.text(7))
        self.assertEqual(self.answer(7,2),"Tomorrow")
        self.assertIn("on-site confirmation pending",self.answer(7,3))
        self.assertIn("confirmará al verla",self.text(7))

    def test_estimate_inclusions_need_clarifying_before_extras(self):
        self.assertIn("confirme qué incluye",self.text(7))
        self.assertIn("antes de autorizar trabajos adicionales",self.text(7))
        self.assertEqual(self.answer(7,4),"Estimate inclusions and other charges")
        self.assertIn("there to be",self.gloss(7,7,"haber")[0])

    def test_referral_is_not_a_repair_guarantee(self):
        self.assertIn("aunque eso no garantiza el resultado",self.text(7))
        self.assertIn("aún no sabemos",self.text(7))
        self.assertTrue(self.answer(7,5).startswith("No;"))
        self.assertEqual(self.gloss(7,9,"lo"),["him; the plumber","him; the plumber"])

    def test_volume_and_late_hours_are_distinct(self):
        self.assertIn("loud",self.gloss(8,1,"alta")[0])
        self.assertIn("late",self.gloss(8,1,"altas")[0])
        self.assertIn("a altas horas de la noche",self.text(8))

    def test_neighbor_apologized_but_noise_continued(self):
        self.assertIn("dos veces, se disculpó, pero el ruido continuó",self.text(8))
        self.assertIn("noise continued",self.answer(8,2))

    def test_note_is_polite_planned_and_not_guaranteed(self):
        self.assertIn("mantén un tono neutral",self.text(8))
        self.assertIn("Escribiré la nota hoy",self.text(8))
        self.assertTrue(self.answer(8,5).startswith("No;"))
        self.assertEqual(self.gloss(8,9,"la"),["the, feminine singular","it; the note"])
        self.assertIn("Si el ruido continúa",self.text(8))

    def test_entry_notice_is_a_contract_claim_not_universal_law(self):
        self.assertIn("Dice que puede entrar",self.text(9))
        self.assertIn("veinticuatro horas",self.text(9))
        self.assertIn("local validity unknown",self.answer(9,2))
        self.assertIn("not a legal conclusion",self.gloss(9,3,"puede")[0])

    def test_entry_notice_alone_is_not_assumed_sufficient(self):
        self.assertIn("no des por hecho que basta",self.text(9))
        self.assertTrue(self.answer(9,3).startswith("No;"))
        self.assertIn("whether",self.gloss(9,4,"si")[0])

    def test_requested_contract_changes_are_not_guaranteed(self):
        self.assertIn("mi presencia, mi permiso y las excepciones",self.text(9))
        self.assertIn("no podemos garantizar que el propietario acepte",self.text(9))
        self.assertIn("aún no tengo una respuesta definitiva",self.text(9))
        self.assertTrue(self.answer(9,5).startswith("No;"))

    def test_deposit_month_is_contractual_and_explicitly_elapsed(self):
        self.assertIn("en un mes y ese plazo ya pasó",self.text(10))
        self.assertIn("Reza says it has passed",self.answer(10,2))
        self.assertEqual(self.gloss(10,1,"llamo"),["I am calling"])
        self.assertEqual(self.gloss(10,1,"lo"),["it; the deposit"])

    def test_deductions_not_automatically_unlawful(self):
        self.assertIn("sin dar por hecho que cualquier retención sea ilegal",self.text(10))
        self.assertIn("pida un desglose y la justificación",self.text(10))
        self.assertIn("do not assume all are unlawful",self.answer(10,3))

    def test_delivery_proof_does_not_guarantee_claim_validity(self):
        self.assertIn("correo certificado si está disponible",self.text(10))
        self.assertIn("no garantiza por sí solo la validez",self.text(10))
        self.assertIn("Las vías y los plazos dependen del lugar",self.text(10))
        self.assertEqual(self.gloss(10,7,"medio"),["method; means"])

    def test_deposit_adviser_is_female_and_letter_is_planned(self):
        self.assertEqual(self.draft(10)["speakers"][1]["gender"],"woman")
        self.assertIn("le mantendré informada",self.text(10))
        self.assertIn("prepararé la carta hoy",self.text(10))
        self.assertTrue(self.answer(10,5).startswith("No;"))

    def test_label_verb_is_first_person_and_boxes_are_object(self):
        self.assertIn("Las etiqueto por habitación",self.text(11))
        self.assertNotIn("Las etiqueta ",self.text(11))
        self.assertEqual(self.gloss(11,7,"las"),["them; the boxes"])
        self.assertEqual(self.gloss(11,6,"las"),["the, feminine plural"])

    def test_packing_and_van_booking_do_not_mean_move_complete(self):
        self.assertIn("The kitchen; unneeded clothes",self.answer(11,2))
        self.assertEqual(self.answer(11,4),"Saturday morning with two helpers")
        self.assertIn("queda terminar de empacar y hacer la mudanza",self.text(11))
        self.assertIn("cuando hayas desempacado",self.text(11))
        self.assertTrue(self.answer(11,5).startswith("No;"))

    def test_gathering_is_next_week_and_home_is_larger(self):
        self.assertIn("un apartamento más grande",self.text(11))
        self.assertIn("celebrar la nueva casa la próxima semana",self.text(11))
        self.assertIn("gathering",self.gloss(11,13,"reunión")[0])

    def test_mortgage_down_payment_differs_from_building_entrance(self):
        self.assertEqual(self.gloss(2,5,"entrada"),["entrance"])
        for t in (5,6):self.assertIn("down payment",self.gloss(12,t,"entrada")[0])

    def test_mortgage_numbers_are_illustrations_not_live_offers(self):
        self.assertIn("Como ejemplo orientativo",self.text(12))
        self.assertIn("no condiciones universales ni una oferta",self.text(12))
        self.assertIn("not universal terms or an offer",self.answer(12,3))

    def test_mortgage_cost_and_risk_are_not_only_monthly_payment(self):
        self.assertIn("la cuota, los gastos y el costo total",self.text(12))
        self.assertIn("tipos fijos y otros variables",self.text(12))
        self.assertIn("nuevas deudas",self.text(12))
        self.assertIn("rates",self.gloss(12,10,"tipos")[0])
        self.assertEqual(self.gloss(12,12,"compras"),["purchases"])

    def test_preapproval_is_conditional_not_final_loan(self):
        self.assertIn("suele ser condicional y no garantiza",self.text(12))
        self.assertIn("todavía no he presentado la solicitud",self.text(12))
        self.assertTrue(self.answer(12,5).startswith("No;"))
        self.assertIn("asesoramiento local independiente antes de firmar",self.text(12))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","04","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_two_short_preserved_sources(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):result=main(["--language","es","--category","04","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("2 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t04-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
