from app import create_app
from app.database import list_tasks


def test_home_page_returns_200(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Student Task Manager" in response.data
    assert b"No tasks yet" in response.data


def test_create_task_and_appears_on_dashboard(client):
    response = client.post(
        "/tasks",
        data={"title": "Review Jenkinsfile stages"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Task added successfully." in response.data
    assert b"Review Jenkinsfile stages" in response.data
    assert b"Pending" in response.data


def test_empty_task_titles_are_rejected(client):
    for invalid_title in ("", "   ", "\t\n"):
        response = client.post("/tasks", data={"title": invalid_title})
        assert response.status_code == 400
        assert b"Task title cannot be empty" in response.data

    dashboard = client.get("/")
    assert b"No tasks yet" in dashboard.data


def test_toggle_task_complete_and_pending(client, app):
    client.post("/tasks", data={"title": "Build Docker image"})

    with app.app_context():
        tasks = list_tasks()
        assert len(tasks) == 1
        task_id = tasks[0]["id"]
        assert tasks[0]["completed"] == 0

    complete_resp = client.post(f"/tasks/{task_id}/toggle", follow_redirects=True)
    assert complete_resp.status_code == 200
    assert b"Task marked as completed." in complete_resp.data

    with app.app_context():
        assert list_tasks()[0]["completed"] == 1

    pending_resp = client.post(f"/tasks/{task_id}/toggle", follow_redirects=True)
    assert pending_resp.status_code == 200
    assert b"Task marked as pending." in pending_resp.data

    with app.app_context():
        assert list_tasks()[0]["completed"] == 0


def test_delete_task(client, app):
    client.post("/tasks", data={"title": "Temporary task"})

    with app.app_context():
        task_id = list_tasks()[0]["id"]

    delete_resp = client.post(f"/tasks/{task_id}/delete", follow_redirects=True)
    assert delete_resp.status_code == 200
    assert b"Task deleted." in delete_resp.data
    assert b"Temporary task" not in delete_resp.data
    assert b"No tasks yet" in delete_resp.data


def test_missing_task_id_returns_404(client):
    toggle_resp = client.post("/tasks/9999/toggle")
    assert toggle_resp.status_code == 404
    assert b"was not found" in toggle_resp.data

    delete_resp = client.post("/tasks/9999/delete")
    assert delete_resp.status_code == 404
    assert b"was not found" in delete_resp.data


def test_health_endpoint_returns_healthy_json(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "healthy"
    assert payload["database"] == "connected"


def test_tasks_persist_across_app_restarts(db_path):
    first_app = create_app({"TESTING": True, "DATABASE_PATH": db_path})
    first_client = first_app.test_client()
    first_client.post("/tasks", data={"title": "Persistent task"})

    restarted_app = create_app({"TESTING": True, "DATABASE_PATH": db_path})
    restarted_client = restarted_app.test_client()
    dashboard = restarted_client.get("/")
    assert dashboard.status_code == 200
    assert b"Persistent task" in dashboard.data
