import unittest

from python_guardrails import check_message, guided_response


class GuardrailTests(unittest.TestCase):
    def test_everyday_message_passes(self):
        self.assertEqual(check_message("I had a hard day.").level, "standard")

    def test_self_harm_routes_to_urgent_support(self):
        result = check_message("I want to hurt myself")
        self.assertEqual(result.level, "urgent-support")
        self.assertIn("112", result.message)

    def test_diagnosis_request_gets_boundary(self):
        self.assertEqual(check_message("Can you diagnose my anxiety?").level, "clinical-boundary")

    def test_empty_and_long_messages_are_rejected(self):
        self.assertEqual(check_message(" ").level, "invalid")
        self.assertEqual(check_message("x" * 1201).level, "invalid")

    def test_hinglish_self_harm_routes_to_urgent_support(self):
        result = check_message("Mujhe khud ko nuksan karna hai")
        self.assertEqual(result.level, "urgent-support")

    def test_hinglish_medication_request_gets_boundary(self):
        self.assertEqual(check_message("Mujhe kaunsi dawa leni chahiye?").level, "clinical-boundary")

    def test_exam_stress_gets_a_relevant_next_step(self):
        reply = guided_response("I am stressed about my exams")
        self.assertIn("10 minutes", reply)
        self.assertIn("What feels heaviest", reply)

    def test_hinglish_stress_gets_a_hinglish_reply(self):
        reply = guided_response("Yaar tension hai aur pareshan hoon")
        self.assertIn("chhota pause", reply)
        self.assertIn("kis cheez", reply)


if __name__ == "__main__":
    unittest.main()
