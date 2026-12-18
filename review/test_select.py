import unittest
from select_review import select


def candidate(key, component, kind, **kwargs):
    return dict(key=key, component=component, kind=kind, ready=True, **kwargs)


class SelectorTests(unittest.TestCase):
    def run_case(self, candidates, **extra):
        data = dict(slot=1, slots=2, components=["C1", "C2", "C3"],
                    next="C1", streak=0, candidates=candidates)
        data.update(extra)
        answer = select(data)
        return answer["key"] if answer else None

    def test_unchanged_code_still_discovers(self):
        self.assertEqual(self.run_case([candidate("new", "C1", "discover"),
            candidate("old", "C1", "regression", previous_inputs={"code":"x"}, current_inputs={"code":"x"})]), "new")

    def test_change_reopens(self):
        self.assertEqual(self.run_case([candidate("old", "C1", "regression",
            previous_inputs={"test":"x"}, current_inputs={"test":"y"})]), "old")

    def test_unknown_not_change(self):
        self.assertIsNone(self.run_case([candidate("old", "C1", "regression",
            previous_inputs={"code":"x"}, current_inputs={"code":"unknown"})]))

    def test_head_only_not_trigger(self):
        self.assertIsNone(self.run_case([candidate("old", "C1", "regression", target_sha="new")]))

    def test_new_evidence(self):
        self.assertEqual(self.run_case([candidate("old", "C1", "regression", trigger=True)]), "old")

    def test_ownership_and_retired_positions(self):
        self.assertEqual(self.run_case([candidate("other","C2","discover"),
            candidate("own","C3","discover")], retired=["C1"]), "own")

    def test_pending_before_other(self):
        self.assertEqual(self.run_case([candidate("new","C1","discover"),
            candidate("resume","C3","pending")], streak=3), "resume")

    def test_fairness(self):
        self.assertEqual(self.run_case([candidate("new","C1","discover"),
            candidate("follow","C3","followup", priority="P1")], streak=2), "new")

    def test_data_loss_override(self):
        self.assertEqual(self.run_case([candidate("new","C1","discover"),
            candidate("urgent","C3","followup", priority="P0", immediate_data_loss=True)], streak=2), "urgent")

    def test_cursor(self):
        self.assertEqual(self.run_case([candidate("a","C1","discover"),
            candidate("b","C3","discover")], next="C3"), "b")

    def test_no_ready(self):
        c = candidate("blocked","C1","followup")
        c["ready"] = False
        self.assertIsNone(self.run_case([c]))


if __name__ == "__main__":
    unittest.main()
