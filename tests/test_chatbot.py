import unittest
from pathlib import Path

from app import app
from chatbot import ChatBot

KNOWLEDGE = Path(__file__).parent.parent / "data" / "knowledge.json"


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = ChatBot(KNOWLEDGE)

    def test_every_listed_question_gets_its_own_answer(self):
        for faq in self.bot.faqs.values():
            for question in faq["questions"]:
                with self.subTest(question=question):
                    self.assertEqual(self.bot.reply(question).source, f"faq:{faq['id']}")

    def test_every_suggestion_can_be_answered(self):
        for faq in self.bot.faqs.values():
            for question in faq.get("suggestions", []):
                with self.subTest(question=question):
                    self.assertTrue(self.bot.reply(question).matched)

    def test_reworded_questions(self):
        cases = {
            "how to get admision": "faq:admission",
            "is there a dorm": "faq:hostel",
            "can i pay in installments": "faq:fee_payment",
            "do u have wifi": "faq:wifi",
            "any financial help for poor students": "faq:scholarships_other",
            "can foreigners apply": "faq:international",
            "what is the tuiton for software engineering": "program:bs-software-engineering",
            "MS computer science duration": "program:ms-computer-science-weekend",
            "semester fee of bscs": "program:bs-computer-science",
            "phd programs": "faq:programs_phd",
            "low cgpa": "faq:probation",
        }
        for question, source in cases.items():
            with self.subTest(question=question):
                self.assertEqual(self.bot.reply(question).source, source)

    def test_other_topics_win_over_a_mentioned_program(self):
        cases = {
            "scholarship for bscs": "faq:scholarships",
            "scholarship for ms computer science": "faq:scholarships_ms",
            "documents for mba": "faq:documents",
            "hostel fee for bscs students": "faq:hostel",
        }
        for question, source in cases.items():
            with self.subTest(question=question):
                self.assertEqual(self.bot.reply(question).source, source)

    def test_off_topic_questions_are_not_guessed(self):
        for question in ["who won the world cup", "best pizza near me", "asdfgh", "!!!", ""]:
            with self.subTest(question=question):
                self.assertFalse(self.bot.reply(question).matched)

    def test_every_program_name_finds_that_program(self):
        for program in self.bot.programs.values():
            with self.subTest(program=program["name"]):
                self.assertIn(program["fee"], self.bot.reply(f"fee for {program['name']}").answer)

    def test_degree_levels_are_not_mixed_up(self):
        cases = {
            "Ph.D. in physics fee": "PhD Physics",
            "ms physics fee": "MS Physics",
            "bs in physics fee": "BS Physics",
            "post adp bba fee": "Bachelor of Business Administration - Post ADP",
        }
        for question, name in cases.items():
            with self.subTest(question=question):
                self.assertTrue(self.bot.reply(question).answer.startswith(name))
        reply = self.bot.reply("ms psychology fee")
        self.assertFalse(reply.matched)
        self.assertIn("MS Clinical Psychology", reply.suggestions)

    def test_unavailable_programs_carry_a_note(self):
        self.assertIn("not offered in Spring 2027", self.bot.reply("LLB fee").answer)

    def test_two_programs_are_compared(self):
        answer = self.bot.reply("difference between BBA and MBA fee").answer
        self.assertIn("PKR 2,190,000", answer)
        self.assertIn("PKR 1,090,000", answer)

    def test_follow_up_questions_use_context(self):
        first = self.bot.reply("fee for bscs")
        second = self.bot.reply("what about MBA?", first.context)
        self.assertIn("PKR 1,090,000", second.answer)
        third = self.bot.reply("how long is it?", second.context)
        self.assertIn("2 years", third.answer)

    def test_bad_context_is_ignored(self):
        for context in [None, [], "x", {"program": "nope"}, {"program": [], "attribute": {}}]:
            with self.subTest(context=context):
                self.bot.reply("how long is it?", context)
                self.assertTrue(self.bot.reply("what about MBA?", context).matched)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages(self):
        self.assertIn(b"Not affiliated with UMT", self.client.get("/").data)
        self.assertEqual(self.client.get("/health").json, {"status": "ok"})

    def test_chat(self):
        response = self.client.post("/api/chat", json={"message": "How do I apply?"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["matched"])

    def test_invalid_messages_are_rejected(self):
        for body in [{}, [], {"message": ""}, {"message": 5}, {"message": "a" * 501}]:
            with self.subTest(body=str(body)[:30]):
                self.assertEqual(self.client.post("/api/chat", json=body).status_code, 400)
        self.assertEqual(self.client.post("/api/chat", data="not json").status_code, 400)


if __name__ == "__main__":
    unittest.main()
