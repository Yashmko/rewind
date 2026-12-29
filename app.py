"""Private, loopback-only recovery service. Run exactly one process per data directory."""

import json
import os
import threading
import time
from pathlib import Path

from flask import Flask, Response, abort, request, send_file

import agent
import rewind as rw


def make_app(root):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=rw.LIMIT + 5 * rw.MB,
        MAX_FORM_PARTS=16,
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
    )

    @app.before_request
    def guard():
        if request.path.startswith("/api/") and (
            request.headers.get("X-Rewind") != "1"
            or request.headers.get("Sec-Fetch-Site") not in ("same-origin", None)
        ):
            abort(403)

    @app.after_request
    def headers(res):
        res.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            }
        )
        return res

    @app.errorhandler(rw.Invalid)
    def bad(exc):
        return {"error": str(exc)}, 400

    @app.errorhandler(413)
    def large(exc):
        return {"error": "Upload exceeds the configured limit."}, 413

    @app.errorhandler(FileNotFoundError)
    def gone(exc):
        return {"error": "Rehearsal expired or cleared."}, 404

    @app.errorhandler(OSError)
    def io_failure(exc):
        return {"error": "Storage unavailable. Check free space."}, 507

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.post("/api/box")
    def box():
        return agent.provider().list(
            request.form.get("folder", "0"), request.form.get("offset", 0, type=int)
        )

    @app.post("/api/start")
    def start():
        mode = request.form.get("mode")
        token = agent.create(
            root,
            mode,
            request.files.getlist("zip"),
            request.form.getlist("ids"),
            request.form.get("ref") if mode == "box" else request.files.get("ref"),
        )
        return dict(token=token)

    @app.post("/api/<action>")
    def job(action):
        with agent.LOCK:
            folder = agent.jobdir(root, request.headers.get("X-Job", ""))
            if action == "discard":
                agent.discard(folder)
                return {}
            if action == "approve":
                selected = request.get_json()
                rw.check(selected is not None, "No selection")
                agent.launch(folder, selected)
                return {}
            if action == "resume":
                agent.launch(folder)
                return {}
            s = agent.status(folder)
            if action == "status":
                return s
            if action not in ["json", "html", "zip"] or "report" not in s:
                abort(404)
            r = dict(**s["report"], events=s["events"], state=s["state"])
            if action == "zip":
                if "archive_sha256" not in r:
                    abort(403)
                return send_file(
                    folder / "recovery.zip",
                    as_attachment=True,
                    download_name="recovery.zip",
                )
            return Response(
                rw.readable(r) if action == "html" else json.dumps(r, indent=2),
                mimetype="text/html" if action == "html" else "application/json",
                headers={
                    "Content-Disposition": f"attachment; filename=report.{action}"
                },
            )

    return app


def serve():
    import fcntl

    from waitress import serve as run

    os.umask(0o077)
    root = (
        Path(os.getenv("REWIND_HOME", "~/.local/share/rewind")).expanduser().resolve()
    )
    app = make_app(root)
    lock = (root / "service.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def sweep():
        while True:
            agent.expire(root)
            time.sleep(30)

    threading.Thread(target=sweep, daemon=True).start()
    port = int(os.getenv("PORT", "7341"))
    print(f"REWIND · http://127.0.0.1:{port}", flush=True)
    run(
        app,
        host="127.0.0.1",
        port=port,
        max_request_body_size=rw.LIMIT + 6 * rw.MB,
        expose_tracebacks=False,
    )


if __name__ == "__main__":
    serve()
