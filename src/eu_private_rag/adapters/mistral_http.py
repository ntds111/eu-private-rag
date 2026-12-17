"""Shared Mistral HTTP call: retry overload/5xx with backoff, surface 429 clearly. Never logs keys or payloads."""

import time

import httpx


class ModelUnavailable(RuntimeError):
    pass


class QuotaExceeded(RuntimeError):
    pass


def post_with_retry(client: httpx.Client, path: str, payload: dict, attempts: int = 3) -> dict:
    for attempt in range(attempts):
        try:
            resp = client.post(path, json=payload)
        except httpx.HTTPError as exc:
            if attempt == attempts - 1:
                raise ModelUnavailable(f"Mistral API unreachable: {type(exc).__name__}") from None
            time.sleep(2 ** attempt)
            continue
        if resp.status_code == 429:
            raise QuotaExceeded("Mistral rate limit or spend cap reached (429). Raise the limit in console.mistral.ai.")
        if resp.status_code == 402:
            raise ModelUnavailable("Mistral account has no active plan or credits (402). Activate a plan in console.mistral.ai.")
        if resp.status_code in (401, 403):
            raise ModelUnavailable(f"Mistral rejected the API key ({resp.status_code}). Check MISTRAL_API_KEY in .env.")
        if resp.status_code >= 500:
            if attempt == attempts - 1:
                raise ModelUnavailable(f"Mistral API overloaded ({resp.status_code}).")
            time.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        return resp.json()
    raise ModelUnavailable("Mistral API failed")
