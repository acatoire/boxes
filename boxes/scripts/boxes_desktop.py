# Copyright (C) 2013-2016 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""Local launcher: runs the web interface on this computer and opens the browser.

Entry point of the Windows executable (see scripts/windows/). Unlike
boxesserver, it listens on 127.0.0.1 only, serves requests in threads and
does not restart itself when a source file changes.
"""

from __future__ import annotations

import argparse
import socketserver
import threading
import webbrowser
from wsgiref.simple_server import WSGIServer, make_server

from boxes.scripts.boxesserver import BServer


class ThreadingWSGIServer(socketserver.ThreadingMixIn, WSGIServer):
    daemon_threads = True


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Boxes.py on this computer")
    parser.add_argument("--port", type=int, default=0, help="port to listen on (default: any free port)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the web browser")
    args = parser.parse_args(argv)

    httpd = make_server("127.0.0.1", args.port, BServer().serve, server_class=ThreadingWSGIServer)
    url = f"http://127.0.0.1:{httpd.server_port}/"
    print(f"Boxes.py is running on {url}")
    print("Close this window or press Ctrl+C to stop it.")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
