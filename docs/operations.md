# Operations

Use Python 3.11 or later with the venv module, pip, a writable home and a modern browser. Tested on Linux. From the project directory run `sh scripts/install.sh`, then `.venv/bin/python app.py`. Stop with Ctrl+C. Export variables from [.env.example](../.env.example) in your shell before starting. No credentials belong there.

| Symptom | Action |
| --- | --- |
| No pip in venv | Install the distribution's python3-venv package and rerun the installer. |
| Port in use | Use `PORT=7342 .venv/bin/python app.py` and visit that port. The remembered job is tied to browser origin. |
| Service lock unavailable | Stop the previous instance or choose another private REWIND_HOME. |
| No matches or rejected ZIP | Read snapshot evidence. Use a normal, unencrypted ZIP and trusted inventory from the intended date. Try an earlier backup. |
| Upload too large or insufficient space | Split into smaller inventories and ZIP sets, free disk space or clear old rehearsals. Check archive and reference limits before raising them. |
| Cleared or expired | Re-run from the unchanged inputs. Use the same browser profile and origin to resume unexpired jobs. |
| Box access denied | Check [Sprite setup](sprite.md), folder access, connector scope and Sprite policy. No local credential fallback is supported. |
| A media check fails | Preserve the verified bytes. Use a trusted format-specific application to assess playback or import. |
| Browser tests cannot launch | Install Chromium or run `.venv/bin/playwright install chromium` with required Linux system libraries. |

For a crash rehearsal with no manual timing, run `.venv/bin/python -m unittest tests.test_crash -v`. A child process exits immediately after the first durable checkpoint. The test resumes with the existing job and verifies both snapshot counts.
