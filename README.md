# ELEVENQUEST

Football scouting organisation management game.

## Development

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Copy `backend/.env.example` to `backend/.env` and configure SMTP to enable password-reset email delivery. In local development, the reset endpoint returns a one-time reset token to support testing without an email provider. Club signup includes optional browser location detection and a selectable or imported crest.
