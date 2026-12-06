import unittest
from models.request import (Request, WithdrawalRequest, ComplaintRequest,
                            request_from_record)


def wd(**kw):
    d = dict(student_id="S1", section="A", reason="I am moving abroad.")
    d.update(kw)
    return WithdrawalRequest(**d)


def cp(**kw):
    d = dict(student_id="S1", section="A", reason="The grade is wrong.", category="Grades")
    d.update(kw)
    return ComplaintRequest(**d)


class TestRequest(unittest.TestCase):
    def test_abstract(self):
        with self.assertRaises(TypeError):
            Request("S1", "A", "reason text here")

    def test_new_is_pending_with_one_history_entry(self):
        r = wd()
        self.assertEqual(r.status, Request.PENDING)
        self.assertEqual(len(r.history), 1)

    def test_full_path_approved(self):
        r = wd()
        self.assertTrue(r.start_review("adm1").success)
        self.assertTrue(r.approve("adm1", "ok").success)
        self.assertEqual(r.status, Request.APPROVED)
        self.assertEqual(len(r.history), 3)

    def test_approve_from_pending_refused(self):
        r = wd()
        self.assertFalse(r.approve("adm1").success)
        self.assertEqual(r.status, Request.PENDING)

    def test_reject_needs_note(self):
        r = wd()
        r.start_review("adm1")
        self.assertFalse(r.reject("adm1", "   ").success)
        self.assertEqual(r.status, Request.UNDER_REVIEW)
        self.assertTrue(r.reject("adm1", "Not eligible").success)

    def test_final_status_cannot_change(self):
        r = wd()
        r.start_review("adm1")
        r.reject("adm1", "no")
        self.assertFalse(r.start_review("adm1").success)
        self.assertEqual(r.status, Request.REJECTED)

    def test_status_is_read_only(self):
        r = wd()
        with self.assertRaises(AttributeError):
            r.status = "APPROVED"

    def test_history_is_a_copy(self):
        r = wd()
        r.history[0]["note"] = "hacked"
        self.assertNotEqual(r.history[0]["note"], "hacked")

    def test_needs_info_loop(self):
        r = wd()
        r.start_review("adm1")
        self.assertFalse(r.request_information("adm1", "").success)
        self.assertTrue(r.request_information("adm1", "Send your ID").success)
        self.assertFalse(r.record_student_information("S2", "x").success)
        self.assertTrue(r.record_student_information("S1", "ID 123").success)
        self.assertEqual(r.status, Request.PENDING)

    def test_validate_withdrawal(self):
        self.assertTrue(wd().validate().success)
        self.assertFalse(wd(reason="short").validate().success)
        self.assertFalse(wd(reason=None).validate().success)
        self.assertFalse(wd(section="").validate().success)

    def test_validate_complaint(self):
        self.assertTrue(cp().validate().success)
        self.assertFalse(cp(category="").validate().success)
        self.assertFalse(cp(reason="bad").validate().success)

    def test_summary_is_one_line(self):
        self.assertNotIn("\n", wd().summary())
        self.assertNotIn("\n", cp().summary())

    def test_round_trip(self):
        for r in (wd(), cp()):
            r.start_review("adm1")
            r.request_information("adm1", "more info")
            back = request_from_record(r.to_record())
            self.assertIs(type(back), type(r))
            self.assertEqual(back.status, r.status)
            self.assertEqual(back.history, r.history)
            self.assertEqual(back.to_record(), r.to_record())

    def test_unknown_type(self):
        with self.assertRaises(ValueError):
            request_from_record({"request_type": "nope"})


if __name__ == "__main__":
    unittest.main()
