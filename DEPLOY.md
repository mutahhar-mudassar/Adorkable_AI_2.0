# Deploying Adorkable AI (version 2, Mood Match)

There are two ways to run the new version. Use **A** for the presentation in class
(it doesn't depend on Wi-Fi), and **B** if you also want a free link anyone can open.

## Demo accounts

| Account | Email | Password | What it shows |
|---|---|---|---|
| Female | `shanzaemudassar@gmail.com` | `shanzae` | 60 pieces: Western tops, trousers, skirts, dresses, blazers, kurtas, shalwars and 7 hijabs (hijab picked to match the mood) |
| Male | `mutahharmudassar@gmail.com` | `mutahhar` | 18 pieces: shirts, polos, trousers, blazers, kurtas, shalwars |

Each has a filled-in profile (skin tone, undertone, body shape), the full wardrobe, and four past
days of Mood Match with evening check-ins, so **Mood Check-in → What Adorkable learned** already shows a chart.

**Where the logins live (kept off GitHub):**
- On the laptop: `demo_accounts.json` in the project folder. Git ignores this file, so the passwords
  never end up on GitHub. Edit it to change the accounts.
- Online: a secret called `DEMO_ACCOUNTS` in the Streamlit Cloud app settings (step B2 below), so the
  passwords are not in the code on GitHub.
- If neither exists, the script falls back to `ayesha@adorkable.demo` / `ali@adorkable.demo` (password `Adorkable123`).

To start the demo accounts fresh (for example, the morning of the presentation):

```
python seed_demo_profiles.py --reset
```

This only rebuilds the demo accounts. If one of these emails already has **your own uploaded photos**
in it, `--reset` leaves that account alone and tells you, so real data is never deleted by accident.

> If you already registered `shanzaemudassar@gmail.com` or `mutahharmudassar@gmail.com` in the app on
> your laptop, the script won't overwrite that account. Its old password and wardrobe stay as they were.

---

## A. Run it on your laptop (Windows)

1. Copy everything from the zip into your `adorkable_ai` folder (replace files when asked).
   Your `venv`, `.env`, `adorkable.db` and `uploads` are not in the zip, so they stay as they are.
   If your laptop has changes that are not on GitHub, back up the folder first.
2. Double-click **`RUN_DEMO.bat`** in the project folder. It will:
   - add the two new libraries (or install everything the first time, 5–10 minutes),
   - create the demo accounts,
   - start the backend in a second window (port 8006),
   - start the app and open **http://localhost:8501**.
3. Go to **Register Login** and sign in with `shanzaemudassar@gmail.com` / `shanzae`
   or `mutahharmudassar@gmail.com` / `mutahhar`.

Keep both black windows open while presenting. To stop, close them (or press Ctrl+C).

**Doing it by hand instead** (two terminals, from the project folder):

```
venv\Scripts\activate
pip install email-validator greenlet
python seed_demo_profiles.py
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8006
```

```
venv\Scripts\activate
cd frontend
python -m streamlit run app.py
```

> The frontend always talks to the backend on **port 8006**. `FIX_AND_RUN.bat` starts the backend
> on port 8000, which the frontend can't reach, so use `RUN_DEMO.bat` instead.

---

## B. Put it online for free (Streamlit Community Cloud)

Streamlit Community Cloud hosts Streamlit apps for free from a GitHub repository and gives you a
link like `https://adorkable-ai.streamlit.app`. Adorkable starts its own backend inside the app
there (see `frontend/backend_launcher.py`), so nothing else needs hosting.

> Hugging Face Spaces no longer works for free: Docker and Gradio Spaces now need a paid PRO plan,
> and only Static Spaces (plain web pages, no Python) are free. That's why this guide uses Streamlit Cloud.

### 1. Put the new version on GitHub

The app is deployed from GitHub, so the new code has to be in the repository first.
Whoever owns `mutahhar-mudassar/Adorkable_AI` (Mutahhar) runs, from the project folder:

```
git checkout -b mood-match
```

Copy everything from `Adorkable_AI_v2.zip` into the folder (replace files when asked), then:

```
git add -A
git commit -m "Adorkable AI v2: Mood Match, new design, deployment"
git push -u origin mood-match
```

`demo_accounts.json` is ignored by git, so the demo passwords don't end up on GitHub.
(You can also merge `mood-match` into `main` on GitHub and deploy `main`.)

### 2. Create the app

1. Go to **https://share.streamlit.io** and **sign in with GitHub** (the account that can see the repository).
2. Click **Create app → Deploy a public app from GitHub**.
3. Fill in:
   - **Repository:** `mutahhar-mudassar/Adorkable_AI`
   - **Branch:** `mood-match` (or `main` if you merged it)
   - **Main file path:** `frontend/app.py`
   - **App URL:** pick a name, e.g. `adorkable-ai`
4. Open **Advanced settings**:
   - **Python version:** 3.12
   - **Secrets:** paste this (put your own long random text in `SECRET_KEY`; the weather line is optional):
     ```
     SECRET_KEY = "replace-this-with-any-long-random-text-of-40-characters"
     DEMO_ACCOUNTS = '''[{"email": "shanzaemudassar@gmail.com", "password": "shanzae", "gender": "female"}, {"email": "mutahharmudassar@gmail.com", "password": "mutahhar", "gender": "male"}]'''
     OPENWEATHER_API_KEY = "your-openweathermap-key"
     ```
5. Click **Deploy**. The first build takes about 5 minutes (it installs the libraries from
   `requirements.txt` and the system packages from `packages.txt`).
6. The first time the page opens it shows **Starting Adorkable AI…** for up to a minute while it creates the
   demo accounts and starts the backend. After that, sign in with the demo accounts.

### Good to know

- **Sleeping:** the app sleeps after about 12 hours without visitors. Open the link 5–10 minutes before
  you present; waking it takes a minute.
- **Data resets** when the app restarts or you push new code. The demo accounts are recreated automatically,
  but accounts other people register and their uploads are lost.
- **Public link:** anyone with the link can open the app and could sign in if they know the demo passwords.
- **Memory:** the free tier has a memory limit; Adorkable uses about 370 MB, well within it.
  TensorFlow is no longer installed for running the app (it's only needed to train the classifier:
  `pip install -r requirements-ml.txt`), which is what keeps it this small.
- **Logs:** if something goes wrong, open the app's menu → **Manage app** to see the logs.

### Other hosts (Docker)

The `Dockerfile` and `start.sh` still work on any host that runs Docker containers (a Hugging Face Space on a
PRO plan, Render, Railway, a VPS): `docker build -t adorkable-ai .` then
`docker run -p 7860:7860 -e SECRET_KEY=... -e DEMO_ACCOUNTS='[...]' adorkable-ai`. Without TensorFlow the
container needs well under 1 GB of memory.

---

## Presentation-day checklist

- [ ] The night before: run `python seed_demo_profiles.py --reset` (laptop) so the demo data is clean.
- [ ] Start the app with `RUN_DEMO.bat` 10 minutes early and sign in to both accounts once.
- [ ] If using the online link, open it 10 minutes early to wake the app.
- [ ] Show, in this order: Daily Outfit with **Type my plan** ("Viva at 10am, then dinner at 8pm"),
      the colors changing, then **Mood Check-in → What Adorkable learned**.
- [ ] Have the screenshots ready as a backup in case the laptop or Wi-Fi fails.
