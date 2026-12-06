import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

TOTAL_CANDIDATES = 50000
BATCH_SIZE = 2500
TIMEOUT_SEC = 60.0

jobs = []
for job_id, start in enumerate(range(0, TOTAL_CANDIDATES, BATCH_SIZE)):
    end = min(start + BATCH_SIZE, TOTAL_CANDIDATES)
    jobs.append({
        "job_id": job_id,
        "start": start,
        "end": end,
        "status": "pending",     # pending | in_progress | done
        "assigned_at": None,
        "worker_id": None,
    })

found_password = None


def get_next_job(worker_id: str):
    global found_password
    if found_password is not None:
        return {"status": "stop", "password": found_password}

    now = time.time()
    for job in jobs:
        # Réassigner un lot expiré
        if job["status"] == "in_progress" and job["assigned_at"] is not None:
            if now - job["assigned_at"] > TIMEOUT_SEC:
                job["status"] = "pending"
                job["worker_id"] = None
                job["assigned_at"] = None

        if job["status"] == "pending":
            job["status"] = "in_progress"
            job["worker_id"] = worker_id
            job["assigned_at"] = now
            return {
                "status": "ok",
                "job_id": job["job_id"],
                "start": job["start"],
                "end": job["end"],
            }

    return {"status": "empty"}


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/job":
            worker_id = self.headers.get("X-Worker-Id", "unknown")
            payload = get_next_job(worker_id)
            self._send_json(200, payload)
        elif parsed.path == "/status":
            done_count = sum(1 for j in jobs if j["status"] == "done")
            self._send_json(200, {
                "total_jobs": len(jobs),
                "done_jobs": done_count,
                "found_password": found_password,
            })
        else:
            self._send_json(404, {"error": "not_found"})

    def do_POST(self):
        global found_password
        parsed = urlparse(self.path)
        if parsed.path != "/result":
            self._send_json(404, {"error": "not_found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        job_id = body.get("job_id")
        found = bool(body.get("found", False))
        password = body.get("password")

        if isinstance(job_id, int) and 0 <= job_id < len(jobs):
            jobs[job_id]["status"] = "done"

        if found and password:
            found_password = password
            print(f"\n[TROUVÉ] Mot de passe sur job_id={job_id} : {password}\n")

        self._send_json(200, {"ack": True, "stop": found_password is not None})

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8000), Handler)
    print("Serveur coordinateur démarré sur http://0.0.0.0:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du serveur.")
