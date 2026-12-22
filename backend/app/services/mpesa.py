"""Safaricom Daraja STK Push and status verification service."""
import base64
from datetime import datetime
from zoneinfo import ZoneInfo
import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.models.account import Account
from app.models.mpesa_payment import MpesaPayment
from app.models.user import User
from app.services.audit import record_audit
from app.services.ledger import post_deposit


def normalize_ke_phone(value: str) -> str:
    digits = "".join(ch for ch in value.strip() if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif digits.startswith("7") or digits.startswith("1"):
        if len(digits) == 9:
            digits = "254" + digits
    if len(digits) != 12 or not digits.startswith("254"):
        raise HTTPException(status_code=422, detail="Enter a valid Kenyan mobile number, e.g. 0712345678")
    if digits[3] not in ("7", "1"):
        raise HTTPException(status_code=422, detail="M-Pesa phone number must be a Kenyan Safaricom mobile line")
    return digits


def _configuration() -> tuple[str, str, str, str, str]:
    if settings.mpesa_environment not in ("sandbox", "production"):
        raise HTTPException(status_code=503, detail="MPESA_ENV must be sandbox or production")
    required = [settings.mpesa_consumer_key, settings.mpesa_consumer_secret, settings.mpesa_shortcode, settings.mpesa_passkey, settings.mpesa_callback_url]
    if not all(required):
        raise HTTPException(status_code=503, detail="M-Pesa Daraja credentials and callback URL are not configured")
    base = "https://sandbox.safaricom.co.ke" if settings.mpesa_environment == "sandbox" else "https://api.safaricom.co.ke"
    return base, settings.mpesa_consumer_key, settings.mpesa_consumer_secret, settings.mpesa_shortcode, settings.mpesa_passkey


def _access_token(client: httpx.Client, base: str, key: str, secret: str) -> str:
    try:
        response = client.get(f"{base}/oauth/v1/generate", params={"grant_type": "client_credentials"}, auth=(key, secret))
        response.raise_for_status()
        token = response.json().get("access_token")
        if not token:
            raise HTTPException(status_code=502, detail="Safaricom did not return an access token")
        return token
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Unable to authenticate with Safaricom Daraja") from exc


def _timestamp_and_password(shortcode: str, passkey: str) -> tuple[str, str]:
    timestamp = datetime.now(ZoneInfo("Africa/Nairobi")).strftime("%Y%m%d%H%M%S")
    raw = f"{shortcode}{passkey}{timestamp}".encode("utf-8")
    return timestamp, base64.b64encode(raw).decode("utf-8")


def initiate_stk(db, actor: User, account: Account, phone: str, amount_minor: int, idempotency_key: str) -> MpesaPayment:
    if amount_minor % 100 != 0:
        raise HTTPException(status_code=422, detail="M-Pesa STK amounts must be whole Kenyan shillings")
    if account.status != "active" or account.account_type != "savings" or account.currency != "KES":
        raise HTTPException(status_code=409, detail="M-Pesa deposits require an active KES savings account")
    phone = normalize_ke_phone(phone)
    existing = db.scalar(select(MpesaPayment).where(MpesaPayment.idempotency_key == idempotency_key))
    if existing:
        if existing.account_id != account.id or existing.amount_minor != amount_minor or existing.phone_number != phone:
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different M-Pesa request")
        return existing
    base, key, secret, shortcode, passkey = _configuration()
    with httpx.Client(timeout=25.0) as auth_client:
        token = _access_token(auth_client, base, key, secret)
    payment = MpesaPayment(account_id=account.id, created_by=actor.id, amount_minor=amount_minor, phone_number=phone, idempotency_key=idempotency_key, status="initiating")
    db.add(payment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        duplicate = db.scalar(select(MpesaPayment).where(MpesaPayment.idempotency_key == idempotency_key))
        if duplicate:
            return duplicate
        raise
    db.refresh(payment)
    timestamp, password = _timestamp_and_password(shortcode, passkey)
    body = {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": settings.mpesa_transaction_type,
            "Amount": amount_minor // 100,
            "PartyA": phone,
            "PartyB": shortcode,
            "PhoneNumber": phone,
            "CallBackURL": settings.mpesa_callback_url,
            "AccountReference": account.account_no,
            "TransactionDesc": "HELA SACCO deposit",
        }
    try:
        with httpx.Client(timeout=25.0) as client:
            response = client.post(f"{base}/mpesa/stkpush/v1/processrequest", json=body, headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        payment.status = "failed"
        payment.result_description = "Unable to submit STK request to Safaricom"
        db.commit()
        raise HTTPException(status_code=502, detail=payment.result_description) from exc
    if str(result.get("ResponseCode")) != "0" or not result.get("CheckoutRequestID"):
        payment.status = "failed"
        payment.result_code = str(result.get("ResponseCode", "unknown"))
        payment.result_description = str(result.get("ResponseDescription") or result.get("errorMessage") or "STK request was rejected")[:500]
    else:
        payment.status = "pending"
        payment.merchant_request_id = result.get("MerchantRequestID")
        payment.checkout_request_id = result.get("CheckoutRequestID")
        payment.result_description = result.get("CustomerMessage") or "STK push sent. Awaiting customer confirmation."
    record_audit(db, actor.id, "mpesa.stk_initiated", "mpesa_payment", payment.id, {"account_id": account.id, "amount_minor": amount_minor, "status": payment.status})
    db.commit()
    db.refresh(payment)
    return payment


def query_stk_status(checkout_request_id: str) -> dict:
    base, key, secret, shortcode, passkey = _configuration()
    timestamp, password = _timestamp_and_password(shortcode, passkey)
    with httpx.Client(timeout=25.0) as client:
        token = _access_token(client, base, key, secret)
        body = {"BusinessShortCode": shortcode, "Password": password, "Timestamp": timestamp, "CheckoutRequestID": checkout_request_id}
        try:
            response = client.post(f"{base}/mpesa/stkpushquery/v1/query", json=body, headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(status_code=502, detail="Unable to verify STK payment status with Safaricom") from exc


def process_stk_callback(db, payload: dict) -> dict:
    body = payload.get("Body") or {}
    callback = body.get("stkCallback") or {}
    checkout_id = callback.get("CheckoutRequestID")
    if not checkout_id:
        raise HTTPException(status_code=400, detail="Missing CheckoutRequestID in callback")
    payment = db.scalar(select(MpesaPayment).where(MpesaPayment.checkout_request_id == checkout_id).with_for_update())
    if not payment:
        raise HTTPException(status_code=404, detail="Unknown M-Pesa checkout request")
    if payment.status == "success":
        return {"ResultCode": 0, "ResultDesc": "Payment already processed"}
    result_code = str(callback.get("ResultCode", ""))
    payment.result_code = result_code
    payment.result_description = str(callback.get("ResultDesc") or "")[:500]
    if result_code != "0":
        payment.status = "failed"
        record_audit(db, payment.created_by, "mpesa.payment_failed", "mpesa_payment", payment.id, {"result_code": result_code})
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Callback received"}
    metadata_block = callback.get("CallbackMetadata") or {}
    items = metadata_block.get("Item", []) or []
    metadata = {item.get("Name"): item.get("Value") for item in items if isinstance(item, dict) and item.get("Name")}
    callback_amount = metadata.get("Amount")
    callback_phone = str(metadata.get("PhoneNumber", ""))
    receipt = str(metadata.get("MpesaReceiptNumber", ""))
    try:
        amount_matches = callback_amount is not None and int(callback_amount) * 100 == payment.amount_minor
    except (TypeError, ValueError):
        amount_matches = False
    if not amount_matches or callback_phone != payment.phone_number or not receipt:
        payment.status = "needs_review"
        payment.result_description = "Callback metadata did not match the initiated payment; manual review required"
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Callback received for manual review"}
    duplicate_receipt = db.scalar(select(MpesaPayment).where(MpesaPayment.mpesa_receipt == receipt, MpesaPayment.id != payment.id))
    if duplicate_receipt:
        payment.status = "needs_review"
        payment.result_description = "M-Pesa receipt has already been associated with another payment"
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Payment received for manual review"}
    try:
        verification = query_stk_status(checkout_id)
    except HTTPException:
        payment.status = "pending"
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Callback received; payment verification is pending"}
    if str(verification.get("ResultCode")) != "0":
        payment.status = "pending"
        payment.result_description = "Safaricom STK query has not confirmed payment yet"
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Callback received; payment verification is pending"}
    actor = db.get(User, payment.created_by)
    account = db.get(Account, payment.account_id)
    if not actor or not account or account.status != "active":
        payment.status = "needs_review"
        payment.result_description = "Payment confirmed but the member account is unavailable; manual review required"
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Payment received for manual review"}
    try:
        transaction = post_deposit(db, actor, account.id, payment.amount_minor, "M-Pesa STK deposit", receipt, f"mpesa-payment:{payment.id}", channel="mpesa")
    except HTTPException as exc:
        payment.status = "needs_review"
        payment.result_description = f"Payment confirmed but deposit posting needs review: {exc.detail}"[:500]
        db.commit()
        return {"ResultCode": 0, "ResultDesc": "Payment received for manual review"}
    payment.status = "success"
    payment.mpesa_receipt = receipt
    payment.transaction_id = transaction.id
    payment.result_description = "M-Pesa payment verified and credited to the member account"
    record_audit(db, actor.id, "mpesa.payment_posted", "mpesa_payment", payment.id, {"receipt": receipt, "transaction_id": transaction.id})
    db.commit()
    return {"ResultCode": 0, "ResultDesc": "Payment processed successfully"}
