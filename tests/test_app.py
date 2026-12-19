import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "CSRF_ENABLED": False,
                      "DATABASE": str(tmp_path / "test.db")})
    return app.test_client()


def signup(c, name, pw="secret123"):
    return c.post("/register", data={"username": name, "password": pw})


def review(c, spot_id, score=5, come_again="yes", price="15", drip=False):
    data = {k: score for k in ["thoum", "meat", "bread", "feeling", "value"]}
    data.update(come_again=come_again, price=price, comment="yum")
    if drip:
        data["thobe_drip"] = "1"
    return c.post(f"/spots/{spot_id}/review", data=data)


def add_spot(c, name, city="Riyadh"):
    r = c.post("/spots/new", data={"name": name, "area": "", "city": city})
    return int(r.headers["Location"].rstrip("/").split("/")[-1])


def test_home_page(client):
    assert b"Shawarma Leaderboard" in client.get("/").data


def test_register_login_logout(client):
    assert signup(client, "ahmad").status_code == 302
    assert b"@ahmad" in client.get("/").data
    client.post("/logout")
    assert b"@ahmad" not in client.get("/").data
    client.post("/login", data={"username": "AHMAD", "password": "secret123"})
    assert b"@ahmad" in client.get("/").data


def test_bad_password_and_duplicate_user(client):
    signup(client, "ahmad")
    client.post("/logout")
    r = client.post("/login", data={"username": "ahmad", "password": "nope"},
                    follow_redirects=True)
    assert b"Wrong username or password" in r.data
    r = signup(client, "Ahmad")
    assert b"taken" in client.get("/").data or r.status_code == 200


def test_must_login_to_add_or_review(client):
    assert client.get("/spots/new").status_code == 302
    assert client.post("/spots/1/review", data={}).status_code == 302


def test_review_and_profile(client):
    signup(client, "ahmad")
    sid = add_spot(client, "Thoum Palace")
    review(client, sid, score=5, come_again="line", drip=True)
    page = client.get(f"/spots/{sid}").data.decode()
    assert "Vampires left the city" in page      # thoum label for 5
    assert "15 SAR" in page
    prof = client.get("/users/ahmad").data.decode()
    assert "Back in Line" in prof and "First Bite" in prof


def test_review_updates_not_duplicates(client):
    signup(client, "ahmad")
    sid = add_spot(client, "Spot A")
    review(client, sid, score=2)
    review(client, sid, score=4)
    page = client.get(f"/spots/{sid}").data.decode()
    assert "1 review" in page and "4.0" in page


def test_invalid_review_rejected(client):
    signup(client, "ahmad")
    sid = add_spot(client, "Spot A")
    review(client, sid, score=9)
    assert "No reviews yet" in client.get(f"/spots/{sid}").data.decode()


def test_ranking_weights_review_count(client):
    # one perfect review should not beat many very good ones
    signup(client, "user0")
    lucky = add_spot(client, "One Hit Wonder")
    solid = add_spot(client, "Old Reliable")
    review(client, lucky, score=5)
    for i in range(1, 8):
        client.post("/logout")
        signup(client, f"user{i}")
        review(client, solid, score=5 if i % 2 else 4)
    html = client.get("/").data.decode()
    assert html.index("Old Reliable") < html.index("One Hit Wonder")


def test_csrf_blocks_forged_posts(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "t.db")})
    c = app.test_client()
    assert c.post("/register", data={"username": "x_x", "password": "123456"}).status_code == 400
