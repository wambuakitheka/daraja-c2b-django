import json
import re
import secrets
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Payment

SANDBOX = "https://sandbox.safaricom.co.ke"


def configured():
    return bool(
        settings.CONSUMER_KEY
        and settings.CONSUMER_SECRET
        and re.fullmatch(r"[0-9]{5,7}", settings.SHORTCODE)
        and re.fullmatch(r"https://[A-Za-z0-9.-]+", settings.CALLBACK_BASE)
        and re.fullmatch(r"[a-f0-9]{64}", settings.CALLBACK_TOKEN)
    )


def provider_post(endpoint, payload):
    try:
        response = requests.get(
            SANDBOX + "/oauth/v1/generate",
            params={"grant_type": "client_credentials"},
            auth=(settings.CONSUMER_KEY, settings.CONSUMER_SECRET),
            timeout=20,
            allow_redirects=False,
        )
        response.raise_for_status()
        token = response.json()["access_token"]
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return "OAuth failed before submission."

    try:
        response = requests.post(
            SANDBOX + endpoint,
            json=payload,
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
            timeout=30,
            allow_redirects=False,
        )
        try:
            data = response.json()
        except ValueError:
            return f"Daraja HTTP {response.status_code}; non-JSON response. Outcome unknown."

        if not isinstance(data, dict):
            return "Unrecognized response. Outcome unknown."

        if (
            200 <= response.status_code < 300
            and re.fullmatch(r"0{1,12}", str(data.get("ResponseCode", "")))
        ):
            return "Daraja accepted the request."

        code = str(data.get("errorCode", data.get("ResponseCode", "")))
        code = code if re.fullmatch(r"[0-9.]{1,24}", code) else "unavailable"

        return f"Daraja HTTP {response.status_code}; code {code}."

    except requests.Timeout:
        return "Daraja request timed out. Outcome unknown."
    except requests.ConnectionError:
        return "Daraja connection failed. Outcome unknown."
    except (requests.RequestException, ValueError, TypeError):
        return "Provider communication failed. Outcome unknown."


def home(request):
    return render(request, "index.html", {
        "payments": Payment.objects.all()[:50],
        "configured": configured(),
        "shortcode": settings.SHORTCODE,
        "notice": request.session.pop("notice", ""),
    })


@require_POST
def register(request):
    if not configured():
        request.session["notice"] = "Complete sandbox configuration first."
        return redirect("/")

    base = settings.CALLBACK_BASE + "/hooks/" + settings.CALLBACK_TOKEN

    request.session["notice"] = provider_post(
        "/mpesa/c2b/v2/registerurl",
        {
            "ShortCode": settings.SHORTCODE,
            "ResponseType": "Completed",
            "ConfirmationURL": base + "/confirmation/",
            "ValidationURL": base + "/validation/",
        },
    )
    return redirect("/")


@require_POST
def simulate(request):
    if not configured():
        request.session["notice"] = "Complete sandbox configuration first."
        return redirect("/")

    amount = request.POST.get("amount", "")
    reference = request.POST.get("reference", "").strip()

    if not re.fullmatch(r"[1-9][0-9]{0,2}|1000", amount):
        request.session["notice"] = "Enter an amount from KES 1 to 1000."
    elif not re.fullmatch(r"[A-Za-z0-9-]{1,20}", reference):
        request.session["notice"] = "Invalid account reference."
    else:
        request.session["notice"] = provider_post(
            "/mpesa/c2b/v2/simulate",
            {
                "ShortCode": int(settings.SHORTCODE),
                "CommandID": "CustomerPayBillOnline",
                "Amount": int(amount),
                "Msisdn": 254708374149,
                "BillRefNumber": reference,
            },
        )

    return redirect("/")


def result(code="0", status=200):
    return JsonResponse({
        "ResultCode": code,
        "ResultDesc": "Accepted" if code == "0" else "Rejected",
    }, status=status)


@csrf_exempt
@require_POST
def callback(request, token, kind):
    if (
        not re.fullmatch(r"[a-f0-9]{64}", token)
        or not secrets.compare_digest(token, settings.CALLBACK_TOKEN)
        or kind not in ("validation", "confirmation")
    ):
        return JsonResponse({"error": "Not found"}, status=404)

    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError

        receipt = str(data["TransID"])
        shortcode = str(data["BusinessShortCode"])
        reference = str(data.get("BillRefNumber") or "").strip()
        amount = Decimal(str(data["TransAmount"]))

        if shortcode != settings.SHORTCODE:
            return result("C2B00015")

        if not amount.is_finite() or not 0 < amount <= 9999999999:
            return result("C2B00013")

        if amount != amount.quantize(Decimal("0.01")):
            return result("C2B00013")

        if not reference or len(reference) > 64:
            return result("C2B00012")

        if not re.fullmatch(r"[A-Za-z0-9]{1,40}", receipt):
            raise ValueError

    except (ValueError, KeyError, TypeError, InvalidOperation):
        return result("C2B00016")

    if kind == "confirmation":
        payment, created = Payment.objects.get_or_create(
            receipt=receipt,
            defaults={
                "reference": reference,
                "shortcode": shortcode,
                "amount": amount,
            },
        )

        if not created and (
            payment.amount != amount
            or payment.reference != reference
            or payment.shortcode != shortcode
        ):
            return result("C2B00016", 409)

    return result()
