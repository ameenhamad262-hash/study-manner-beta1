# Study Manner — Vercel school-project edition

This folder contains the complete blue-and-teal Study Manner app, its Python API, and the database schema. It is prepared for Vercel's Python Functions with a managed PostgreSQL database such as Neon. You do not need to rent or maintain a server. Deployment requires your own Vercel and Neon accounts and a few setup steps.

## What is included

- `public/` — the responsive HTML, CSS and JavaScript interface.
- `api/index.py` — Python API: registration, sign-in, subjects, tasks, study sessions, reminders and progress data.
- `schema.sql` — the database tables. Run this once in your Neon database.
- `requirements.txt` and `vercel.json` — Python dependency and Vercel configuration.
- `start.bat` — optional Windows local demo using SQLite.

## Publish on Vercel with Neon

1. Create a free Neon account at https://neon.com/ and create a PostgreSQL project. In its SQL Editor, open `schema.sql` from this folder, copy all of it, and run it once. It creates the tables used by the app.
2. In Neon, select **Connect**, choose a **pooled** connection, and copy its complete connection string. Treat it like a password; do not put it in your Git repository or share it publicly.
3. Put the contents of this folder into a new personal GitHub repository. Keep `api`, `public`, `schema.sql`, `vercel.json`, and `requirements.txt` at the repository root. Do not upload a local `.env`, database file, or connection string.
4. Sign in to https://vercel.com/, create a project, and import that repository. Choose the **Other** framework preset if asked. Leave build and install commands at their defaults; the configuration supplies the `public` output directory.
5. Before the first deployment, add the environment variable `DATABASE_URL` with the Neon connection string in Vercel's project environment settings. Select Production and Preview as appropriate. If you add or change it after deploying, redeploy the project so the function receives the new value.
6. Deploy. Open the Vercel URL, create a test account, add a subject and task, then sign out and back in to check data persists. Never put the database connection string into a browser URL or screenshot.

A Vercel Marketplace Neon integration can provide the database instead. Ensure the project has an environment variable named exactly `DATABASE_URL`, and run the included schema in that database before testing. Providers and free-plan limits can change; confirm the selected plan in their dashboards.

## Important beta limits

- Vercel Functions are request-driven. An eligible reminder is created when its owner opens or uses the app during the 24 hours before its deadline. There is no always-running scheduler. If nobody opens the account during that whole window, no reminder is created afterward; this differs from the original report's uninterrupted background-reminder requirement.
- The app uses one PostgreSQL database; it does not migrate the previous local SQLite database. Accounts made in a local demo will not appear on Vercel.
- This school beta is not security audited. It has no password recovery, email or push notifications, rate limiting, or formal backups. Avoid real sensitive information and use test data for your presentation. Paid plans, custom domains and usage beyond free allowances may cost money; check current provider terms.
- The Vercel/Neon combination and the UI could not be deployed or browser-tested from the build environment. After deploying, use a preview deployment to verify registration, sign-in, account isolation, subject/task/session creation, reminders and progress before presenting it.

## Local demo on Windows

Install Python 3.10+ and double-click `start.bat`, then open http://127.0.0.1:8000. If `DATABASE_URL` is not set, the app creates a local `study_manner.db` SQLite file in this folder; this demo needs no third-party packages. Stop it by closing the terminal or pressing Ctrl+C. Local data is separate from Neon. The local app checks reminders on requests, like the Vercel version.

## Troubleshooting

- **Database not configured:** Add `DATABASE_URL` to the Vercel project and redeploy.
- **Database request failed:** Confirm the complete pooled connection string and run `schema.sql` in the same Neon database. Check Vercel function logs without sharing credentials.
- **First request is slow:** The database or serverless function may need to wake up after inactivity.
- **Changes do not show:** Push the files to the connected repository and wait for Vercel to finish a new deployment.
