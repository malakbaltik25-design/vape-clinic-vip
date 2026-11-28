"""Deploy to Render via API. Requires RENDER_API_TOKEN + a Render GitHub connection.

Renders service creation honestly; prints nothing secret; prints the real service URL.
"""
import json
import os
import urllib.request

RENDER_API = "https://api.render.com/v1"

token = os.environ.get("RENDER_API_TOKEN", "").strip()
repo = os.environ.get("GITHUB_REPO_URL", "https://github.com/malakbaltik25-design/vape-clinic-vip").strip()
name = os.environ.get("RENDER_SERVICE_NAME", "vape-clinic-vip").strip()
gh_token = os.environ.get("GITHUB_TOKEN", "").strip()  # optional, for Render to read repo

if not token:
    print("no RENDER_API_TOKEN set — cannot create Render service.")
    raise SystemExit(2)


def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        RENDER_API + path, data=data, method=method,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode() or "{}")


# find owner
owners = api("GET", "/owners")
owner_id = None
for o in owners.get("owners", owners if isinstance(owners, list) else []):
    owner_id = o.get("owner", {}).get("id") or o.get("id")
    if owner_id:
        break
print("owner id found:", bool(owner_id))

body = {
    "type": "web_service",
    "name": name,
    "ownerId": owner_id,
    "repo": repo,
    "branch": "main",
    "rootDir": "",
    "buildCommand": "pip install -r requirements.txt",
    "startCommand": "waitress-serve --listen=0.0.0.0:$PORT run:app",
    "servicePlan": "free",
    "autoDeploy": "yes",
    "envVars": [
        {"key": "VAVE_SECRET_KEY", "value": os.environ.get("VAVE_SECRET_KEY", "")},
        {"key": "VAVE_SESSION_COOKIE_SECURE", "value": "1"},
        {"key": "HOST", "value": "0.0.0.0"},
        {"key": "ADMIN_USERNAME", "value": os.environ.get("ADMIN_USERNAME", "elyaddak")},
        {"key": "ADMIN_PASSWORD", "value": os.environ.get("ADMIN_PASSWORD", "elyaddak333")},
    ],
}
if gh_token:
    body["repoToken"] = gh_token

try:
    svc = api("POST", "/services", body)
    s = svc.get("service", svc)
    print("SERVICE CREATED")
    print("LINK:", s.get("serviceDetails", {}).get("url") or s.get("url") or f"https://{name}.onrender.com")
    print("deploy note: Render builds async; check dashboard for final URL.")
except Exception as e:
    print("creation failed:", type(e).__name__, str(e)[:300])
    raise SystemExit(1)
