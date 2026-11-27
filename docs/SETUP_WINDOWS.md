# Vriddhi setup on Windows ($0 a month)

> Vriddhi is a personal research and learning tool, not financial advice.

About 60–90 minutes the first time. Do the parts in order. Every command goes in the
**VS Code terminal** (PowerShell) unless it says otherwise.

## The final architecture

```
                ┌──────────────── GitHub (private repo "vriddhi") ────────────────┐
 Your PC        │  code  ──►  GitHub Actions (free cron)                          │
 VS Code  ─push─►            17:00 IST: India run   04:00 IST: US run           │
                └───────────────────────┬─────────────────────────────────────────┘
                                        │ writes reports, paper journal, baskets
                                        ▼
                               Neon Postgres (free)  ◄──── reads ──── Render web service (free)
                                        │                            Streamlit dashboard + password
                                        ▼
                               Telegram bot (free) ──► your phone: daily and month-end alerts
```

| Piece | Service | Free limit | Vriddhi's use |
|---|---|---|---|
| Daily job | GitHub Actions (private repo) | 2,000 min/month | ~5 min × ~44 runs ≈ 220 min |
| Database | Neon Free | 1 GB, 100 CU-hours/month, sleeps after 5 min | a few MB, minutes of compute a day |
| Dashboard | Render Free web service | 750 h/month, sleeps after 15 min idle | wakes in ~1 min when you open it |
| Alerts | Telegram Bot API | free | 2 messages a day |
| Prices, news | Yahoo Finance, Google News RSS | free, unofficial | can occasionally fail or rate-limit |

No card is needed anywhere. Do not create Render cron jobs or background workers: those are paid.

---

## Part A: Install the tools (once)

1. **Python 3.12**: download from <https://www.python.org/downloads/windows/>.
   On the first installer screen, **tick "Add python.exe to PATH"**, then Install.
2. **Git for Windows**: <https://git-scm.com/download/win>. Accept the defaults.
3. **VS Code**: <https://code.visualstudio.com/>. Open it, press `Ctrl+Shift+X`, install **Python** (by Microsoft).
4. Open a terminal in VS Code: `Ctrl+`` ` (backtick). Check:
   ```powershell
   python --version     # Python 3.12.x
   git --version
   ```
5. Tell Git who you are (once):
   ```powershell
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```

## Part B: Get the code

1. On GitHub: **New repository** → name `vriddhi` → **Private** → do **not** add a README → Create.
2. Tell Claude in the project thread that the repo exists. Claude pushes the code to it.
3. In VS Code: `Ctrl+Shift+P` → **Git: Clone** → paste `https://github.com/<your-username>/vriddhi.git`
   → pick a folder such as `C:\Projects` → **Open**. Sign in to GitHub in the browser window if asked.

## Part C: Python environment

In the VS Code terminal, inside the `vriddhi` folder:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned   # once; answer Y. Lets the next line run.
.venv\Scripts\Activate.ps1                            # prompt now starts with (.venv)
python -m pip install --upgrade pip
pip install -r requirements.txt
```
Then `Ctrl+Shift+P` → **Python: Select Interpreter** → choose the one in `.venv`.
Every time you open a new terminal, run `.venv\Scripts\Activate.ps1` first (VS Code usually does it for you).

## Part D: Neon database

1. Sign up at <https://neon.com> (GitHub login is fine).
2. **New project** → name `vriddhi` → region **AWS Asia Pacific (Singapore)** → Create.
3. On the project dashboard, click **Connect**, keep the defaults, and copy the connection string.
   It looks like `postgresql://neondb_owner:...@ep-...aws.neon.tech/neondb?sslmode=require`.
4. In VS Code, copy `.env.example` to a new file named `.env` and paste the string after `DATABASE_URL=`.
   `.env` is in `.gitignore`, so it never goes to GitHub. Vriddhi creates its own tables on the first run.

## Part E: Telegram bot

