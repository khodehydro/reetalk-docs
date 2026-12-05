"""Spanish family and friends: synchronized teaching and contextual regressions."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import unittest

from tools.validate_image_prompts import read_workbook
from tools.validate_reetalk import (
    ROOT, SPANISH, ENGLISH, TURKISH, LANGUAGES, InvalidDraft,
    lesson_paths, load, main, validate, word_key,
)

CHAPTER = SPANISH / "02 - خانواده و دوستان"
COUNTS = [8, 8, 8, 10, 10, 10, 12, 12, 12, 12, 14, 16]
GENDERS = [
    ["man", "woman"], ["woman", "woman"], ["woman", "man"], ["man", "woman"],
    ["man", "woman"], ["woman", "woman"], ["woman", "woman"], ["man", "woman"],
    ["man", "man"], ["woman", "woman"], ["man", "woman"], ["man", "woman"],
]
SOURCE_HASHES = {'01': '619c2c02f3743bbdf1abbabb29f59b47fe0b79c71606fa18251e1f6b0d1dddb3',
 '02': '825b84b7a506c41f7451f97a6a72c80c20da8f9790293a00a96d9107e5704902',
 '03': 'f37d147ddcb856442e377fe2032d66bb75dc11bb0689df139d11b7f9db0d6373',
 '04': 'db01359466f18bdea5ae078126db1e890e8a66ac8509db7eadca2add33ef297e',
 '05': 'd581f78b72955258d8dd104d0be7664ae8cd7b6115c46b044e867e9e5bc32dcb',
 '06': '61e9c809316ed5a12f0b7b93d54d6f3fe68bcd60bfa681781b6421c4990525c7',
 '07': 'e913e59a81b653ee35cf747717abc9bde5f20ed1b7564e201ddb42286309cd35',
 '08': 'af0ecee2f1ccef33712d3fa1e1286c59acd0d175d55d956e977869b3594fdfd5',
 '09': '05c1129cf86cb71967cf9b8d3bd9c4d8f853740a02fb845167b111c4eef39dc0',
 '10': 'a8523810d425fe06be5e542d6c320898f6dea6cac4043ce14d8e6cd7a7f4b0ac',
 '11': 'cdb4758e3692f73f5a571b146fb3f0be6a374279b0c00668fce5314264f54052',
 '12': '2b1d82075b1f2dad48686854666652a4a1003e745526f08e89bf2fa1af57f980'}


class SpanishFamilyAndFriendsTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+13}"])
                self.assertEqual(d["dialogueId"], f"es-t02-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("family-and-friends", "es", "es-419"))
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
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 132)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1042)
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

    def test_speaker_profiles_follow_source_and_parallel_lessons(self):
        for n,(p,d) in enumerate(zip(lesson_paths(ENGLISH / CHAPTER.name,"json"),self.drafts),1):
            other=load(p)
            self.assertEqual([s["id"] for s in d["speakers"]],[s["id"] for s in other["speakers"]])
            self.assertEqual([s["gender"] for s in d["speakers"]],[s["gender"] for s in other["speakers"]])
            self.assertEqual([s["name"] for s in d["speakers"]], ["Mona","Tía"] if n==6 else [s["name"] for s in other["speakers"]])

    def test_hamid_is_included_in_six_children_not_a_seventh_child(self):
        self.assertEqual(self.answer(1,2),"Eight")
        self.assertEqual(self.answer(1,3),"Five")
        self.assertIn("mis padres y seis hijos",self.text(1))
        self.assertIn("including Hamid",self.gloss(1,3,"hijos")[0])
        self.assertNotIn("seis hermanos",self.text(1))

    def test_sahar_has_three_person_family_and_enjoys_quiet(self):
        self.assertIn("de tres personas",self.text(1))
        self.assertEqual(self.answer(1,4),"The quiet")
        self.assertIn("mucha atención",self.text(1))
        self.assertNotIn("toda la atención",self.text(1))

    def test_photo_age_is_not_present_age(self):
        self.assertIn("tenía cinco años",self.text(2))
        self.assertEqual(self.answer(2,2),"Five")
        q=self.draft(2)["learning"]["questions"][1]
        self.assertIn("not now",q["explanation"]["en"])

    def test_smile_is_explicitly_grandmothers_and_happiness_is_a_photo_impression(self):
        self.assertIn("Tu abuela tiene una sonrisa",self.text(2))
        self.assertIn("tu familia parece muy feliz en ellas",self.text(2))
        self.assertNotIn("tienes una familia muy feliz",self.text(2))

    def test_habit_and_completed_picnic_have_different_tenses(self):
        self.assertIn("nos contaba historias cada noche",self.text(2))
        self.assertIn("preparó kebab",self.text(2))
        self.assertEqual(self.answer(2,3),"Mina’s grandmother")
        self.assertEqual(self.answer(2,4),"Kebab")
        self.assertIn("habit",self.answer(2,5))

    def test_sibling_counts_exclude_speaker_and_do_not_imply_family_total(self):
        self.assertIn("Three: two brothers",self.answer(3,2))
        g=self.draft(3)["learning"]["grammar"][1]
        self.assertIn("does not state total family size",g["explanation"]["en"])
        self.assertIn("inclusive",self.gloss(3,1,"hermanos")[0])
        self.assertTrue(self.gloss(3,2,"hermanos")[0].startswith("brothers"))

    def test_second_brother_age_remains_unknown(self):
        self.assertIn("Uno de mis hermanos tiene catorce",self.text(3))
        self.assertIn("other’s age is unknown",self.answer(3,3))
        self.assertEqual(self.answer(3,4),"Ten")

    def test_sister_address_remains_singular_informal(self):
        self.assertIn("Te llevas bien con tu hermana",self.text(3))
        self.assertNotIn("se llevan",self.text(3))
        self.assertIn("get along",self.gloss(3,6,"llevas")[0])

    def test_wish_is_not_a_report_of_already_sharing_secrets(self):
        self.assertIn("ojalá mis hermanos y yo hiciéramos",self.text(3))
        self.assertIn("wishes",self.answer(3,5))
        self.assertIn("juntas",self.text(3))

    def test_behnam_is_discussed_not_a_third_speaker(self):
        self.assertEqual([s["name"] for s in self.draft(4)["speakers"]],["Sina","Leila"])
        self.assertIn("Behnam",self.text(4))
        self.assertEqual(self.answer(4,2),"Primary school")

    def test_personality_question_is_natural_and_separate_from_appearance(self):
        self.assertIn("¿Qué tipo de persona es, gracioso o serio?",self.text(4))
        self.assertNotIn("Es de qué tipo",self.text(4))
        self.assertIn("cómo es físicamente",self.text(4))
        self.assertIn("Tall with short black hair",self.answer(4,4))

    def test_friend_meeting_remains_tentative_without_invented_time(self):
        self.assertIn("quizá podamos salir",self.text(4))
        self.assertIn("Perhaps",self.answer(4,5))
        self.assertNotIn("siete",self.text(4))

    def test_friday_meeting_times_and_locations_do_not_conflict(self):
        self.assertIn("en el centro a las siete para cenar",self.text(5))
        self.assertIn("a las seis y media en tu casa",self.text(5))
        self.assertIn("a las seis y media en mi casa",self.text(5))
        self.assertEqual(self.answer(5,2),"Half past six")
        self.assertEqual(self.answer(5,3),"Meeting downtown for dinner before the film")
        self.assertIn("film time is unknown",self.draft(5)["learning"]["questions"][2]["explanation"]["en"])

    def test_friday_car_and_call_belong_to_sara(self):
        self.assertEqual(self.answer(5,4),"Sara")
        self.assertIn("llamaré a Reza y a Nima",self.text(5))
        self.assertIn("mi coche",self.text(5))

    def test_tickets_are_requested_not_already_bought(self):
        self.assertIn("reserva las entradas si puedes",self.text(5))
        self.assertIn("promises to act",self.answer(5,5))
        self.assertNotIn("comprado",self.text(5))

    def test_negative_arrival_command_uses_llegar(self):
        self.assertIn("no llegues tarde",self.text(5))
        self.assertNotIn("lleves tarde",self.text(5))

    def test_aunt_name_profile_and_kinship_are_not_overlocalized(self):
        self.assertEqual(self.draft(6)["speakers"][1],{"id":"aunt","name":"Tía","gender":"woman"})
        self.assertIn("عمه یا خاله",self.draft(6)["title"]["fa"])
        self.assertIn("by-marriage",self.answer(6,5))
        self.assertIn("by-marriage",self.draft(6)["learning"]["grammar"][0]["explanation"]["en"])

    def test_llamo_and_morning_senses_are_correct(self):
        self.assertEqual(self.gloss(1,1,"llamo"),["am called; in me llamo"])
        self.assertEqual(self.gloss(6,1,"llamo"),["I call; I am calling"])
        self.assertEqual(self.gloss(6,4,"mañana"),["morning"])
        self.assertEqual(self.gloss(8,5,"mañana"),["morning"])

    def test_birthday_completed_actions_and_future_visit_stay_distinct(self):
        self.assertIn("desayuné",self.text(6))
        self.assertIn("decoraron",self.text(6))
        self.assertIn("cantaron",self.text(6))
        self.assertIn("Iré el próximo fin de semana y te llevaré",self.text(6))
        self.assertNotIn("Viene el próximo",self.text(6))
        self.assertEqual(self.answer(6,4),"Next weekend")
        self.assertIn("Qué ganas de verte",self.text(6))

    def test_child_roles_and_title_match(self):
        self.assertEqual(self.draft(7)["title"]["fa"],"بچه‌ها در مدرسه")
        self.assertIn("tu hijo",self.draft(7)["turns"][0]["text"])
        self.assertIn("Mi hija",self.draft(7)["turns"][4]["text"])
        self.assertIn("Mina’s son and Roya’s daughter",self.answer(7,1))

    def test_science_agreement_and_daughters_class_frequency(self):
        self.assertIn("Le encantan las ciencias",self.text(7))
        self.assertEqual(self.answer(7,2),"Science")
        self.assertEqual(self.answer(7,3),"Twice")
        self.assertIn("her; Roya’s daughter",self.gloss(7,6,"su")[0])
        self.assertIn("his; Mina’s son",self.gloss(7,2,"su")[0])

    def test_showing_drawings_and_female_support_objects(self):
        self.assertEqual(self.answer(7,4),"The drawings")
        self.assertEqual(self.gloss(7,7,"enseñárnoslos"),["to show them to us"])
        self.assertEqual(self.gloss(7,9,"apoyarla"),["to support her"])

    def test_crezca_spelling_and_parenting_outcomes_are_not_guaranteed(self):
        self.assertIn("que crezca feliz",self.text(7))
        self.assertNotIn("cresca",self.text(7))
        self.assertIn("puede marcar",self.text(7))
        self.assertIn("support may help",self.answer(7,5))

    def test_garden_habit_objects_and_generation_are_correct(self):
        self.assertIn("las regábamos juntos",self.text(8))
        self.assertEqual(self.gloss(8,5,"las"),["them; the plants"])
        self.assertEqual(self.answer(8,4),"When Hossein’s father was a child")
        self.assertIn("Una higuera alta",self.text(8))
        self.assertIn("plantó cuando mi padre era niño",self.text(8))

    def test_listener_does_not_gain_a_factual_visit(self):
        self.assertIn("siento que también he visitado",self.text(8))
        self.assertTrue(self.answer(8,5).startswith("No;"))
        self.assertIn("imaginative reaction",self.draft(8)["learning"]["questions"][4]["explanation"]["en"])

    def test_conflict_is_over_games_and_tv_remote(self):
        self.assertIn("Amiri",[s["name"] for s in self.draft(9)["speakers"]])
        self.assertIn("امیری",self.draft(9)["title"]["fa"])
        self.assertEqual(self.answer(9,2),"Video games and the TV remote")
        self.assertIn("la consola por turnos",self.text(9))

    def test_prior_schedule_failed_and_trying_again_is_future(self):
        self.assertIn("Lo hice, pero no lo respetan",self.text(9))
        self.assertIn("vuelve a empezar",self.text(9))
        self.assertIn("keep arguing",self.answer(9,3))
        self.assertEqual(self.answer(9,4),"This weekend")
        self.assertIn("Lo probaré",self.text(9))

    def test_cooperation_advice_is_not_a_guaranteed_solution(self):
        self.assertIn("Tal vez ayudaría",self.text(9))
        self.assertIn("puede ayudar a reducir",self.text(9))
        self.assertIn("may help",self.answer(9,5))

    def test_parisa_name_and_female_agreement_are_consistent(self):
        self.assertEqual([s["name"] for s in self.draft(10)["speakers"]],["Nazanin","Parisa"])
        self.assertIn("پریسا",self.draft(10)["title"]["fa"])
        self.assertNotIn("پریا",self.draft(10)["title"]["fa"])
        self.assertIn("seamos sinceras",self.text(10))
        self.assertIn("ser amigas",self.text(10))

    def test_apology_and_reconciliation_are_separate_from_coffee_invitation(self):
        self.assertEqual(self.answer(10,2),"Parisa")
        self.assertIn("The disagreement is resolved",self.answer(10,5))
        self.assertIn("going for coffee is suggested",self.answer(10,5))
        self.assertIn("hayamos arreglado",self.text(10))
        self.assertIn("Entonces vayamos ahora",self.text(10))
        self.assertNotIn("váyamos",self.text(10))

    def test_cafe_coffee_and_feeling_homographs_are_contextual(self):
        self.assertEqual(self.gloss(10,10,"café"),["coffee"])
        self.assertEqual(self.gloss(10,11,"café"),["café; venue"])
        self.assertIn("am sorry",self.gloss(10,1,"siento")[0])
        self.assertIn("I feel",self.gloss(8,12,"siento")[0])

    def test_father_discussion_focus_construction_and_pronouns(self):
        self.assertIn("De eso es de lo que discutimos",self.text(11))
        self.assertIn("Así se siente",self.text(11))
        self.assertIn("explicárselo",self.text(11))
        self.assertIn("le becomes se before lo",self.draft(11)["learning"]["grammar"][4]["explanation"]["en"])
        self.assertEqual(self.gloss(11,7,"quiere"),["wants"])

    def test_father_motive_is_a_guess_and_discussion_is_not_completed(self):
        self.assertIn("Quizá tu padre actúe por amor",self.text(11))
        self.assertIn("Algunos padres",self.text(11))
        self.assertEqual(self.answer(11,4),"Next weekend")
        self.assertIn("not guaranteed",self.answer(11,5))

    def test_parenting_advice_is_specific_not_all_parents_are_identical(self):
        self.assertEqual(self.answer(11,2),"Study, friends and clothes")
        self.assertEqual(self.answer(11,3),"The brother’s good points and responsibilities")
        self.assertIn("puede ayudar",self.text(11))

    def test_fifty_year_reference_and_quantifiers_are_preserved(self):
        self.assertEqual(self.answer(12,2),"Fifty years ago")
        self.assertIn("Creo que muchas familias",self.text(12))
        self.assertIn("algunas personas",self.text(12))
        self.assertIn("en algunos hogares",self.text(12))
        self.assertTrue(self.answer(12,5).startswith("No;"))

    def test_family_bonds_are_not_automatically_weakened_or_automatically_fixed(self):
        self.assertIn("no significa necesariamente",self.text(12))
        self.assertIn("pueden ayudar a mantenerse cerca",self.text(12))
        self.assertIn("need not mean weaker bonds",self.answer(12,3))
        self.assertEqual(self.answer(12,4),"Neighborhoods and social circles")

    def test_metaphorical_role_warmth_and_social_circles_are_not_literal(self):
        self.assertIn("not paper",self.gloss(12,6,"papel")[0])
        self.assertIn("emotional",self.gloss(12,11,"calor")[0])
        self.assertIn("social",self.gloss(12,10,"círculos")[0])
        self.assertIn("echo de menos",self.text(12))

    def test_mientras_time_vs_condition_and_reciprocal_se(self):
        self.assertTrue(self.gloss(8,7,"mientras")[0].startswith("while"))
        self.assertTrue(self.gloss(12,14,"mientras")[0].startswith("as long as"))
        self.assertEqual(self.gloss(12,14,"se"),["one another; reciprocal pronoun"])
        self.assertIn("se cuiden",self.text(12))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","02","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_three_source_preserving_short_lessons(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):result=main(["--language","es","--category","02","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("3 errors",out.getvalue())

    def test_stale_examples_and_unknown_question_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_changed_source_and_wrong_locale_are_rejected(self):
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Hamid: Otro texto.")
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","en-t02-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)


if __name__ == "__main__":
    unittest.main()
