"""Verify the live GTI Performance API using isolated test accounts."""

import argparse
import json
import secrets
import uuid
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler


class Acceptance:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.passed = 0
        self.opener = build_opener(ProxyHandler({}))

    def check(self, condition, description):
        if not condition:
            raise SystemExit(f"FAIL: {description}")

        self.passed += 1
        print(f"PASS: {description}")

    def request(self, method, path, expected, payload=None, token=None):
        headers = {"Accept": "application/json"}
        data = None

        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        if token is not None:
            headers["Authorization"] = f"Bearer {token}"

        request = Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )

        try:
            response = self.opener.open(request, timeout=15)
        except HTTPError as error:
            response = error

        with response:
            status = response.status
            content_type = response.headers.get_content_type()
            body = response.read()

        self.check(
            status == expected,
            f"{method} {path}: HTTP {status}, expected {expected}",
        )

        if not body:
            return None

        self.check(
            content_type == "application/json",
            f"{method} {path}: JSON response",
        )

        return json.loads(body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
    )
    args = parser.parse_args()

    url = urlsplit(args.base_url)

    if url.scheme != "http" or url.hostname not in (
        "127.0.0.1",
        "localhost",
        "::1",
    ):
        parser.error("Use a local HTTP acceptance environment.")

    test = Acceptance(args.base_url)

    print("=== GTI PERFORMANCE LIVE ACCEPTANCE ===")

    health = test.request("GET", "/health", 200)

    test.check(
        health == {"status": "ok"},
        "Health response contract",
    )

    run_id = uuid.uuid4().hex
    password = secrets.token_urlsafe(24)

    account_a = {
        "email": f"owner-{run_id}@example.com",
        "password": password,
    }

    account_b = {
        "email": f"other-{run_id}@example.com",
        "password": password,
    }

    user_a = test.request("POST", "/users", 201, account_a)
    user_b = test.request("POST", "/users", 201, account_b)

    test.check(
        user_a["id"] != user_b["id"],
        "Two independent user accounts created",
    )

    token_a = test.request(
        "POST", "/users/login", 200, account_a
    )["access_token"]

    token_b = test.request(
        "POST", "/users/login", 200, account_b
    )["access_token"]

    test.check(
        bool(token_a) and bool(token_b) and token_a != token_b,
        "Independent authentication tokens issued",
    )

    build = {
        "build_name": "MK3 VR6 Acceptance",
        "model_year": 1996,
        "engine_code": "AAA",
        "displacement_liters": 2.8,
        "aspiration": "Naturally aspirated",
        "horsepower": 174,
        "torque_lb_ft": 173,
    }

    test.request("POST", "/performance-builds", 401, build)

    created = test.request(
        "POST", "/performance-builds", 201, build, token_a
    )

    test.check(
        created["user_id"] == user_a["id"],
        "Ownership assigned to authenticated creator",
    )

    path = f"/performance-builds/{created['id']}"

    retrieved = test.request(
        "GET", path, 200, token=token_a
    )

    test.check(
        retrieved == created,
        "Owner retrieved the same stored record",
    )

    test.check(
        all(retrieved[key] == value for key, value in build.items()),
        "Stored performance data matches submitted data",
    )

    denied = test.request(
        "GET", path, 404, token=token_b
    )

    test.check(
        denied == {
            "code": "build_not_found",
            "message": "Performance build not found.",
        },
        "Second user denied access to existing record",
    )

    collection_a = test.request(
        "GET", "/performance-builds", 200, token=token_a
    )

    collection_b = test.request(
        "GET", "/performance-builds", 200, token=token_b
    )

    test.check(
        any(
            item["id"] == created["id"]
            for item in collection_a["performance_builds"]
        ),
        "Owner collection contains created record",
    )

    test.check(
        collection_b["performance_builds"] == [],
        "Second user collection does not expose owner's records",
    )

    test.request("GET", path, 401)

    spoofed = dict(build, user_id=user_b["id"])

    test.request(
        "POST", "/performance-builds", 400, spoofed, token_a
    )

    print(f"=== ACCEPTANCE COMPLETE: {test.passed} CHECKS PASSED ===")


if __name__ == "__main__":
    main()