1. In Telegram, open **@BotFather** → send `/newbot` → choose a name (e.g. *Vriddhi Alerts*) and a username
   ending in `bot`. Copy the **token** into `.env` as `TELEGRAM_BOT_TOKEN=`.
2. Open your new bot and send it any message (e.g. `hi`).
3. In a browser open `https://api.telegram.org/bot<TOKEN>/getUpdates` (your token in place of `<TOKEN>`).
   Find `"chat":{"id":123456789` and put that number in `.env` as `TELEGRAM_CHAT_ID=`.
4. Pick a strong dashboard password and put it in `.env` as `DASHBOARD_PASSWORD=`.
   Never share the token or password, including with Claude.

## Part F: First run on your PC

```powershell
python run_daily.py IN US      # takes 1–2 minutes; a Telegram message should arrive
streamlit run dashboard.py     # opens http://localhost:8501, log in with your password
```
Run it **after market close** (India after 15:30 IST). Mid-session runs use a half-formed day's candle.
Press `Ctrl+C` in the terminal to stop the dashboard.

## Part G: Switch on the daily job (GitHub Actions)

1. GitHub → your `vriddhi` repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
   Add three: `DATABASE_URL`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (same values as in `.env`).
2. **Actions** tab → enable workflows if asked → **vriddhi-daily** → **Run workflow** → `IN US` → Run.
   After ~5 minutes it should be green and Telegram should ping you.
3. From now on it runs by itself: India at 17:00 IST (Mon–Fri), US at 04:00 IST (Tue–Sat).
   GitHub's schedule can run 5–30 minutes late on busy days. That's normal.

## Part H: Dashboard on Render

1. Sign up at <https://render.com> with your GitHub account and allow access to the `vriddhi` repo.
2. **New** → **Blueprint** → pick `vriddhi`. Render reads `render.yaml` and shows one **free** web service.
3. It asks for `DATABASE_URL` and `DASHBOARD_PASSWORD`: paste the same values. **Apply**.
4. The first build takes ~5 minutes. Your dashboard lives at `https://vriddhi-dashboard-xxxx.onrender.com`.
   Bookmark it. After 15 idle minutes it sleeps; the next visit takes about a minute to wake. Expected and free.

## Part I: Everyday Git (all you need)

```powershell
git pull                          # get changes Claude pushed
git status                        # see what you changed
git add .                         # stage your changes
git commit -m "Tighten stop rule"  # save a snapshot with a message
git push                          # send to GitHub (Render redeploys automatically)
```
In VS Code you can do the same with the **Source Control** icon (`Ctrl+Shift+G`): type a message, ✓ Commit, then **Sync**.

## Where to change things

| You want to change | Edit |
|---|---|
| Capital, risk per trade, max positions, kill switch | `vriddhi/config.py` → `MARKETS`, `RISK` |
| Swing rules, fundamentals thresholds, momentum basket size | `vriddhi/config.py` → `STRATEGY`, `FUNDAMENTALS`, `MOMENTUM` |
| Stocks scanned | `vriddhi/universe.py` |
| Alert times | `.github/workflows/daily.yml` (`cron`, in UTC: IST minus 5:30) |

Re-run `python run_backtest.py` after changing any rule, and read the verdict before trusting it.

## If something goes wrong

| Symptom | Likely cause and fix |
|---|---|
| `Activate.ps1 cannot be loaded` | Run the `Set-ExecutionPolicy` line in Part C. |
| No Telegram message | Check the token and chat ID; you must have messaged the bot once first. |
| Action fails with Yahoo errors | Yahoo sometimes rate-limits GitHub's servers. Re-run it from the Actions tab. |
| Dashboard shows "No run yet" | The daily job hasn't written to Neon yet, or `DATABASE_URL` differs between GitHub and Render. |
| Dashboard says it is locked | `DASHBOARD_PASSWORD` isn't set in Render → your service → Environment. |
| Neon "compute quota exceeded" | Very unlikely at this size. It resets monthly. |
