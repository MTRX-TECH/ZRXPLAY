import re
from typing import Any

from app.quizzes.schemas import QuestionIn, QuestionOptionIn

_QUESTION_START_RE = re.compile(
    r"^\s*(?:Q(?:uestion)?\s*)?(\d+)\s*[\.\)\:\-]\s+(.+)$",
    re.IGNORECASE,
)
_OPTION_RE = re.compile(
    r"^\s*\(?([A-Fa-f])\)?\s*[\.\)\:\-]\s+(.+)$"
)
_ANSWER_RE = re.compile(
    r"^\s*(?:Answer|Correct(?:\s+Answer)?|Ans)\s*[:\-]\s*\(?([A-Fa-f])\)?\s*$",
    re.IGNORECASE,
)
_EXPLANATION_RE = re.compile(
    r"^\s*(?:Explanation|Note|Reason)\s*[:\-]\s*(.+)$",
    re.IGNORECASE,
)
_TIMER_RE = re.compile(
    r"^\s*(?:Timer|Time)\s*[:\-]\s*(\d+)\s*s?\s*$",
    re.IGNORECASE,
)


def parse_questions_from_text(
    raw_text: str,
    *,
    default_timer_seconds: int = 20,
    default_points: int = 1000,
) -> list[QuestionIn]:
    """Parse numbered questions and A-F options from raw pasted or .txt text.

    Supports formats like:
        1. Which language is used for Android?
        A. Python
        B. Kotlin *
        C. SQL
        D. HTML
        Answer: B
        Explanation: Kotlin is officially supported.
    """
    lines = [line.rstrip() for line in raw_text.splitlines()]
    blocks: list[list[str]] = []
    current_block: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_block:
                blocks.append(current_block)
                current_block = []
            continue

        if _QUESTION_START_RE.match(stripped) and current_block:
            # Start of a new numbered question without blank line separator
            blocks.append(current_block)
            current_block = [stripped]
        else:
            current_block.append(stripped)

    if current_block:
        blocks.append(current_block)

    parsed_questions: list[QuestionIn] = []
    for block in blocks:
        q_text_parts: list[str] = []
        options_raw: list[tuple[str, str, bool]] = []
        explicit_answer: str | None = None
        explanation: str | None = None
        timer_s = default_timer_seconds

        for idx, line in enumerate(block):
            if idx == 0:
                m_q = _QUESTION_START_RE.match(line)
                q_text_parts.append(m_q.group(2).strip() if m_q else line)
                continue

            m_ans = _ANSWER_RE.match(line)
            if m_ans:
                explicit_answer = m_ans.group(1).upper()
                continue

            m_exp = _EXPLANATION_RE.match(line)
            if m_exp:
                explanation = m_exp.group(1).strip()
                continue

            m_tim = _TIMER_RE.match(line)
            if m_tim:
                timer_s = max(5, min(300, int(m_tim.group(1))))
                continue

            m_opt = _OPTION_RE.match(line)
            if m_opt:
                code = m_opt.group(1).upper()
                opt_text = m_opt.group(2).strip()
                marked = False
                if opt_text.endswith("*") or opt_text.lower().endswith("(correct)"):
                    marked = True
                    opt_text = re.sub(r"(\*|\(correct\))$", "", opt_text, flags=re.IGNORECASE).strip()
                options_raw.append((code, opt_text, marked))
                continue

            # Continuation of question text if before any options
            if not options_raw:
                q_text_parts.append(line)

        question_text = " ".join(q_text_parts).strip()
        if not question_text or len(options_raw) < 2:
            continue

        # Determine which option is correct
        correct_code = explicit_answer
        if not correct_code:
            for code, _, marked in options_raw:
                if marked:
                    correct_code = code
                    break
        if not correct_code or correct_code not in {c for c, _, _ in options_raw}:
            correct_code = options_raw[0][0]

        # Deduplicate option codes preserving order (max 6)
        seen_codes: set[str] = set()
        opts: list[QuestionOptionIn] = []
        for code, text, _ in options_raw:
            if code in seen_codes or len(opts) >= 6:
                continue
            seen_codes.add(code)
            opts.append(
                QuestionOptionIn(
                    option_code=code,
                    option_text=text,
                    is_correct=(code == correct_code),
                )
            )

        if len(opts) < 2:
            continue

        q_type = "true_false" if len(opts) == 2 and {o.option_code for o in opts} == {"A", "B"} and {
            o.option_text.lower() for o in opts
        } == {"true", "false"} else "multiple_choice"

        parsed_questions.append(
            QuestionIn(
                question_type=q_type,
                question_text=question_text,
                explanation=explanation,
                timer_seconds=timer_s,
                points=default_points,
                options=opts,
            )
        )

    if not parsed_questions:
        raise ValueError(
            "No valid questions found. Use numbered questions (e.g. '1. ...') with options ('A. ...', 'B. ...')."
        )
    return parsed_questions


def serialize_import_preview(questions: list[QuestionIn]) -> list[dict[str, Any]]:
    return [q.model_dump() for q in questions]
