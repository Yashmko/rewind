# Dependency inventory

Rewind code, original SVG illustration and synthetic fixtures are under the repository MIT license. No third-party media, remote fonts or analytics. Dependencies are installed separately. Refer to each distribution for complete notices, including native wheel components.

| Use | Components | License |
| --- | --- | --- |
| Runtime | CPython 3.11+ | PSF |
| HTTP | Flask 3.1.3, Werkzeug 3.1.9, Click 8.5.1, Jinja2 3.1.6, MarkupSafe 3.0.4, ItsDangerous 2.2.0 | BSD-3-Clause |
| Signals | Blinker 1.9.0 | MIT |
| WSGI | Waitress 3.0.2 | ZPL-2.1 |
| Images | Pillow 13.0.0 | MIT-CMU |
| Development | Ruff, mypy, mypy_extensions, ast_serialize, librt, Prettier | MIT |
| Development | typing_extensions, greenlet, pathspec | PSF-2.0, MIT/PSF, MPL-2.0 respectively |
| Browser checks | Playwright, Chromium | Apache-2.0, BSD-style plus component notices |
| External tools | Node.js, GNU Make, FFmpeg, optional ExifTool | MIT plus components, GPL, LGPL/GPL by build, Artistic/GPL respectively |

See requirements.txt and requirements-dev.txt for pinned Python versions. CLI tools and external services such as Fly.io and Box are subject to their own licenses and terms.
