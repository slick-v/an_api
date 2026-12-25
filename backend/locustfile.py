import random
import uuid


from locust import HttpUser, between, task
from locust.exception import StopUser

class NotesUser(HttpUser):
    host = "http://127.0.0.1:8000"
    wait_time = between(1, 3)  # a real person pauses between clicks


    def on_start(self):
        """Runs once per fake user: register, then log in."""
        self.note_ids = []
        email = f"load-{uuid.uuid4().hex}@example.com"
        password = "load-test-123"
        self.client.post("/register", json={"email": email, "password": password})
        res = self.client.post("/login", data={"username": email, "password": password})
        if not res.ok:
            raise StopUser()  # shown as a failure in the report
        token = res.json()["access_token"]
        self.client.headers["Authorization"] = f"Bearer {token}"

    # The number is how often it happens: reading is the most common action
    @task(6)
    def list_notes(self):
        self.client.get("/notes")

    @task(3)
    def create_note(self):
        res = self.client.post("/notes", json={"title": "Load test", "content": "x" * 500})
        if res.ok:
            self.note_ids.append(res.json()["id"])

    @task(2)
    def edit_note(self):
        if self.note_ids:
            note_id = random.choice(self.note_ids)
            self.client.put(f"/notes/{note_id}", json={"title": "Edited", "content": "y" * 500},
                            name="/notes/[id]")

    @task(1)
    def delete_note(self):
        if self.note_ids:
            self.client.delete(f"/notes/{self.note_ids.pop()}", name="/notes/[id]")