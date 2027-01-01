from pathlib import Path
from urllib.parse import urlsplit
from dotenv import dotenv_values

BASE_DIR = Path(__file__).resolve().parent
ENV = dotenv_values(BASE_DIR / ".env")

SECRET_KEY = ENV["DJANGO_SECRET_KEY"]
DEBUG = False
ROOT_URLCONF = "urls"

CONSUMER_KEY = ENV.get("DARAJA_CONSUMER_KEY", "")
CONSUMER_SECRET = ENV.get("DARAJA_CONSUMER_SECRET", "")
SHORTCODE = ENV.get("DARAJA_C2B_SHORTCODE", "")
CALLBACK_BASE = ENV.get("DARAJA_CALLBACK_BASE_URL", "").rstrip("/")
CALLBACK_TOKEN = ENV.get("DARAJA_CALLBACK_TOKEN", "")

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
if urlsplit(CALLBACK_BASE).hostname:
    ALLOWED_HOSTS.append(urlsplit(CALLBACK_BASE).hostname)

INSTALLED_APPS = ["c2b"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
}]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
TIME_ZONE = "Africa/Nairobi"
USE_TZ = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384
