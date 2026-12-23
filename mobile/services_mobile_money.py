"""Android-side client for HELA's central M-Pesa API.

The Kivy app never stores Daraja credentials. STK requests are sent to the HELA
backend using the signed-in user's bearer token; Safaricom callbacks are handled
only by the backend.
"""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class MobileMoneyService:
    def __init__(self, database, api_base_url=None, access_token=None, timeout=25):
        self.database = database
        self.api_base_url = (api_base_url or os.getenv("HELA_API_URL", "")).rstrip("/")
        self.access_token = access_token
        self.timeout = timeout

    def configure(self, api_base_url=None, access_token=None):
        if api_base_url:
            self.api_base_url = api_base_url.rstrip("/")
        if access_token:
            self.access_token = access_token

    def _request(self, method, path, payload=None):
        if not self.api_base_url:
            return {"success": False, "error": "HELA API URL is not configured"}
        if not self.access_token:
            return {"success": False, "error": "Sign in before initiating an M-Pesa payment"}
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(
            self.api_base_url + path,
            data=body,
            method=method,
            headers={
                "Authorization": "Bearer " + self.access_token,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
                return {"success": True, "data": data}
        except HTTPError as exc:
            try:
                detail = json.loads(exc.read().decode("utf-8"))
            except Exception:
                detail = {"detail": "HELA API request failed"}
            return {"success": False, "status_code": exc.code, "error": detail}
        except (URLError, TimeoutError, ValueError) as exc:
            return {"success": False, "error": str(exc)}

    def initiate_stk_push(self, account_id, phone_number, amount_minor, idempotency_key):
        return self._request("POST", "/api/payments/mpesa/stk-push", {
            "account_id": account_id,
            "phone_number": phone_number,
            "amount_minor": int(amount_minor),
            "idempotency_key": idempotency_key,
        })

    def get_payment_status(self, payment_id):
        return self._request("GET", "/api/payments/mpesa/" + str(payment_id))

