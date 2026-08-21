import json
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from normalize import (
    normalize_name,
    normalize_email,
    normalize_phone,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "consultbae.db"

HOST = "127.0.0.1"
PORT = 8000


def find_duplicate(name, email, phone):
    normalized_name = normalize_name(name)
    normalized_email = normalize_email(email)
    normalized_phone = normalize_phone(phone)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        # Strongest evidence: exact normalized email
        if normalized_email:
            row = connection.execute(
                """
                SELECT
                    id,
                    name,
                    email,
                    phone,
                    city
                FROM people
                WHERE normalized_email = ?
                LIMIT 1
                """,
                (normalized_email,),
            ).fetchone()

            if row:
                return {
                    "duplicate": True,
                    "matched_by": "exact_email",
                    "confidence": "confirmed",
                    "person": dict(row),
                }

        # Second strongest evidence: exact normalized phone
        if normalized_phone:
            row = connection.execute(
                """
                SELECT
                    id,
                    name,
                    email,
                    phone,
                    city
                FROM people
                WHERE normalized_phone = ?
                LIMIT 1
                """,
                (normalized_phone,),
            ).fetchone()

            if row:
                return {
                    "duplicate": True,
                    "matched_by": "exact_phone",
                    "confidence": "confirmed",
                    "person": dict(row),
                }

        # We deliberately do NOT auto-declare a duplicate from name alone.
        return {
            "duplicate": False,
            "matched_by": None,
            "confidence": "none",
            "input": {
                "name": name,
                "normalized_name": normalized_name,
                "email": email,
                "normalized_email": normalized_email,
                "phone": phone,
                "normalized_phone": normalized_phone,
            },
        }

    finally:
        connection.close()


class DuplicateCheckHandler(BaseHTTPRequestHandler):

    def send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status_code)
        self.send_header(
            "Content-Type",
            "application/json",
        )
        self.send_header(
            "Content-Length",
            str(len(body)),
        )
        self.end_headers()

        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/check-duplicate":
            self.send_json(
                404,
                {"error": "Not found"},
            )
            return

        try:
            content_length = int(
                self.headers.get(
                    "Content-Length",
                    "0",
                )
            )

            raw_body = self.rfile.read(content_length)

            data = json.loads(
                raw_body.decode("utf-8")
            )

            name = data.get("name", "")
            email = data.get("email", "")
            phone = data.get("phone", "")

            result = find_duplicate(
                name,
                email,
                phone,
            )

            self.send_json(
                200,
                result,
            )

        except Exception as error:
            self.send_json(
                500,
                {
                    "error": str(error),
                },
            )

    def log_message(self, format, *args):
        return


def main():
    server = HTTPServer(
        (HOST, PORT),
        DuplicateCheckHandler,
    )

    print(
        f"Duplicate API running at "
        f"http://{HOST}:{PORT}"
    )

    print(
        "Endpoint: POST /check-duplicate"
    )

    server.serve_forever()


if __name__ == "__main__":
    main()