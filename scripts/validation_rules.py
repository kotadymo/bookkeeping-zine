"""Reusable guards shared by the article and accounting validators."""
from html.parser import HTMLParser
import re


class ValidationError(ValueError):
    pass


_PLACEHOLDER = re.compile(r"\A\s*(?:(?:解答|答え|answer)\s*[：:]?|(?:TODO|TBD|FIXME|未記入|未設定|未検証))\s*\Z", re.I)
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def is_substantive_answer(value):
    """Reject blank and label-only values such as ``解答：``."""
    cleaned = re.sub(r"\s+", "", str(value or ""))
    return bool(cleaned) and not _PLACEHOLDER.fullmatch(cleaned)


def validate_episode_numbers(numbers, first=1, last=70):
    numbers = list(numbers)
    duplicates = sorted(n for n in set(numbers) if numbers.count(n) > 1)
    if duplicates:
        raise ValidationError(f"duplicate article numbers: {duplicates}")
    expected = list(range(first, last + 1))
    if sorted(numbers) != expected:
        missing = sorted(set(expected) - set(numbers))
        extra = sorted(set(numbers) - set(expected))
        raise ValidationError(f"article numbering gap or invalid number; missing={missing}, extra={extra}")


def validate_answer_coverage(article_ids, answer_ids):
    article_ids = list(article_ids)
    answer_ids = list(answer_ids)
    if len(article_ids) != len(set(article_ids)):
        raise ValidationError("duplicate quiz ID in articles")
    if len(answer_ids) != len(set(answer_ids)):
        raise ValidationError("duplicate answer-key ID")
    missing = sorted(set(article_ids) - set(answer_ids))
    unknown = sorted(set(answer_ids) - set(article_ids))
    if missing or unknown:
        raise ValidationError(f"answer-key coverage mismatch; missing={missing}, unknown={unknown}")


def validate_manual_audit(article_ids, audit_rows):
    """Require one documented independent result per quiz and no open mismatch."""
    audit_ids = []
    mismatches = []
    for row in audit_rows:
        question_id = row.get("question_id", "")
        result = row.get("independently_derived_result", "")
        status = row.get("comparison_result", "")
        if not question_id or not is_substantive_answer(result):
            raise ValidationError(f"incomplete manual audit row: {question_id or '<missing id>'}")
        if status not in ("match", "mismatch"):
            raise ValidationError(f"invalid manual audit status for {question_id}: {status}")
        if status == "mismatch":
            mismatches.append(question_id)
        audit_ids.append(question_id)
    validate_answer_coverage(article_ids, audit_ids)
    if mismatches:
        raise ValidationError(f"manual exercise audit has unresolved mismatches: {sorted(mismatches)}")


def validate_answer_rows(rows):
    ids = []
    for row in rows:
        ids.append(row.get("id", ""))
        if not is_substantive_answer(row.get("answer", "")):
            raise ValidationError(f"empty or placeholder answer: {row.get('id', '<missing id>')}")
    if any(not value for value in ids):
        raise ValidationError("answer row has no ID")
    if len(ids) != len(set(ids)):
        raise ValidationError("duplicate answer-key ID")
    return ids


def validate_balanced_totals(debits, credits, label="journal"):
    if sum(debits) != sum(credits):
        raise ValidationError(f"{label} is unbalanced: debit={sum(debits)}, credit={sum(credits)}")


def validate_journal_entry(actual_lines, expected_lines, label="journal entry"):
    """Compare the account, side and amount of each entry line, then balance it."""
    def normalize(lines):
        normalized = []
        for side, account, amount in lines:
            if side not in ("debit", "credit") or not account or int(amount) <= 0:
                raise ValidationError(f"invalid line in {label}: {(side, account, amount)}")
            normalized.append((side, account, int(amount)))
        return sorted(normalized)

    actual = normalize(actual_lines)
    expected = normalize(expected_lines)
    if actual != expected:
        raise ValidationError(f"{label} differs from expected lines: expected={expected}, actual={actual}")
    validate_balanced_totals(
        [amount for side, _, amount in actual if side == "debit"],
        [amount for side, _, amount in actual if side == "credit"],
        label,
    )


def validate_calculation(actual, expected, label="calculation"):
    if actual != expected:
        raise ValidationError(f"{label} mismatch: expected={expected}, actual={actual}")


def validate_period(start, end):
    if end < start:
        raise ValidationError(f"invalid period: end {end} precedes start {start}")


class _NestingParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag not in _VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag.lower() not in _VOID:
            self.stack.append(tag.lower())
            self.stack.pop()

    def handle_endtag(self, tag):
        tag = tag.lower()
        if not self.stack or self.stack[-1] != tag:
            raise ValidationError(f"invalid HTML nesting at </{tag}>; stack={self.stack[-6:]}")
        self.stack.pop()


def validate_html_nesting(source):
    parser = _NestingParser()
    parser.feed(source)
    parser.close()
    if parser.stack:
        raise ValidationError(f"unclosed HTML tags: {parser.stack[-6:]}")
