from typing import Any


def validate_option_submission(
    question_snapshot: dict[str, Any],
    submitted_option_code: str,
) -> tuple[bool, str]:
    """Validate submitted option code against the private immutable quiz snapshot.

    Returns (is_valid_option_code, is_correct).
    Raises ValueError if submitted_option_code is not in the question's available codes.
    """
    code = submitted_option_code.strip().upper()
    valid_codes = {opt["code"] for opt in question_snapshot.get("options", [])}
    if code not in valid_codes:
        raise ValueError(f"Invalid option code '{code}' for this question")

    correct_code = question_snapshot.get("correct_option_code")
    return (code == correct_code), code
