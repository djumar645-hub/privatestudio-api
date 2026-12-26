from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_and_projects_crud_and_404():
    health_res = client.get("/health")
    assert health_res.status_code == 200

    list_res = client.get("/projects")
    assert list_res.status_code == 200
    assert isinstance(list_res.json(), list)

    create_res = client.post("/projects", json={"name": "PrivateStudio Test"})
    assert create_res.status_code in (200, 201)
    created = create_res.json()
    project_id = created["id"]
    assert created["name"] == "PrivateStudio Test"

    get_res = client.get(f"/projects/{project_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == project_id

    patch_res = client.patch(
        f"/projects/{project_id}",
        json={"name": "PrivateStudio Updated"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "PrivateStudio Updated"

    delete_res = client.delete(f"/projects/{project_id}")
    assert delete_res.status_code in (200, 204)

    missing_res = client.get(f"/projects/{project_id}")
    assert missing_res.status_code == 404
