"""Shawarma Rank - rate shawarma spots with your friends.

Run:  flask --app app run --debug
"""
import os
import re
import secrets
import sqlite3
from functools import wraps

from flask import (Flask, abort, current_app, flash, g, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

# ---------------------------------------------------------------------------
# The fun part: the review questions
# ---------------------------------------------------------------------------
# Each scored question is 1-5 and has its own funny label for every level.
SCORED_QUESTIONS = [
    {
        "key": "thoum",
        "emoji": "🧄",
        "question": "How was the thoum?",
        "labels": {
            1: "Where's the garlic?",
            2: "Shy little thoum",
            3: "Respectable thoum",
            4: "Can't talk to anyone for 3 hours",
            5: "Vampires left the city",
        },
    },
    {
        "key": "meat",
        "emoji": "🍗",
        "question": "How was the meat?",
        "labels": {
            1: "Was this cardboard?",
            2: "Dry like the Nafud",
            3: "It did the job",
            4: "Juicy, crispy edges",
            5: "Straight from the saikh to heaven",
        },
    },
    {
        "key": "bread",
        "emoji": "🫓",
        "question": "Bread & wrap game?",
        "labels": {
            1: "Exploded in my hands",
            2: "Soggy by bite three",
            3: "Held together",
            4: "Toasted and tight",
            5: "Engineering masterpiece",
        },
    },
    {
        "key": "feeling",
        "emoji": "💭",
        "question": "How was the feeling?",
        "labels": {
            1: "😐 Regret",
            2: "🙂 Fine I guess",
            3: "😋 Happy belly",
            4: "🤤 Couldn't stop smiling",
            5: "😇 Spiritual experience",
        },
    },
    {
        "key": "value",
        "emoji": "💸",
        "question": "Worth the price?",
        "labels": {
            1: "Daylight robbery",
            2: "A bit much",
            3: "Fair",
            4: "Good deal",
            5: "Basically free",
        },
    },
]
SCORED_KEYS = [q["key"] for q in SCORED_QUESTIONS]

COME_AGAIN = {
    "line": "🏃 I'm already back in line",
    "yes": "✅ Yes, for sure",
    "maybe": "🤔 Maybe if I'm nearby",
    "no": "🚫 Never again",
}
COME_AGAIN_POSITIVE = {"line", "yes"}

# Every spot starts as if it already had PRIOR_WEIGHT "neutral" reviews of
# PRIOR_SCORE. New spots have to earn their place, so one 5-star review
# can't beat a spot with 40 great reviews.
PRIOR_WEIGHT = 3
PRIOR_SCORE = 3.0

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS spots (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    area       TEXT NOT NULL DEFAULT '',
    city       TEXT NOT NULL DEFAULT '',
    added_by   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (name COLLATE NOCASE, area COLLATE NOCASE, city COLLATE NOCASE)
);

CREATE TABLE IF NOT EXISTS reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    spot_id     INTEGER NOT NULL REFERENCES spots(id) ON DELETE CASCADE,
    thoum       INTEGER NOT NULL CHECK (thoum   BETWEEN 1 AND 5),
    meat        INTEGER NOT NULL CHECK (meat    BETWEEN 1 AND 5),
    bread       INTEGER NOT NULL CHECK (bread   BETWEEN 1 AND 5),
    feeling     INTEGER NOT NULL CHECK (feeling BETWEEN 1 AND 5),
    value       INTEGER NOT NULL CHECK (value   BETWEEN 1 AND 5),
    price       REAL CHECK (price IS NULL OR price >= 0),
    come_again  TEXT NOT NULL CHECK (come_again IN ('line','yes','maybe','no')),
    thobe_drip  INTEGER NOT NULL DEFAULT 0,
    comment     TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, spot_id)
);
"""


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    with app.app_context():
        get_db().executescript(SCHEMA)
        close_db()


def overall_expr(prefix="r."):
    parts = " + ".join(f"{prefix}{k}" for k in SCORED_KEYS)
    return f"(({parts}) / {float(len(SCORED_KEYS))})"


def ranked_spots(search=""):
    """All spots with stats, best first."""
    db = get_db()

    sql = f"""
        SELECT s.*,
               COUNT(r.id)                     AS n_reviews,
               AVG({overall_expr()})           AS avg_score,
               SUM({overall_expr()})           AS sum_score,
               AVG(r.thoum)                    AS avg_thoum,
               AVG(r.price)                    AS avg_price,
               SUM(r.come_again IN ('line','yes')) AS n_come_again,
               SUM(r.thobe_drip)               AS n_drips
        FROM spots s
        LEFT JOIN reviews r ON r.spot_id = s.id
        WHERE (? = '' OR s.name LIKE ? OR s.area LIKE ? OR s.city LIKE ?)
        GROUP BY s.id
    """
    like = f"%{search}%"
    rows = [dict(r) for r in db.execute(sql, (search, like, like, like))]
    for r in rows:
        n = r["n_reviews"]
        r["rank_score"] = ((PRIOR_WEIGHT * PRIOR_SCORE + (r["sum_score"] or 0))
                           / (PRIOR_WEIGHT + n)) if n else None
        r["come_again_pct"] = round(100 * r["n_come_again"] / n) if n else None
    rows.sort(key=lambda r: (r["rank_score"] is None,
                             -(r["rank_score"] or 0), -r["n_reviews"],
                             r["name"].lower()))
    return rows


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------
def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-me"),
        DATABASE=os.path.join(app.instance_path, "shawarma.db"),
        CSRF_ENABLED=True,
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    app.teardown_appcontext(close_db)
    init_db(app)

    # ---- helpers available in templates ----------------------------------
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals.update(
        csrf_token=csrf_token,
        QUESTIONS=SCORED_QUESTIONS,
        COME_AGAIN=COME_AGAIN,
    )

    @app.template_filter("score")
    def fmt_score(v):
        return "–" if v is None else f"{v:.1f}"

    @app.template_filter("sar")
    def fmt_sar(v):
        return "–" if v is None else f"{v:.0f} SAR"

    @app.template_filter("label")
    def label_for(value, key):
        q = next(q for q in SCORED_QUESTIONS if q["key"] == key)
        return q["labels"].get(int(round(value)), "") if value else ""

    # ---- request hooks ---------------------------------------------------
    @app.before_request
    def load_user_and_check_csrf():
        uid = session.get("user_id")
        g.user = None
        if uid is not None:
            g.user = get_db().execute(
                "SELECT id, username FROM users WHERE id = ?", (uid,)).fetchone()
        if request.method == "POST" and app.config["CSRF_ENABLED"]:
            token = session.get("_csrf")
            if not token or token != request.form.get("_csrf"):
                abort(400, "Bad or missing form token. Refresh and try again.")

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Log in first, habibi.")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    # ---- pages -----------------------------------------------------------
    @app.route("/")
    def index():
        q = request.args.get("q", "").strip()
        db = get_db()
        stats = db.execute(f"""
            SELECT (SELECT COUNT(*) FROM users)   AS users,
                   (SELECT COUNT(*) FROM spots)   AS spots,
                   (SELECT COUNT(*) FROM reviews) AS reviews,
                   (SELECT COALESCE(SUM(thobe_drip),0) FROM reviews) AS drips
        """).fetchone()
        return render_template("index.html", spots=ranked_spots(q), q=q,
                               stats=stats)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            error = None
            if not USERNAME_RE.match(username):
                error = "Username: 3–20 letters, numbers or _."
            elif len(password) < 6:
                error = "Password needs at least 6 characters."
            if error is None:
                try:
                    db = get_db()
                    cur = db.execute(
                        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                        (username, generate_password_hash(password)))
                    db.commit()
                except sqlite3.IntegrityError:
                    error = "That username is taken."
                else:
                    session.clear()
                    session["user_id"] = cur.lastrowid
                    flash(f"Welcome to the council of shawarma, {username}! 🌯")
                    return redirect(url_for("index"))
            flash(error)
        return render_template("auth.html", mode="register")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                nxt = request.args.get("next", "")
                if not nxt.startswith("/") or nxt.startswith("//"):
                    nxt = url_for("index")
                return redirect(nxt)
            flash("Wrong username or password.")
        return render_template("auth.html", mode="login")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/spots/new", methods=["GET", "POST"])
    @login_required
    def new_spot():
        if request.method == "POST":
            name = request.form.get("name", "").strip()[:80]
            area = request.form.get("area", "").strip()[:60]
            city = request.form.get("city", "").strip()[:60]
            if not name:
                flash("The spot needs a name.")
            else:
                db = get_db()
                try:
                    cur = db.execute(
                        "INSERT INTO spots (name, area, city, added_by) "
                        "VALUES (?, ?, ?, ?)", (name, area, city, g.user["id"]))
                    db.commit()
                except sqlite3.IntegrityError:
                    flash("That spot is already on the list.")
                else:
                    flash("Spot added. Now tell us how it was 👇")
                    return redirect(url_for("spot", spot_id=cur.lastrowid))
        return render_template("new_spot.html")

    @app.route("/spots/<int:spot_id>")
    def spot(spot_id):
        db = get_db()
        s = db.execute(
            "SELECT s.*, u.username AS added_by_name FROM spots s "
            "LEFT JOIN users u ON u.id = s.added_by WHERE s.id = ?",
            (spot_id,)).fetchone()
        if s is None:
            abort(404)
        avg_cols = ", ".join(f"AVG({k}) AS {k}" for k in SCORED_KEYS)
        stats = db.execute(f"""
            SELECT COUNT(*) AS n, {avg_cols},
                   AVG({overall_expr('')}) AS overall,
                   AVG(price) AS price,
                   MIN(price) AS min_price, MAX(price) AS max_price,
                   SUM(thobe_drip) AS drips
            FROM reviews WHERE spot_id = ?""", (spot_id,)).fetchone()
        come_again = {row["come_again"]: row["c"] for row in db.execute(
            "SELECT come_again, COUNT(*) c FROM reviews WHERE spot_id = ? "
            "GROUP BY come_again", (spot_id,))}
        reviews = db.execute(f"""
            SELECT r.*, u.username, {overall_expr()} AS overall
            FROM reviews r JOIN users u ON u.id = r.user_id
            WHERE r.spot_id = ? ORDER BY r.updated_at DESC, r.id DESC""",
            (spot_id,)).fetchall()
        mine = None
        if g.user:
            mine = db.execute(
                "SELECT * FROM reviews WHERE spot_id = ? AND user_id = ?",
                (spot_id, g.user["id"])).fetchone()
        rank = next((i + 1 for i, r in enumerate(ranked_spots())
                     if r["id"] == spot_id and r["n_reviews"]), None)
        return render_template("spot.html", spot=s, stats=stats,
                               come_again=come_again, reviews=reviews,
                               mine=mine, rank=rank)

    @app.post("/spots/<int:spot_id>/review")
    @login_required
    def save_review(spot_id):
        db = get_db()
        if db.execute("SELECT 1 FROM spots WHERE id = ?", (spot_id,)).fetchone() is None:
            abort(404)
        f = request.form
        try:
            scores = {k: int(f[k]) for k in SCORED_KEYS}
            if not all(1 <= v <= 5 for v in scores.values()):
                raise ValueError
            come_again = f["come_again"]
            if come_again not in COME_AGAIN:
                raise ValueError
            price_raw = f.get("price", "").strip()
            price = float(price_raw) if price_raw else None
            if price is not None and not (0 <= price <= 10000):
                raise ValueError
        except (KeyError, ValueError):
            flash("Answer every question (prices must be a normal number).")
            return redirect(url_for("spot", spot_id=spot_id) + "#review")

        thobe_drip = 1 if f.get("thobe_drip") else 0
        comment = f.get("comment", "").strip()[:500]
        db.execute(f"""
            INSERT INTO reviews (user_id, spot_id, {", ".join(SCORED_KEYS)},
                                 price, come_again, thobe_drip, comment)
            VALUES (?, ?, {", ".join("?" * len(SCORED_KEYS))}, ?, ?, ?, ?)
            ON CONFLICT (user_id, spot_id) DO UPDATE SET
                {", ".join(f"{k} = excluded.{k}" for k in SCORED_KEYS)},
                price = excluded.price, come_again = excluded.come_again,
                thobe_drip = excluded.thobe_drip, comment = excluded.comment,
                updated_at = CURRENT_TIMESTAMP
        """, (g.user["id"], spot_id, *scores.values(), price, come_again,
              thobe_drip, comment))
        db.commit()
        flash("Review saved. The shawarma council thanks you. 🌯")
        return redirect(url_for("spot", spot_id=spot_id))

    @app.post("/spots/<int:spot_id>/review/delete")
    @login_required
    def delete_review(spot_id):
        db = get_db()
        db.execute("DELETE FROM reviews WHERE spot_id = ? AND user_id = ?",
                   (spot_id, g.user["id"]))
        db.commit()
        flash("Review deleted.")
        return redirect(url_for("spot", spot_id=spot_id))

    @app.route("/users/<username>")
    def user(username):
        db = get_db()
        u = db.execute("SELECT * FROM users WHERE username = ?",
                       (username,)).fetchone()
        if u is None:
            abort(404)
        reviews = db.execute(f"""
            SELECT r.*, s.name AS spot_name, s.area, s.city,
                   {overall_expr()} AS overall
            FROM reviews r JOIN spots s ON s.id = r.spot_id
            WHERE r.user_id = ? ORDER BY overall DESC, r.updated_at DESC""",
            (u["id"],)).fetchall()
        n = len(reviews)
        summary = {
            "n": n,
            "avg_thoum": sum(r["thoum"] for r in reviews) / n if n else None,
            "spent": sum(r["price"] or 0 for r in reviews),
            "drips": sum(r["thobe_drip"] for r in reviews),
            "fav": reviews[0]["spot_name"] if n else None,
        }
        badges = []
        if n >= 1:
            badges.append("🌯 First Bite")
        if n >= 5:
            badges.append("🗺️ Shawarma Explorer")
        if n >= 15:
            badges.append("👑 Shawarma Sheikh")
        if summary["drips"] >= 3:
            badges.append("🧺 Laundry's Best Customer")
        if n and summary["avg_thoum"] >= 4.5:
            badges.append("🧄 Garlic Royalty")
        if n and any(r["come_again"] == "line" for r in reviews):
            badges.append("🏃 Back in Line")
        return render_template("user.html", profile=u, reviews=reviews,
                               summary=summary, badges=badges)

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404,
                               msg="This page fell out of the wrap."), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, msg=e.description), 400

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
