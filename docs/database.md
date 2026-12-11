# ZRXPLAY Database Schema

17 normalized tables managed via Alembic (`backend/migrations/versions/3dbc467a75b3_initial_schema.py`):
`users`, `user_profiles`, `user_sessions`, `quizzes`, `quiz_versions`, `questions`, `question_options`, `game_rooms`, `game_participants`, `game_rounds`, `player_answers`, `game_results`, `game_rewards`, `player_game_state`, `content_reports`, `audit_logs`, `platform_settings`.

All primary keys use UUIDs, timestamps are timezone-aware UTC, and `quiz_versions.snapshot_json` guarantees active rooms are insulated from mid-game quiz edits.
