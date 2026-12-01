import os
import sys
import threading
from http.server import ThreadingHTTPServer

_server = None
_server_thread = None
_lock = threading.Lock()

def start_server(data_dir, static_dir):
    global _server, _server_thread

    with _lock:
        if _server_thread is not None and _server_thread.is_alive():
            return "already_running"

        os.makedirs(data_dir, exist_ok=True)
        if not os.path.isdir(static_dir):
            raise FileNotFoundError("SHIVAM static directory missing")

        code_dir = os.path.dirname(os.path.abspath(__file__))
        os.environ["SHIVAM_DATA_DIR"] = data_dir
        os.environ["SHIVAM_STATIC_DIR"] = static_dir

        if code_dir not in sys.path:
            sys.path.insert(0, code_dir)

        import api_server

        _server = ThreadingHTTPServer(
            (api_server.HOST, api_server.PORT),
            api_server.JarvisAPI
        )
        _server.daemon_threads = True

        _server_thread = threading.Thread(
            target=_server.serve_forever,
            name="SHIVAM-API",
            daemon=True
        )
        _server_thread.start()
        return "started"

def stop_server():
    global _server, _server_thread
    with _lock:
        if _server is not None:
            _server.shutdown()
            _server.server_close()
            _server = None
            _server_thread = None
            return "stopped"
    return "not_running"
