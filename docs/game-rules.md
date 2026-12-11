# ZRXPLAY Game Rules & Scoring

## Base Educational Scoring
`speed_bonus = floor(500 * max(0, 1 - response_time / question_duration))`
`base_question_score = base_points + speed_bonus` (default `base_points = 1000`, `0` if incorrect/unanswered).

## Five Archetypes
1. **Luck & Speed (`luck_speed`):** `final_score = educational_score + (gold * 2)`.
2. **Sabotage (`sabotage`):** `final_score = educational_score + score_tokens + (energy * 2)`.
3. **Race (`race`):** `final_score = educational_score + (distance * 2) + (500 if finished else 0)`.
4. **Strategy / Defense (`strategy_defense`):** `final_score = educational_score + (enemies_defeated * 100) + (base_hp * 5) + (len(towers) * 50)`.
5. **Economy / Idle (`economy_idle`):** `final_score = educational_score + total_produced + (coins // 2)`.

## Tie-Breaking
1. `final_score` DESC
2. `educational_score` DESC
3. `correct_count` DESC
4. `total_response_time_ms` ASC
5. `display_name` ASC
