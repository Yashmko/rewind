"""Read-only Box transport. Obtain the gateway only from Sprites 2 discovery."""

import http.client
import json
import re
import shutil
import subprocess
import time
import urllib.parse

from rewind import BLOCK, LIMIT, MB, Invalid, check, room


def identifier(s):
    check(isinstance(s, str) and re.fullmatch("[0-9]{1,24}", s), "Invalid Box ID")
    return s


def gateway():
    try:
        result = json.loads(
            subprocess.check_output(
                ["sprite-env", "connectors", "find", "box"],
                timeout=6,
                stderr=subprocess.DEVNULL,
            )
        )
        check(
            result.get("match") == "connected",
            "Grant this Sprite access to Box in Fly Connectors, then reconnect.",
        )
        url = result["connector"]["gateway_base_url"].rstrip("/")
        check(
            re.fullmatch(
                r"http://sprite\.internal/v1/gateway/box(?:/[a-zA-Z0-9_-]+)*(?:/2\.0)?",
                url,
            ),
            "Unexpected Box gateway. Check sprite-env connector details.",
        )
        return url if url.endswith("/2.0") else url + "/2.0"
    except (
        OSError,
        subprocess.SubprocessError,
        KeyError,
        AttributeError,
        json.JSONDecodeError,
    ) as e:
        raise Invalid(
            "Box needs a connected Sprites 2 environment. Choose a local ZIP or sample here."
        ) from e


def redirect(url):
    p = urllib.parse.urlsplit(url)
    check(
        p.scheme == "https"
        and re.fullmatch(r"[A-Za-z0-9.-]+\.boxcloud\.com", p.netloc)
        and not p.fragment,
        "Blocked unexpected Box redirect",
    )
    return url


class Box:
    label = "Box"

    def __init__(self):
        self.base = gateway()

    def request(self, url):
        p = urllib.parse.urlsplit(url)
        conn = (
            http.client.HTTPSConnection
            if p.scheme == "https"
            else http.client.HTTPConnection
        )(p.netloc, timeout=10)
        try:
            conn.request("GET", p.path + ("?" + p.query if p.query else ""))
            return conn, conn.getresponse()
        except Exception:
            conn.close()
            raise

    def get(self, path, dest=None, limit=LIMIT, tick=lambda: None):
        for attempt in range(3):
            try:
                url = self.base + path
                for hop in range(2):
                    conn, res = self.request(url)
                    try:
                        if res.status in (401, 403):
                            raise Invalid(
                                "Box access denied. Review connector scopes and Sprite policy."
                            )
                        if res.status in (202, 429, 500, 502, 503, 504):
                            raise TimeoutError()
                        if res.status == 302 and not hop and dest:
                            url = redirect(res.getheader("Location", ""))
                            continue
                        check(
                            res.status == 200,
                            "Box file or folder unavailable. Review the selection and access.",
                        )
                        if not dest:
                            data = res.read(2 * MB + 1)
                            check(len(data) <= 2 * MB, "Box listing too large")
                            return json.loads(data)
                        room(dest.parent, limit)
                        with dest.open("wb") as out:
                            while chunk := res.read(BLOCK):
                                tick()
                                check(
                                    out.tell() + len(chunk) <= limit,
                                    "Box file too large",
                                )
                                out.write(chunk)
                            if res.length:
                                raise TimeoutError()
                        return None
                    finally:
                        conn.close()
            except (OSError, http.client.HTTPException):
                if attempt < 2:
                    time.sleep(0.3 * 2**attempt)
            except (json.JSONDecodeError, UnicodeError) as e:
                raise Invalid("Unexpected Box response") from e
        raise Invalid("Box did not respond after three attempts")

    def list(self, folder="0", offset=0):
        check(0 <= offset <= 9999, "Box listing limit reached")
        obj = self.get(
            f"/folders/{identifier(folder)}/items?limit=100&offset={offset}&fields=id,type,name,size"
        )
        entries = obj["entries"]
        items = [
            {k: x.get(k) for k in ["name", "id", "type", "size"]}
            for x in entries
            if x["type"] == "folder" or x["name"].lower().endswith((".zip", ".json"))
        ]
        return dict(
            items=items, more=offset + 100 < obj["total_count"], label=self.label
        )

    def download(self, key, dest, **kwargs):
        self.get(f"/files/{identifier(key)}/content", dest, **kwargs)


class Local:
    label = "Offline Box adapter"

    def __init__(self, folder):
        self.files = {
            str(i): x
            for i, x in enumerate(sorted(folder.iterdir()), 1)
            if x.suffix in (".json", ".zip")
        }

    def list(self, folder="0", offset=0):
        return dict(
            label=self.label,
            more=False,
            items=[
                dict(name=v.name, id=k, type="file", size=v.stat().st_size)
                for k, v in self.files.items()
            ],
        )

    def download(self, key, dest, **kwargs):
        check(key in self.files, "Offline file missing")
        shutil.copyfile(self.files[key], dest)


if __name__ == "__main__":
    try:
        print(
            "Box listing successful ·",
            len(Box().list()["items"]),
            "supported items on first page",
        )
    except Invalid as exc:
        raise SystemExit(str(exc))
