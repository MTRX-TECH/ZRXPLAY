import math


def calculate_question_score(
    *,
    is_correct: bool,
    response_time_ms: int,
    question_duration_s: int,
    base_points: int = 1000,
) -> tuple[int, int, int]:
    """Calculate (base_points_awarded, speed_bonus, total_points) on the server.

    Formula:
        speed_bonus = floor(500 * max(0, 1 - response_time / question_duration))
        total_points = base_points + speed_bonus if is_correct else 0
    """
    if not is_correct:
        return 0, 0, 0

    duration_ms = max(1, question_duration_s * 1000)
    clamped_rt = max(0, min(response_time_ms, duration_ms))
    ratio = max(0.0, 1.0 - (clamped_rt / duration_ms))
    speed_bonus = math.floor(500 * ratio)
    total = base_points + speed_bonus
    return base_points, speed_bonus, total
