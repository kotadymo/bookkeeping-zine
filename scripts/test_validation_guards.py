"""Normal and abnormal inputs for shared validation guards."""
import unittest

from validation_rules import (
    ValidationError,
    is_substantive_answer,
    validate_answer_coverage,
    validate_answer_rows,
    validate_balanced_totals,
    validate_calculation,
    validate_episode_numbers,
    validate_html_nesting,
    validate_journal_entry,
    validate_manual_audit,
    validate_period,
)


class ValidationGuardTests(unittest.TestCase):
    def test_valid_article_sequence(self):
        validate_episode_numbers(range(1, 71))

    def test_missing_article_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_episode_numbers([n for n in range(1, 71) if n != 20])

    def test_wrong_article_number_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_episode_numbers([*range(1, 70), 71])

    def test_duplicate_article_number_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_episode_numbers([*range(1, 70), 69, 70])

    def test_valid_answer_row(self):
        self.assertTrue(is_substantive_answer("正解：B（60,000円）"))
        validate_answer_rows([{"id": "q001-1", "answer": "現金50,000円／借入金50,000円"}])

    def test_blank_and_label_only_answers_are_rejected(self):
        for value in ("", "  ", "解答：", "答え:", "TODO"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_answer_rows([{"id": "q020-1", "answer": value}])

    def test_duplicate_answer_id_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_answer_rows([
                {"id": "q001-1", "answer": "A"},
                {"id": "q001-1", "answer": "B"},
            ])

    def test_missing_and_unknown_answer_ids_are_rejected(self):
        with self.assertRaises(ValidationError):
            validate_answer_coverage(["q001-1", "q001-2"], ["q001-1"])
        with self.assertRaises(ValidationError):
            validate_answer_coverage(["q001-1"], ["q001-1", "q999-1"])

    def test_complete_manual_audit_is_accepted(self):
        validate_manual_audit(
            ["q001-1", "q001-2"],
            [
                {"question_id": "q001-1", "independently_derived_result": "¥50,000", "comparison_result": "match"},
                {"question_id": "q001-2", "independently_derived_result": "¥7,000", "comparison_result": "match"},
            ],
        )

    def test_manual_audit_rejects_missing_mismatch_and_blank_results(self):
        base = {"question_id": "q001-1", "independently_derived_result": "¥50,000", "comparison_result": "match"}
        with self.assertRaises(ValidationError):
            validate_manual_audit(["q001-1", "q001-2"], [base])
        with self.assertRaises(ValidationError):
            validate_manual_audit(["q001-1"], [{**base, "comparison_result": "mismatch"}])
        with self.assertRaises(ValidationError):
            validate_manual_audit(["q001-1"], [{**base, "independently_derived_result": ""}])

    def test_balanced_and_unbalanced_journals(self):
        validate_balanced_totals([100, 50], [100, 50])
        with self.assertRaises(ValidationError):
            validate_balanced_totals([100, 51], [100, 50])

    def test_wrong_but_balanced_journal_amount_is_rejected(self):
        expected = [("debit", "Cash", 100), ("credit", "Revenue", 100)]
        validate_journal_entry(expected, expected)
        wrong = [("debit", "Cash", 110), ("credit", "Revenue", 110)]
        with self.assertRaises(ValidationError):
            validate_journal_entry(wrong, expected, "wrong but balanced journal")

    def test_correct_and_incorrect_calculation(self):
        validate_calculation(13 * 4000, 52000, "cost")
        with self.assertRaises(ValidationError):
            validate_calculation(13 * 4000, 53000, "cost")

    def test_valid_and_invalid_html_nesting(self):
        validate_html_nesting("<div><p>text<br></p></div>")
        with self.assertRaises(ValidationError):
            validate_html_nesting("<div><p>text</div></p>")
        with self.assertRaises(ValidationError):
            validate_html_nesting("<div><p>text</p>")

    def test_valid_and_invalid_accounting_period(self):
        validate_period("2026-04-01", "2027-03-31")
        with self.assertRaises(ValidationError):
            validate_period("2027-04-01", "2027-03-31")


if __name__ == "__main__":
    unittest.main()
