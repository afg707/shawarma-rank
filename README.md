# 🌯 Shawarma Rank

A leaderboard for rating shawarma spots with your friends.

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
- **Critics:** pick your name or join as someone new. Switch between people on the same phone.
- **Leaderboard:** 🥇🥈🥉 for the top 3. Each spot shows its overall score, thoum score, average price and the % of people who'd come again. You can search by name, area or city.
- **Fair ranking:** each spot starts with 3 "neutral" reviews of 3/5, so one 5-star review can't beat a spot with 40 great reviews.
- **Spot pages:** score bars for each question, with a funny verdict for the average.
- **Profiles:** shows a critic's reviews, total SAR spent, thobe drips and **badges** (🌯 First Bite, 🗺️ Shawarma Explorer, 👑 Shawarma Sheikh, 🧄 Garlic Royalty, 🧺 Laundry's Best Customer, 🏃 Back in Line, 🚫 Brutally Honest).
- **Export / Import:** reviews are saved in your browser. Export them to a file and send it to a friend. When they import it, everyone's reviews merge.

## Editing
All the questions and their funny labels are in `QUESTIONS` near the top of the script in `index.html`.

## Server version
`flask-version/` has a Python/Flask version with real accounts (passwords) and one shared database for everyone. It needs a host that runs Python, like Render. See the code there to run it: `pip install -r requirements.txt` then `flask --app app run`.
