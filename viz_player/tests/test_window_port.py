import socket

from viz_player.window import http_port


def test_http_port_falls_back_when_busy():
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        taken = busy.getsockname()[1]
        assert http_port(taken) not in (taken, None)
