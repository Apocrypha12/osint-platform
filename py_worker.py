"""Answers the app's requests over stdin/stdout, one JSON object a line, until stdin closes."""
import importlib
import inspect
import json
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor

from db import connect


def answer(request: dict, db_path: str) -> dict:
    conn = None
    try:
        function = getattr(importlib.import_module(request["module"]), request["name"])
        payload = dict(request["payload"])
        if "db" in inspect.signature(function).parameters:
            conn = payload["db"] = connect(db_path)
        return {"id": request["id"], "result": function(**payload)}
    except ValueError as error:
        return {"id": request["id"], "error": str(error)}
    except Exception as error:
        traceback.print_exc()
        return {"id": request["id"], "error": f"{type(error).__name__}: {error}"}
    finally:
        if conn:
            conn.close()


def main(db_path: str) -> None:
    replies, sys.stdout = sys.stdout, sys.stderr  # prints must not mix with the replies
    lock = threading.Lock()

    def handle(line: str) -> None:
        text = json.dumps(answer(json.loads(line), db_path), default=str)
        with lock:
            replies.write(text + "\n")
            replies.flush()

    with ThreadPoolExecutor(max_workers=8) as pool:
        for line in sys.stdin:
            pool.submit(handle, line)


if __name__ == "__main__":
    main(sys.argv[1])
