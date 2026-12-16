"""Run HamsterNest locally: python app.py"""

import os
import socket

import config
from game import create_app

app = create_app()


def _port_is_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((config.HOST, port))
            return True
        except OSError:
            return False


def main():
    candidates = []
    requested = os.environ.get("PORT", "")
    if requested.isdigit() and int(requested) not in candidates:
        candidates.append(int(requested))
    for port in config.PORT_CANDIDATES:
        if port not in candidates:
            candidates.append(port)

    for port in candidates:
        if not _port_is_free(port):
            print("Port %d is busy. Trying the next port..." % port)
            continue
        print("HamsterNest is running at http://%s:%d" % (config.HOST, port))
        app.run(host=config.HOST, port=port, debug=False)
        return
    raise SystemExit("No free port found. Set the PORT environment variable to a free port.")


if __name__ == "__main__":
    main()
