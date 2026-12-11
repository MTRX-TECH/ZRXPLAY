# ZRXPLAY — HOST. PLAY. COMPETE.

**Owner:** MTRX TECH  
**Category:** Real-time interactive learning and multiplayer quiz gaming platform

## Overview

ZRXPLAY is a Host-controlled real-time multiplayer quiz gaming platform where one shared quiz engine powers five selectable game archetypes:

1. **Luck & Speed** (`luck_speed`)
2. **Sabotage** (`sabotage`)
3. **Race** (`race`)
4. **Strategy / Defense** (`strategy_defense`)
5. **Economy / Idle** (`economy_idle`)

### Core Architectural Guarantees

- **Three Roles Only:** `super_admin`, `host`, and guest `player`.
- **Zero-Friction Guest Play:** Players join via a 6-digit PIN and display name without accounts, emails, or passwords.
- **Strict Host / Player Data Isolation:** Host receives complete questions, full option texts, correct answers, and the live leaderboard. Players receive only option codes (`A`–`F`), round deadline, and their own personal archetype state.

## Local Development

### Backend

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### Frontend

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173`.
