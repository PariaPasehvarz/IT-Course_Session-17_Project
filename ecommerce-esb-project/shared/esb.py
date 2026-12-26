"""HTTP helper for calls that go through Apache Synapse."""

import httpx

from shared.config import ESB_BASE_URL


def esb_request(method: str, path: str, *, json_body: dict | None = None) -> dict:
    """Call a path on the ESB and return the JSON body.

    Raises RuntimeError with the backend's detail when the status is not 2xx.
    The status code is stored on the exception as `status_code` so callers can
    turn it back into an HTTP response.
    """
    response = httpx.request(
        method,
        f"{ESB_BASE_URL}{path}",
        json=json_body,
        timeout=20.0,
    )
    if response.status_code >= 400:
        detail: object = response.text
        try:
            payload = response.json()
            detail = payload.get("detail", payload)
        except Exception:
            pass
        error = RuntimeError(f"{method} {path} -> {response.status_code}: {detail}")
        error.status_code = response.status_code  # type: ignore[attr-defined]
        raise error
    if not response.content:
        return {}
    return response.json()
