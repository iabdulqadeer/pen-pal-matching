# Pen Pal Relay MVP (Flask)

A lightweight MVP for an anonymous, topic-based LGBTQ pen-pal service.

## Features
- Landing page with 3-step flow
- Signup with topic selection + 18+ confirmation
- Automatic topic-based matching
- Email notification stub logging on match
- Digital/scanned letter submission intake
- Admin dashboard for participants, matches, letters, and status updates
- About + FAQ placeholder pages

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000`.

## Notes
- Data is currently stored in SQLite (`penpal.db`) for MVP simplicity.
- File uploads are recorded by filename only in this starter; integrate secure object storage before production.
- Match emails are currently logged to stdout; wire to a transactional provider (Resend/Postmark/SES) for launch.
