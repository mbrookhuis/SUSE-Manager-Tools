import datetime
import requests


class MLMAPIError(Exception):
    """Raised when an MLM HTTP API call fails or returns an error payload."""

    def __init__(self, message, status_code=None, response_text=None):
        super(MLMAPIError, self).__init__(message)
        self.status_code = status_code
        self.response_text = response_text


def format_iso_offset(dt=None):
    if dt is None:
        dt = datetime.datetime.now().astimezone()
    elif dt.tzinfo is None:
        dt = dt.astimezone()

    base = dt.strftime("%Y-%m-%dT%H:%M:%S")
    offset = dt.strftime("%z")  # e.g. "+0100"
    return "%s%s:%s" % (base, offset[:3], offset[3:]) if offset else base


class MLMHttpClient:
    def __init__(self, base_url, verify_ssl=True, timeout=30):
        self.base_url = base_url.rstrip("/")
        self.api_url = "%s/rhn/manager/api" % self.base_url
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.session.verify = bool(verify_ssl)
        self.authenticated = False

    def login(self, username, password):
        url = "%s/auth/login" % self.api_url
        try:
            resp = self.session.post(
                url,
                json={"login": username, "password": password},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.exceptions.SSLError as exc:
            raise MLMAPIError("SSL verification failed during login: %s" % exc)
        except requests.exceptions.RequestException as exc:
            raise MLMAPIError("Network error during login: %s" % exc)
        except ValueError as exc:
            raise MLMAPIError("Invalid JSON in login response: %s" % exc)

        if isinstance(data, dict) and data.get("success") is False:
            raise MLMAPIError("Login rejected by server: %s" % data)

        self.authenticated = bool(
            (isinstance(data, dict) and data.get("success") is True)
            or self.session.cookies
        )
        if not self.authenticated:
            raise MLMAPIError("Login did not establish a session: %s" % data)

        return self.authenticated

    def call(self, method_path, payload=None, http_method="POST"):
        if not self.authenticated:
            raise RuntimeError("Call login() before calling API endpoints.")

        url = "%s/%s" % (self.api_url, method_path.lstrip("/"))
        method = http_method.upper()

        try:
            if method == "GET":
                resp = self.session.get(
                    url,
                    params=payload or {},
                    timeout=self.timeout,
                )
            elif method == "POST":
                resp = self.session.post(
                    url,
                    json=payload or {},
                    timeout=self.timeout,
                )
            else:
                raise ValueError("Unsupported HTTP method: %s" % http_method)

            if not resp.ok:
                raise MLMAPIError(
                    "HTTP %s on %s: %s" % (resp.status_code, url, resp.text),
                    status_code=resp.status_code,
                    response_text=resp.text,
                    )

            data = resp.json()
        except MLMAPIError:
            raise
        except requests.exceptions.RequestException as exc:
            raise MLMAPIError("Request failed for %s: %s" % (url, exc))
        except ValueError as exc:
            raise MLMAPIError("Invalid JSON response from %s: %s" % (url, exc))

        return data

    def get_system_id(self, name):
        """Resolve system IDs by system name using HTTP GET."""
        return self.call("system/getId", payload={"name": name}, http_method="GET")

    def schedule_script_run(
            self,
            server_ids,
            username,
            group,
            timeout,
            script_contents,
            earliest_occurrence=None,
    ):
        payload = {
            "serverIds": [int(sid) for sid in server_ids],
            "username": username,
            "group": group,
            "timeout": int(timeout),
            "script_contents": script_contents,
            "earliestOccurrence": format_iso_offset(earliest_occurrence),
        }
        return self.call("system/scheduleScriptRun", payload=payload, http_method="POST")

    def logout(self):
        if self.authenticated:
            try:
                self.session.post(
                    "%s/auth/logout" % self.api_url,
                    json={},
                    timeout=self.timeout,
                    )
            except requests.exceptions.RequestException as exc:
                print("Warning: logout request failed: %s" % exc)
            finally:
                self.authenticated = False


def extract_system_ids(sys_info):
    if isinstance(sys_info, list):
        ids = []
        for item in sys_info:
            if isinstance(item, dict) and "id" in item:
                ids.append(int(item["id"]))
            elif isinstance(item, (int, str)):
                ids.append(int(item))
        if ids:
            return ids
    elif isinstance(sys_info, dict) and "id" in sys_info:
        return [int(sys_info["id"])]

    raise MLMAPIError("Could not extract system IDs from getId response: %r" % (sys_info,))


if __name__ == "__main__":
    MLM_URL = "https://suma50sl.mb.int"
    USERNAME = "admin"
    PASSWORD = "your-password"
    TARGET_SYSTEM_NAME = "client1.mb.int"

    script = """#!/bin/bash
hostname
date
"""

    client = MLMHttpClient(MLM_URL, verify_ssl=False, timeout=30)

    try:
        client.login(USERNAME, PASSWORD)
        sys_info = client.get_system_id(TARGET_SYSTEM_NAME)
        print("system/getId result:", sys_info)

        server_ids = extract_system_ids(sys_info)
        print("Target server IDs:", server_ids)

        result = client.schedule_script_run(
            server_ids=server_ids,
            username="root",
            group="root",
            timeout=600,
            script_contents=script,
            earliest_occurrence=datetime.datetime.now().astimezone(),
        )
        print("system/scheduleScriptRun result:", result)

    except MLMAPIError as exc:
        print("MLM API error:", exc)
        if exc.response_text:
            print("Server response body:", exc.response_text)
    except Exception as exc:
        print("Unexpected error:", exc)
    finally:
        client.logout()