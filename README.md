# 🌯 Shawarma Rank

A leaderboard for rating shawarma spots with your friends. You make an account, add spots and review them. The questions are made for shawarma:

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
- **User accounts**: sign up, log in, log out. Passwords are hashed.
- **Leaderboard**: 🥇🥈🥉 for the top 3. Each spot shows its overall score, thoum score, average price and the % of people who'd come again. You can search by name, area or city.
- **Fair ranking**: each spot starts with 3 "neutral" reviews of 3/5, so one 5-star review can't beat a spot with 40 great reviews.
- **Spot pages**: score bars for each question, with a funny verdict for the average.
- **Profiles**: shows a user's reviews, total SAR spent, thobe drips and **badges** (🌯 First Bite, 🗺️ Shawarma Explorer, 👑 Shawarma Sheikh, 🧄 Garlic Royalty, 🧺 Laundry's Best Customer, 🏃 Back in Line).
- Each person gets one review per spot. Posting again updates it.
- Forms are protected against CSRF.

## Run it
```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app run --debug
```
Then open http://127.0.0.1:5000

The database (`instance/shawarma.db`, SQLite) is created the first time you run it.

## Tests
```bash
pip install -r requirements-dev.txt
pytest
```

## Customize
All the questions and their funny labels are in `SCORED_QUESTIONS` at the top of `app.py`. You can edit them or add new ones. If you add a question, also add a column for it to the `reviews` table in `SCHEMA` and delete `instance/shawarma.db`.

## Deploying
Set a real secret key before you put it online:
```bash
export SECRET_KEY="some-long-random-string"
```
