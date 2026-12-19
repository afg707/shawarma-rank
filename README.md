# 🌯 Shawarma Rank

A leaderboard for rating shawarma spots with your friends. Arabic by default, with English and a dark/light switch.

**Play it:** https://afg707.github.io/shawarma-rank/ (or open `index.html` in any browser)

Every review asks:

| Question | Scale |
|---|---|
| 🧄 How was the thoum? | 1 "Where's the garlic?" → 5 "Vampires left the city" |
| 🍗 How was the meat? | 1 "Was this cardboard?" → 5 "Straight from the saikh to heaven" |
| 🫓 Bread & wrap game? | 1 "Exploded in my hands" → 5 "Engineering masterpiece" |
| 💭 How was the feeling? | 1 😐 Regret → 5 😇 Spiritual experience |
| 💸 Worth the price? | 1 "Daylight robbery" → 5 "Basically free" |
| 💰 How much did you pay? | SAR |
| 🔁 Will you come again? | Already back in line / Yes / Maybe / Never again |
| 🧺 Did it drip on your thobe? | yes / no |

## Features
- **Real accounts:** sign up with a username and password. Everyone shares one leaderboard.
- **Comments and reactions:** reply to a friend's review ("bro 5 for thoum?? no way") and react with 🔥 🧄 😂 🤢 💯.
- **🔔 Latest feed** on the home page shows new reviews and comments. The page refreshes every 20 seconds.
- **Leaderboard:** 🥇🥈🥉, overall score, thoum score, average price and the % of people who'd come again.
- **Fair ranking:** each spot starts with 3 "neutral" reviews of 3/5, so one 5-star review can't beat a spot with 40 great reviews.
- **Profiles:** reviews, SAR spent, thobe drips and badges (🌯 First Bite, 🗺️ Shawarma Explorer, 👑 Shawarma Sheikh, 🧄 Garlic Royalty, 🧺 Laundry's Best Customer, 🏃 Back in Line, 🚫 Brutally Honest, 🔥 Hot Takes, 🗣️ Yapper).

## How it works
`index.html` is the whole app, hosted on GitHub Pages. The data lives in a free [Supabase](https://supabase.com) database. `supabase/schema.sql` creates the tables and the security rules: anyone can read, but you can only edit or delete your own reviews, comments and reactions. The publishable key in `index.html` is meant to be public.

## Editing
All the questions and their funny labels are in `QUESTIONS` near the top of the script in `index.html`.

## Server version
`flask-version/` has a Python/Flask version with real accounts (passwords) and one shared database for everyone. It needs a host that runs Python, like Render. See the code there to run it: `pip install -r requirements.txt` then `flask --app app run`.
