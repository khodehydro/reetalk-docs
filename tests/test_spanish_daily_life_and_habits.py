"""Spanish daily life and habits: synchronized teaching and editorial regressions."""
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

CHAPTER = SPANISH / "03 - زندگی روزمره و عادت‌ها"
COUNTS = [8, 8, 8, 8, 10, 10, 10, 10, 12, 12, 14, 16]
GENDERS = [['man', 'woman'],
 ['man', 'man'],
 ['woman', 'woman'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['man', 'woman'],
 ['woman', 'woman'],
 ['man', 'woman'],
 ['man', 'man'],
 ['woman', 'man'],
 ['man', 'woman'],
 ['man', 'woman']]
SOURCE_HASHES = {'01': '55c471356f1c8a63ed9afe8a85599a8d2e9a246939ec221bb964793bfc207135',
 '02': 'f18684b94444c1142f6badcf4d2035d4cd3a035e37b5c7a30c8a613884fd9341',
 '03': 'aa60ee35525cff9f9b19297b461362641ced84da3f9e958c1e6f4204c1efd746',
 '04': '6cdc8cb9ae8d9031764cb6ff50292ddeaad760b98b5504ce77a246c6c05081c4',
 '05': '9131a0f9250f3f072e7dbb1cc84b6144b10938b48ddb991605c6519d32d02c17',
 '06': '6207d13a4bfe4a455f8b63567061f5309225da2c8c51dd7870f5f94515f68bea',
 '07': '636178dbb9b648ed6a2d73116f732aaa5a359170607ec2629f33bf49102e1012',
 '08': '14089fe9b489cc8d3ca4aae1cbae90636b5e5852bc11cbba2db26eb9043c1977',
 '09': 'cbf22011a92721ca7004ecb89c82a620bbfd75bff786479d98ef19b27f461d75',
 '10': '05431c5f913e972e10e6e083d4e3821d637ccacc30a02dfd4f341b0bf7c82b32',
 '11': 'a4393f0a7899f0837897ff4c5669eb90e1b590ce40ec2d6140629d36d2dcb2c3',
 '12': '139258b59b200233979d63394b28187773b09cab7267b5a09d0898e11ca774b1'}


class SpanishDailyLifeAndHabitsTests(unittest.TestCase):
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
                self.assertEqual(d["level"], cells[f"H{n+25}"])
                self.assertEqual(d["dialogueId"], f"es-t03-s{n:02}")
                self.assertEqual((d["categoryId"], d["targetLanguage"], d["locale"]), ("daily-life-and-habits", "es", "es-419"))
                self.assertEqual([s["gender"] for s in d["speakers"]], GENDERS[n-1])

    def test_original_turn_counts_and_two_speakers_preserved(self):
        for n, d in enumerate(self.drafts):
            self.assertEqual(len(d["turns"]), COUNTS[n])
            self.assertEqual(len(d["speakers"]), 2)
            self.assertEqual([t["speakerId"] for t in d["turns"]], [d["speakers"][i % 2]["id"] for i in range(COUNTS[n])])
            self.assertEqual([t["id"] for t in d["turns"]], [f"t{i:02}" for i in range(1, COUNTS[n]+1)])

    def test_studio_does_not_silently_pad_short_sources(self):
        for n, d in enumerate(self.drafts, 1):
            if n <= 4:
                with self.assertRaisesRegex(InvalidDraft, "turn count outside accepted range"):
                    validate(d, studio=True)
            else:
                validate(d, studio=True)

    def test_complete_learning_counts(self):
        self.assertEqual(sum(len(d["turns"]) for d in self.drafts), 126)
        self.assertEqual(sum(len(d["learning"]["words"]) for d in self.drafts), 1004)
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

    def test_morning_time_duration_and_future_start_are_distinct(self):
        self.assertIn("alrededor de las seis",self.text(1))
        self.assertEqual(self.answer(1,2),"Six in the morning")
        self.assertEqual(self.answer(1,3),"For half an hour before breakfast")
        self.assertIn("not done yet",self.answer(1,5))
        self.assertIn("empecemos mañana",self.text(1))

    def test_morning_vs_tomorrow_and_later_vs_afternoon(self):
        self.assertEqual(self.gloss(1,1,"mañana"),["morning"])
        self.assertEqual(self.gloss(1,8,"mañana"),["tomorrow"])
        self.assertIn("later",self.gloss(1,4,"tarde")[0])
        self.assertIn("afternoon",self.gloss(7,7,"tarde")[0])

    def test_reflexive_waking_and_monas_female_agreement(self):
        self.assertIn("te gusta despertarte",self.text(1))
        self.assertIn("prefiero despertarme",self.text(1))
        self.assertIn("me siento descansada",self.text(1))
        self.assertEqual(self.draft(1)["speakers"][1]["gender"],"woman")

    def test_clock_dialogue_remains_informal(self):
        self.assertIn("Disculpa, ¿tienes",self.text(2))
        self.assertNotIn("Disculpe",self.text(2))
        self.assertNotIn("usted",self.text(2))
        self.assertEqual(self.answer(2,5),"Informal tú")

    def test_current_time_meeting_time_and_walking_time_are_not_confused(self):
        self.assertEqual(self.answer(2,2),"Half past nine in the morning")
        self.assertEqual(self.answer(2,3),"Half an hour")
        self.assertEqual(self.answer(2,4),"Five minutes on foot")
        self.assertIn("reunión en esa oficina a las diez",self.text(2))
        self.assertIn("esa oficina está",self.text(2))

    def test_broken_watch_is_completed_but_meeting_outcome_is_not_reported(self):
        self.assertIn("mi reloj dejó de funcionar esta mañana",self.text(2))
        self.assertIn("mucha suerte con tu reunión",self.text(2))
        self.assertIn("not a report",self.draft(2)["learning"]["phrases"][-1]["context"]["en"])

    def test_cleaning_timing_and_husband_weekend_help(self):
        self.assertEqual(self.answer(3,2),"Before going to work")
        self.assertEqual(self.answer(3,3),"At weekends")
        self.assertIn("lo hago yo",self.text(3))
        self.assertEqual(self.gloss(3,3,"lo"),["it; the cleaning"])

    def test_time_consuming_chores_and_forgetting_are_contextual(self):
        self.assertEqual(self.answer(3,4),"Vacuuming and cleaning windows")
        self.assertIn("no se me olvide nada",self.text(3))
        self.assertIn("unintentional",self.gloss(3,7,"se")[0])
        self.assertIn("not confirmed",self.answer(3,5))

    def test_friday_is_after_work_not_universal_holiday(self):
        self.assertIn("después del trabajo",self.text(4))
        self.assertIn("after work",self.answer(4,1))
        self.assertIn("no universal day off",self.draft(4)["learning"]["questions"][0]["explanation"]["en"])

    def test_soler_and_recibir_are_corrected_in_live_text(self):
        self.assertIn("yo suelo reunirme",self.text(4))
        self.assertNotIn("yo suele",self.text(4))
        self.assertIn("recibirlos",self.text(4))
        self.assertNotIn("receberlos",self.text(4))
        self.assertEqual(self.answer(4,4),"Laila at her home")

    def test_friday_personal_routines_and_turn_taking(self):
        self.assertEqual(self.answer(4,2),"Cooks and watches a film")
        self.assertEqual(self.answer(4,3),"Meets her friends")
        self.assertIn("Nos turnamos",self.text(4))
        self.assertIn("me toca recibirlos en casa",self.text(4))

    def test_weekly_title_does_not_impose_the_wrong_workweek(self):
        self.assertEqual(self.draft(5)["title"]["fa"],"برنامه هفتگی نیما")
        self.assertEqual(self.answer(5,2),"Monday to Friday")
        self.assertEqual(self.answer(5,4),"Sunday")
        self.assertNotIn("شنبه تا جمعه",self.draft(5)["title"]["fa"])

    def test_saturday_tasks_and_masculine_resto(self):
        self.assertEqual(self.answer(5,3),"Errands, shopping and visiting parents")
        self.assertIn("añadir el resto",self.text(5))
        self.assertNotIn("la resto",self.text(5))
        self.assertIn("room for rest",self.answer(5,5))

    def test_rest_verb_and_noun_are_separate(self):
        self.assertEqual(self.gloss(5,5,"descanso"),["I rest; verb"])
        self.assertEqual(self.gloss(11,9,"descanso"),["rest"])
        self.assertIn("schedule",self.gloss(5,9,"espacio")[0])

    def test_dish_assignments_and_attached_list(self):
        self.assertEqual(self.answer(6,2),"Monday and Tuesday")
        self.assertEqual(self.answer(6,3),"Wednesday and Thursday; attached to the fridge")
        self.assertIn("la dejé pegada a la nevera",self.text(6))
        self.assertEqual(self.gloss(6,3,"la"),["the, feminine singular","it; the list","the, feminine singular"])
        self.assertEqual(self.gloss(6,4,"la"),["it; the list"])
        self.assertEqual(self.gloss(6,5,"los"),["them; the dishes"])

    def test_dishes_are_promised_not_reported_washed(self):
        self.assertEqual(self.answer(6,4),"Tonight")
        self.assertTrue(self.answer(6,5).startswith("No;"))
        self.assertIn("ayer llegué tarde",self.text(6))
        self.assertIn("el día que me toque",self.text(6))
        self.assertIn("does not explicitly state today",self.draft(6)["learning"]["grammar"][-1]["explanation"]["en"])

    def test_justo_is_fair_not_exactly(self):
        self.assertEqual(self.gloss(6,9,"justo"),["fair"])
        self.assertIn("ambos",self.text(6))

    def test_night_waking_is_not_voluntary_staying_up(self):
        self.assertEqual(self.draft(7)["title"]["fa"],"بیدارشدن‌های نیمه‌شب سارا")
        self.assertEqual(self.answer(7,2),"Three in the morning")
        self.assertIn("no puedo volver a dormir",self.text(7))
        self.assertIn("next day",self.answer(7,1))

    def test_tried_music_and_planned_coffee_reduction_are_distinct(self):
        self.assertEqual(self.answer(7,3),"Listening to calm music")
        self.assertEqual(self.answer(7,4),"Cutting down on afternoon coffee")
        self.assertIn("Lo he intentado",self.text(7))
        self.assertIn("reduciré",self.text(7))
        self.assertIn("no dejo de pensar",self.text(7))
        self.assertNotIn("mi cabeza piensa",self.text(7))

    def test_sleep_suggestions_do_not_guarantee_a_cure_or_prescribe(self):
        self.assertIn("Puede que ayude",self.text(7))
        self.assertIn("si esto continúa o te afecta mucho",self.text(7))
        self.assertIn("consulta a un profesional de salud",self.text(7))
        self.assertNotIn("Ambas cosas ayudarán",self.text(7))
        self.assertNotIn("las buenas noches son",self.text(7))
        self.assertIn("may help",self.answer(7,5))

    def test_report_deadline_is_not_necessarily_the_completion_day(self):
        self.assertEqual(self.answer(8,2),"Tuesday; by Wednesday")
        self.assertEqual(self.gloss(8,3,"para"),["by; deadline for the report"])
        self.assertEqual(self.answer(8,3),"Niloufar")
        self.assertIn("not necessarily finished on Wednesday",self.draft(8)["learning"]["grammar"][2]["explanation"]["en"])

    def test_saturday_sequence_and_thursday_venue_remain_proposed(self):
        self.assertEqual(self.answer(8,4),"Market in the morning, then exhibition")
        self.assertTrue(self.answer(8,5).startswith("No;"))
        self.assertIn("confirmaré el lugar",self.text(8))
        self.assertIn("aún falta confirmar algunos detalles",self.text(8))
        self.assertNotIn("ya está todo resuelto",self.text(8))

    def test_smoking_duration_is_before_quitting_not_time_since_quitting(self):
        self.assertIn("Casi diez años",self.text(9))
        self.assertEqual(self.answer(9,2),"Smoking duration before quitting")
        self.assertIn("exact time since quitting is not given",self.draft(9)["learning"]["questions"][3]["explanation"]["en"])

    def test_patches_are_doctor_recommended_report_not_reader_dosage(self):
        self.assertIn("el médico me recomendó parches de nicotina",self.text(9))
        self.assertEqual(self.answer(9,3),"Doctor-recommended treatment and changed routines")
        self.assertIn("does not prescribe treatment or dosage",self.draft(9)["learning"]["grammar"][2]["explanation"]["en"])

    def test_smoking_recovery_is_personal_and_support_is_allowed(self):
        self.assertIn("cada persona vive este proceso de forma distinta",self.text(9))
        self.assertIn("sin cansarme tanto",self.text(9))
        self.assertIn("pediré ayuda si la necesito",self.text(9))
        self.assertIn("sin sustituir el consejo profesional",self.text(9))
        self.assertNotIn("para siempre",self.text(9))
        self.assertNotIn("no volveré atrás",self.text(9))
        self.assertIn("does not replace",self.answer(9,5))

    def test_elham_talks_about_herself_without_inventing_a_third_person(self):
        self.assertEqual([s["name"] for s in self.draft(10)["speakers"]],["Elham","Arman"])
        self.assertEqual(self.answer(10,1),"Elham")
        for word in ("voy con prisa","Tengo tantas tareas","olvido mis cosas","Intentaré organizarme"):
            self.assertIn(word,self.text(10))
        self.assertNotIn("Elham siempre va",self.text(10))
        self.assertNotIn("Dice que",self.text(10))

    def test_planner_is_tentative_and_change_not_immediate(self):
        self.assertEqual(self.answer(10,2),"Forgetting her things")
        self.assertIn("also takes time",self.answer(10,3))
        self.assertIn("me cuesta aceptar",self.text(10))
        self.assertIn("podría ahorrarte tiempo",self.text(10))
        self.assertIn("poco a poco",self.text(10))
        self.assertIn("sin esperar resultados inmediatos",self.text(10))
        self.assertTrue(self.answer(10,5).startswith("No;"))

    def test_dejo_and_deje_are_distinct_in_context(self):
        self.assertIn("I left",self.gloss(6,3,"dejé")[0])
        self.assertIn("I stopped",self.gloss(9,1,"dejé")[0])
        self.assertIn("cannot stop",self.gloss(7,5,"dejo")[0])
        self.assertIn("set aside time",self.gloss(11,5,"dejo")[0])

    def test_productivity_counts_and_unexpected_task_buffer(self):
        self.assertEqual(self.answer(11,2),"Three")
        self.assertEqual(self.answer(11,3),"Leaves some time in the afternoon")
        self.assertEqual(self.gloss(11,3,"ellas"),["them; the three main tasks"])
        self.assertIn("short evening walk",self.answer(11,4).lower())

    def test_productivity_register_is_consistently_tu(self):
        self.assertIn("para ti",self.text(11))
        self.assertIn("planificas tu descanso",self.text(11))
        self.assertIn("hasta que te cansas",self.text(11))
        self.assertIn("tu energía",self.text(11))
        self.assertNotIn("usted",self.text(11))
        self.assertNotIn("su descanso",self.text(11))

    def test_productivity_is_personal_not_a_verified_universal_statistic(self):
        self.assertIn("He notado",self.text(11))
        self.assertIn("en tu experiencia",self.text(11))
        self.assertNotIn("la mayoría de los planes fracasan",self.text(11))
        self.assertIn("probaré este método la próxima semana",self.text(11))
        self.assertIn("will try",self.answer(11,5))

    def test_metaphorical_prison_and_meaningful_days_are_not_literal(self):
        self.assertIn("metaphor",self.gloss(11,7,"prisión")[0])
        self.assertIn("figurative",self.gloss(11,13,"ricos")[0])
        self.assertIn("should",self.gloss(11,7,"debe")[0])

    def test_work_and_paid_employment_are_not_equated_with_human_worth(self):
        self.assertIn("no reduce el valor de nadie como persona",self.text(12))
        self.assertIn("no es solo empleo remunerado",self.text(12))
        self.assertIn("cuidar a otros también cuenta",self.text(12))
        self.assertIn("human worth",self.answer(12,3))
        self.assertIn("human worth",self.gloss(12,7,"valor")[0])

    def test_without_let_not_double_negation_reversal(self):
        self.assertIn("sin dejar que el trabajo me consuma",self.text(12))
        self.assertNotIn("dejar que no",self.text(12))
        self.assertIn("not letting work consume",self.draft(12)["learning"]["grammar"][4]["explanation"]["en"])

    def test_options_and_boundaries_depend_on_circumstances(self):
        self.assertIn("no todos tienen las mismas opciones",self.text(12))
        self.assertIn("según sus circunstancias",self.text(12))
        self.assertTrue(self.answer(12,5).startswith("No;"))
        self.assertIn("Income and meaning",self.answer(12,2))
        self.assertIn("personal-time boundary",self.answer(12,4))

    def test_category_cli_completeness(self):
        out=StringIO()
        with redirect_stdout(out):result=main(["--language","es","--category","03","--require-complete"])
        self.assertEqual(result,0)
        self.assertIn("Spanish: 12/12",out.getvalue())

    def test_studio_cli_reports_four_short_preserved_sources(self):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):result=main(["--language","es","--category","03","--studio"])
        self.assertNotEqual(result,0)
        self.assertIn("4 errors",out.getvalue())

    def test_stale_examples_and_invalid_evidence_are_rejected(self):
        for kind in ("words","grammar","phrases"):
            d=self.draft();d["learning"][kind][0]["example"]["translation"]["en"]="Stale translation"
            with self.assertRaises(InvalidDraft):validate(d)
        d=self.draft();d["learning"]["questions"][0]["evidenceTurnIds"]=["t99"]
        with self.assertRaises(InvalidDraft):validate(d)

    def test_wrong_locale_prefix_and_changed_source_are_rejected(self):
        for field,value in [("targetLanguage","zz"),("locale","es-ES"),("dialogueId","tr-t03-s01")]:
            d=self.draft();d[field]=value
            with self.assertRaises(InvalidDraft):validate(d)
        with self.assertRaises(InvalidDraft):validate(self.draft(),"Reza: Otro texto.")


if __name__ == "__main__":
    unittest.main()
