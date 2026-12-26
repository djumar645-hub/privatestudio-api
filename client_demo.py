import urllib.request
import json

BASE_URL = "http://127.0.0.1:8000"

def req(method, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    request = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=10) as resp:
        body = resp.read().decode("utf-8")
        return resp.status, (json.loads(body) if body else None)

print("Health:", req("GET", "/health"))
print("Liste:", req("GET", "/projects"))

status, created = req("POST", "/projects", {"name": "Client Python Demo"})
print("Créé:", status, created)
project_id = created["id"]

print("Lu:", req("GET", f"/projects/{project_id}"))
print("Modifié:", req("PATCH", f"/projects/{project_id}", {"name": "Client Python Modifié"}))
print("Supprimé:", req("DELETE", f"/projects/{project_id}"))
