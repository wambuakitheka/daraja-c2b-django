# Daraja C2B API - Django

A WambuLabs sandbox integration for receiving M-Pesa Paybill
payment notifications using Django and SQLite.

## Features

- OAuth authentication
- C2B v2 registration and simulation
- Validation and confirmation callbacks
- Idempotent receipt storage
- Responsive payment dashboard
- Separate callback-only server
- Automated tests with mocked provider calls

## Installation

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    Copy-Item .env.example .env

Populate the private .env with a Django secret key,
C2B-enabled sandbox consumer credentials, the assigned C2B
shortcode, HTTPS callback origin and a random 64-character
hexadecimal callback token.

    python manage.py migrate

## Running

Start the callback server:

    python serve.py callback

Expose only port 8382 through an HTTPS tunnel:

    ngrok http http://127.0.0.1:8382

Set DARAJA_CALLBACK_BASE_URL to the tunnel origin, then restart
the callback server and start the dashboard:

    python serve.py

Dashboard: http://127.0.0.1:8381

Register URLs before each simulation. Use the sandbox test
customer and refresh the dashboard to see incoming confirmations.

## API endpoints

Sandbox origin: https://sandbox.safaricom.co.ke

    GET /oauth/v1/generate
    POST /mpesa/c2b/v2/registerurl
    POST /mpesa/c2b/v2/simulate

External validation is optional and depends on the shortcode
configuration. Simulation does not create a confirmed payment
record directly.

## Tests

    python manage.py test

## Troubleshooting

Use a C2B-enabled sandbox application and its assigned shortcode.
STK Push credentials may not have the necessary permissions.
If registration fails, check the shortcode and registered URLs.
If notifications do not arrive, check the tunnel and callback server.
Daraja may reject public tunnel domains; use an approved HTTPS
development endpoint if necessary.

Do not automatically retry uncertain submissions.

## Production considerations

Simulation is sandbox-only. Production requires approved
credentials, a permanent HTTPS endpoint, authentication,
secure callback ingress and independent reconciliation.

A secret callback URL alone does not prove provider authenticity.
This application records reported sandbox confirmations only.

Documentation: https://developer.safaricom.co.ke/

## License

MIT - WambuLabs


## Sandbox verification status

OAuth, C2B URL registration and payment simulation have been
successfully accepted by Daraja.

The public callback validation endpoint was tested successfully.

End-to-end confirmation delivery through ngrok remains unverified.
Use an approved public HTTPS endpoint where necessary.

Zero-padded success response codes are supported.
Never commit credentials or disclose callback tokens.