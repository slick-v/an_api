import pytest


def create_note(client, user, title="My note"):
    return client.post("/notes", json={"title": title, "content": "hello"}, headers=user).json()


def get_notes(client, user, **params):
    return client.get("/notes", params=params, headers=user).json()


# ---------- Create, edit, delete ----------
def test_create_note(client, alice):
    note = create_note(client, alice)
    assert note["title"] == "My note"
    assert get_notes(client, alice) == [note]


def test_edit_note(client, alice):
    note = create_note(client, alice)
    res = client.put(f"/notes/{note['id']}", json={"title": "New", "content": "changed"}, headers=alice)
    assert res.status_code == 200
    assert get_notes(client, alice) == [{"id": note["id"], "title": "New", "content": "changed"}]


def test_delete_note(client, alice):
    note = create_note(client, alice)
    assert client.delete(f"/notes/{note['id']}", headers=alice).status_code == 200
    assert get_notes(client, alice) == []


def test_missing_note_returns_404(client, alice):
    assert client.put("/notes/999", json={"title": "x"}, headers=alice).status_code == 404
    assert client.delete("/notes/999", headers=alice).status_code == 404


# ---------- Privacy: the most important tests ----------
def test_users_only_see_their_own_notes(client, alice, bob):
    create_note(client, alice)
    assert get_notes(client, bob) == []


def test_users_cannot_edit_others_notes(client, alice, bob):
    note = create_note(client, alice)
    res = client.put(f"/notes/{note['id']}", json={"title": "hacked"}, headers=bob)
    assert res.status_code == 404
    assert get_notes(client, alice) == [note]


def test_users_cannot_delete_others_notes(client, alice, bob):
    note = create_note(client, alice)
    assert client.delete(f"/notes/{note['id']}", headers=bob).status_code == 404
    assert get_notes(client, alice) == [note]


# ---------- Limits ----------
@pytest.mark.parametrize("title, content, expected", [
    ("", "", 422),
    ("x" * 100, "", 200),
    ("x" * 101, "", 422),
    ("ok", "x" * 10_000, 200),
    ("ok", "x" * 10_001, 422),
])
def test_note_limits(client, alice, title, content, expected):
    res = client.post("/notes", json={"title": title, "content": content}, headers=alice)
    assert res.status_code == expected


# ---------- Pagination ----------
def test_pages_show_every_note_once_newest_first(client, alice):
    created = [create_note(client, alice, f"Note {i}")["id"] for i in range(25)]
    page1 = get_notes(client, alice)
    page2 = get_notes(client, alice, before_id=page1[-1]["id"])
    assert len(page1) == 20
    assert [n["id"] for n in page1 + page2] == created[::-1]


def test_page_size_has_a_maximum(client, alice):
    assert client.get("/notes?limit=101", headers=alice).status_code == 422