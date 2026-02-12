# Popcorn MVP (Movie-Lovers Matching + Theater Meetups)

This is a **local, runnable MVP** you can test today.

It includes:
- Signup/login (JWT)
- Movie-taste profile (3 genres, 3 actors, 3 directors, 3 movies)
- Matching engine (weighted similarity)
- **Dating**: browse matches + like/unlike + chats (verification-gated)
- **Group** + **Family**: create/list/RSVP meetups (verification-gated)
- Simulated verification levels (email/phone/ID/liveness)

> Note: This is a dev MVP, not production security or scalability.

---

## 1) Run the backend (FastAPI)

From the project root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate  # Windows PowerShell
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Backend will run at: `http://127.0.0.1:8000`

---

## 2) Run the frontend (static)

Option A (simple):

```bash
cd ../frontend
python -m http.server 5173
```

Open: `http://127.0.0.1:5173`

If you use a different backend URL, set it in Dev Tools console:

```js
localStorage.setItem('apiBase','http://127.0.0.1:8000')
```

---

## 3) Test flow (recommended)

1. Register 3–5 users
2. For each: fill out their Profile (taste picks)
3. Go to **Verify** and toggle steps (simulate verification)
4. Go to **Dating** and browse matches
5. Like a match → open **Chats** → send messages
6. Create a **Group** or **Family** meetup → RSVP with another user

---

## Matching logic (quick)

Weights:
- Genres 30%
- Favorite Movies 30%
- Actors 20%
- Directors 20%

Score includes:
- Overlap ratio
- Minor bonus for exact movie matches

---

## Next upgrades (roadmap)

- Real catalog (TMDB) for normalized titles (no typos)
- Real identity verification provider + moderation queue
- Theater + showtime integration
- Safety features: share plan, check-in timer, emergency/report pipeline
- Better chat (typing indicators, media restrictions, abuse detection)
- Push notifications
- Match explainability (“You matched because…”) + taste evolution
