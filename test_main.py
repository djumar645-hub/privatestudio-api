from pathlib import Path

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


def test_create_and_list_clips_and_validation():
    # 1. Créer un projet
    project_res = client.post("/projects", json={"name": "Clip Test Project"})
    assert project_res.status_code == 201
    project_id = project_res.json()["id"]

    # 2. Créer un clip valide
    clip_payload = {
        "title": "Intro cut",
        "source_url": "https://example.com/video.mp4",
        "start_sec": 0,
        "end_sec": 15,
    }
    create_res = client.post(f"/projects/{project_id}/clips", json=clip_payload)
    assert create_res.status_code == 201
    clip_data = create_res.json()
    assert clip_data["project_id"] == project_id
    assert clip_data["status"] == "queued"

    # 3. Lister les clips du projet
    list_res = client.get(f"/projects/{project_id}/clips")
    assert list_res.status_code == 200
    clips = list_res.json()
    assert len(clips) >= 1
    assert any(c["id"] == clip_data["id"] for c in clips)

    # 4. Vérifier la validation end_sec <= start_sec (422)
    bad_res = client.post(
        f"/projects/{project_id}/clips",
        json={"title": "Bad cut", "start_sec": 20, "end_sec": 10},
    )
    assert bad_res.status_code == 422

    # 5. Vérifier le 404 si le projet n'existe pas
    missing_res = client.get("/projects/999999/clips")
    assert missing_res.status_code == 404

    # 5b. Supprimer le clip et vérifier le 404 ensuite
    clip_id = clip_data["id"]
    del_clip_res = client.delete(f"/clips/{clip_id}")
    assert del_clip_res.status_code == 204
    assert client.delete(f"/clips/{clip_id}").status_code == 404

    # 6. Nettoyage du projet de test
    delete_res = client.delete(f"/projects/{project_id}")
    assert delete_res.status_code == 204


def test_render_clip_success(monkeypatch, tmp_path):
    project_id = client.post("/projects", json={"name": "Render Proj"}).json()["id"]
    clip_id = client.post(
        f"/projects/{project_id}/clips",
        json={
            "title": "Cut 1",
            "source_url": str(tmp_path / "input.mp4"),
            "start_sec": 0.0,
            "end_sec": 5.0,
        },
    ).json()["id"]

    def fake_cut_clip(input_path: str, output_path: str, start_sec: float, end_sec: float):
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"fake-mp4")
        return out

    monkeypatch.setattr("main.cut_clip", fake_cut_clip)
    monkeypatch.chdir(tmp_path)

    res = client.post(f"/clips/{clip_id}/render")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "done"
    assert data["output_path"] is not None

    client.delete(f"/clips/{clip_id}")
    client.delete(f"/projects/{project_id}")


def test_render_clip_failure_sets_failed_status(monkeypatch, tmp_path):
    project_id = client.post("/projects", json={"name": "Fail Proj"}).json()["id"]
    clip_id = client.post(
        f"/projects/{project_id}/clips",
        json={
            "title": "Broken Cut",
            "source_url": str(tmp_path / "missing.mp4"),
            "start_sec": 0.0,
            "end_sec": 5.0,
        },
    ).json()["id"]

    def failing_cut_clip(*args, **kwargs):
        raise RuntimeError("ffmpeg boom")

    monkeypatch.setattr("main.cut_clip", failing_cut_clip)

    res = client.post(f"/clips/{clip_id}/render")
    assert res.status_code == 500

    clips = client.get(f"/projects/{project_id}/clips").json()
    assert clips[0]["status"] == "failed"

    client.delete(f"/clips/{clip_id}")
    client.delete(f"/projects/{project_id}")


def test_render_clip_not_found():
    res = client.post("/clips/999999/render")
    assert res.status_code == 404    