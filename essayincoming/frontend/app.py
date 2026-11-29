from flask_login import login_required, current_user
from .models import Ebook, ProcessingUsage
import os, sys
import subprocess
from datetime import UTC, datetime, timedelta

print("=== DEBUG PATH INFO ===")
print("WORKING DIRECTORY:", os.getcwd())
print("APP.PY DIRECTORY:", os.path.dirname(__file__))
print("FILES IN APP DIRECTORY:", os.listdir(os.path.dirname(__file__)))
print("PYTHON SEARCH PATH:", sys.path)
print("=== END DEBUG ===")

from .models import db, User as BaseUser
print("✅ Successfully imported models.py and loaded db, User.")
from dotenv import load_dotenv
from pathlib import Path

import base64
# Load .env FIRST before anything else
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

cookie_env_var = "COOKIE_ENV"
vscode_root = Path(__file__).parent.parent  # This points to the vscode workspace root
cookies_path = vscode_root / "cookies.txt"
print("vscode_root is ", vscode_root)

if cookies_path.exists():
    print(f"cookies.txt found at {cookies_path}, using local file.")
else:
    cookies_b64 = os.getenv(cookie_env_var)
    if cookies_b64:
        try:
            decoded_cookies = base64.b64decode(cookies_b64).decode("utf-8")
            with open(cookies_path, "w", encoding="utf-8") as f:
                f.write(decoded_cookies)
            print(f"cookies.txt created from base64 environment variable at {cookies_path}.")
        except Exception as e:
            print(f"Error decoding COOKIE_ENV: {e}")
    else:
        print(f"No cookies.txt found and COOKIE_ENV not set. YouTube downloads will fail.")

# Debug output
print(f"🔑 Loading .env from: {env_path}")
api_key = os.getenv('OPENAI_API_KEY')
if api_key:
    print(f"🔑 API Key loaded: YES")
else:
    print(f"🔑 API Key loaded: NO - NOT FOUND!")

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
#print("🐍 Running with:", sys.executable)
#print("🔢 Python version:", sys.version)
from flask import Flask, render_template, request, Response, jsonify, redirect, url_for, flash, abort
import json
import requests

import redis
import logging
logging.basicConfig(level=logging.DEBUG)
import uuid
import threading
import time
from backend.transcribe_to_ebook import (
    generate_ebook_content,
    transcribe_audio,
    download_youtube_audio
)

import backend.transcribe_to_ebook as t
print("Loaded from:", t.__file__)
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin, current_user
import resend
from itsdangerous import URLSafeTimedSerializer
import yt_dlp
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError, ProgrammingError

try:
    import stripe
except Exception:
    stripe = None

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")
cookie_secure = os.getenv("COOKIE_SECURE", "").lower() in {"1", "true", "yes"}
remember_days = int(os.getenv("REMEMBER_COOKIE_DAYS", "30"))
app.config.update(
    REMEMBER_COOKIE_DURATION=timedelta(days=remember_days),
    REMEMBER_COOKIE_HTTPONLY=True,
    REMEMBER_COOKIE_SECURE=cookie_secure,
    REMEMBER_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=cookie_secure,
    SESSION_COOKIE_SAMESITE="Lax",
)


def user_safe_processing_error(exc):
    """Return a user-facing error without exposing provider internals."""
    raw_message = str(exc).lower()
    provider_code = str(getattr(exc, "code", "") or "").lower()
    provider_type = str(getattr(exc, "type", "") or "").lower()
    body = getattr(exc, "body", None)

    if isinstance(body, dict):
        error_body = body.get("error", body)
        provider_code = provider_code or str(error_body.get("code", "") or "").lower()
        provider_type = provider_type or str(error_body.get("type", "") or "").lower()

    if (
        "insufficient_quota" in {provider_code, provider_type}
        or "insufficient_quota" in raw_message
        or "exceeded your current quota" in raw_message
    ):
        return "We could not generate your notes right now because the AI service is temporarily unavailable. Please try again later."

    if "rate limit" in raw_message or "429" in raw_message:
        return "The AI service is busy right now. Please wait a minute and try again."

    return "Something went wrong while creating your notes. Please try again."
db_url = os.getenv('DATABASE_URL')
if db_url:
    # Ensure compatibility with SQLAlchemy if using postgres://
    if db_url.startswith('postgres://'):
        db_url = db_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        # Check pooled Postgres connections before reuse so idle SSL sockets
        # get replaced instead of failing in the middle of a request.
        "pool_pre_ping": True,
        "pool_recycle": int(os.getenv("SQLALCHEMY_POOL_RECYCLE", "300")),
    }
    print("✅ Using PostgreSQL")
else:
    # Use SQLite for local development if DATABASE_URL is not set
    sqlite_path = os.path.join(os.path.dirname(__file__), '..', 'local.db')
    sqlite_uri = f"sqlite:///{os.path.abspath(sqlite_path)}"
    app.config['SQLALCHEMY_DATABASE_URI'] = sqlite_uri
    print(f"✅ Using SQLite for local development: {sqlite_uri}")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

FREE_MONTHLY_LIMIT = 8
FREE_MAX_DURATION_SECONDS = 90 * 60

STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "").strip()
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "").strip()
STRIPE_PRICE_ID = os.getenv("STRIPE_PRICE_ID", "").strip()
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()

if stripe and STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY


def stripe_key_mode(key):
    if key.startswith(("sk_live_", "pk_live_")):
        return "live"
    if key.startswith(("sk_test_", "pk_test_")):
        return "test"
    return None


STRIPE_CONFIG_ERROR = None
stripe_secret_mode = stripe_key_mode(STRIPE_SECRET_KEY)
stripe_publishable_mode = stripe_key_mode(STRIPE_PUBLISHABLE_KEY)
if stripe_secret_mode and stripe_publishable_mode and stripe_secret_mode != stripe_publishable_mode:
    STRIPE_CONFIG_ERROR = (
        f"Stripe is misconfigured: backend is using {stripe_secret_mode} mode while the browser is using "
        f"{stripe_publishable_mode} mode. Update deployment env vars so both Stripe keys use the same mode."
    )
    app.logger.warning(STRIPE_CONFIG_ERROR)


def ensure_schema_updates():
    db.create_all()
    engine = db.engine
    inspector = inspect(engine)
    user_columns = {c["name"] for c in inspector.get_columns("user")}
    quoted_user_table = engine.dialect.identifier_preparer.quote("user")
    datetime_type = "TIMESTAMP" if engine.dialect.name == "postgresql" else "DATETIME"
    boolean_default = "FALSE" if engine.dialect.name == "postgresql" else "0"

    def add_user_column(column_name, definition):
        if column_name in user_columns:
            return
        try:
            conn.execute(text(f"ALTER TABLE {quoted_user_table} ADD COLUMN {column_name} {definition}"))
            user_columns.add(column_name)
        except ProgrammingError as exc:
            # Another worker may have applied the same schema change during startup.
            if "already exists" not in str(exc).lower():
                raise

    with engine.begin() as conn:
        add_user_column("is_premium", f"BOOLEAN DEFAULT {boolean_default}")
        add_user_column("subscription_expires_at", datetime_type)
        add_user_column("stripe_customer_id", "VARCHAR(255)")
        add_user_column("stripe_subscription_id", "VARCHAR(255)")
        add_user_column("first_name", "VARCHAR(64)")
        add_user_column("last_name", "VARCHAR(64)")


with app.app_context():
    ensure_schema_updates()


# Update User model to inherit UserMixin
class User(BaseUser, UserMixin):
    pass

@app.route('/create_db')
def create_db():
    if os.getenv("ENABLE_CREATE_DB", "").lower() != "true":
        abort(404)
    ensure_schema_updates()
    return 'Database tables created!'


def task_store_get(task_id):
    if USE_LOCAL_PROGRESS:
        data_json = progress_data.get(task_id)
    else:
        data_json = r.get(task_id)
    if not data_json:
        return None
    try:
        return json.loads(data_json)
    except ValueError:
        return None


def task_store_set(task_id, data):
    if USE_LOCAL_PROGRESS:
        progress_data[task_id] = json.dumps(data)
    else:
        r.set(task_id, json.dumps(data))


def task_store_delete(task_id):
    if USE_LOCAL_PROGRESS:
        progress_data.pop(task_id, None)
    else:
        r.delete(task_id)


def month_window_utc():
    now = datetime.now(UTC)
    month_start = datetime(now.year, now.month, 1)
    if now.month == 12:
        next_month_start = datetime(now.year + 1, 1, 1)
    else:
        next_month_start = datetime(now.year, now.month + 1, 1)
    return month_start, next_month_start


def monthly_usage_count(user_id):
    month_start, next_month_start = month_window_utc()
    return ProcessingUsage.query.filter(
        ProcessingUsage.user_id == user_id,
        ProcessingUsage.created_at >= month_start,
        ProcessingUsage.created_at < next_month_start,
    ).count()


def display_name_for_email(user):
    full_name = f"{(user.first_name or '').strip()} {(user.last_name or '').strip()}".strip()
    return full_name or user.first_name or user.email


def send_welcome_email(user):
    subject = "Thank you for signing up for EssayIncoming!"
    dashboard_url = url_for("dashboard", _external=True)
    html_content = (
        f"<p>Hi {display_name_for_email(user)},</p>"
        "<p>Thanks for signing up for EssayIncoming.</p>"
        f'<p><a href="{dashboard_url}">Open your dashboard</a></p>'
    )
    return send_email(user.email, subject, html_content)


def send_premium_started_email(user):
    subject = "Your Premium plan is active"
    dashboard_url = url_for("dashboard", _external=True)
    html_content = (
        f"<p>Hi {display_name_for_email(user)},</p>"
        "<p>Your Essay Incoming Premium plan is now active.</p>"
        "<p>You now have unlimited uploads and longer media support.</p>"
        f'<p><a href="{dashboard_url}">Open your dashboard</a></p>'
    )
    return send_email(user.email, subject, html_content)


def send_premium_cancelled_email(user):
    subject = "Your Premium plan has been cancelled"
    upgrade_url = url_for("upgrade", _external=True)
    html_content = (
        f"<p>Hi {display_name_for_email(user)},</p>"
        "<p>Your Essay Incoming Premium plan has been cancelled.</p>"
        "<p>If you want, you can restart Premium any time from your account.</p>"
        f'<p><a href="{upgrade_url}">Manage your plan</a></p>'
    )
    return send_email(user.email, subject, html_content)


def ffprobe_duration_seconds(filepath):
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", filepath],
            capture_output=True,
            text=True,
            check=True,
        )
        return int(float(probe.stdout.strip()))
    except Exception:
        return None


def youtube_duration_seconds(youtube_url):
    cookie_path = t.youtube_cookie_file()
    attempts = [cookie_path, None] if cookie_path else [None]

    for cookie_path in attempts:
        ydl_opts = {"quiet": True, "no_warnings": True, **t.youtube_network_opts()}
        if cookie_path:
            ydl_opts["cookiefile"] = cookie_path
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(youtube_url, download=False)
            duration = info.get("duration") if info else None
            if duration is not None:
                return int(duration)
        except Exception:
            app.logger.warning("Could not read YouTube duration using %s", "cookies" if cookie_path else "no cookies", exc_info=True)

    return None

def youtube_network_opts():
    proxy = os.getenv("YOUTUBE_PROXY")
    return {"proxy": proxy} if proxy else {}

ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}


def enforce_plan_limits(user, source_type, duration_seconds):
    if user.has_active_premium():
        return None
    
    if user.email and user.email.lower() in ADMIN_EMAILS:
        print("ADMIN_EMAILS = TRUE")
        return None

    if duration_seconds is None:
        return "Could not verify video duration. Refresh YouTube cookies or try again later. Free plan requires videos under 90 minutes."

    if duration_seconds > FREE_MAX_DURATION_SECONDS:
        return "Free plan allows up to 90 minutes per file/video. Upgrade to Premium for longer media."

    used_this_month = monthly_usage_count(user.id)
    if used_this_month >= FREE_MONTHLY_LIMIT:
        return f"Free plan limit reached: {FREE_MONTHLY_LIMIT} uploads/videos this month. Upgrade to Premium for unlimited usage."

    return None


def sync_user_subscription_from_stripe_subscription(subscription):
    customer_id = subscription.get("customer")
    if not customer_id:
        return

    user = User.query.filter_by(stripe_customer_id=customer_id).first()
    if not user:
        return

    had_active_premium = user.has_active_premium()
    status = subscription.get("status")
    period_end_ts = subscription.get("current_period_end")
    expires_at = datetime.utcfromtimestamp(period_end_ts) if period_end_ts else None
    user.stripe_subscription_id = subscription.get("id")
    user.subscription_expires_at = expires_at
    user.is_premium = status in {"active", "trialing", "past_due"}
    db.session.commit()
    has_active_premium = user.has_active_premium()

    if not had_active_premium and has_active_premium:
        send_premium_started_email(user)
    elif had_active_premium and not has_active_premium:
        send_premium_cancelled_email(user)


@app.route("/upgrade")
@login_required
def upgrade():
    return render_template(
        "upgrade.html",
        stripe_publishable_key=STRIPE_PUBLISHABLE_KEY,
        stripe_price_id=STRIPE_PRICE_ID,
        stripe_config_error=STRIPE_CONFIG_ERROR,
        is_premium=current_user.has_active_premium(),
        can_manage_billing=bool(current_user.stripe_customer_id),
    )


@app.route("/api/subscription-status", methods=["GET"])
@login_required
def subscription_status():
    used_this_month = monthly_usage_count(current_user.id)
    return jsonify(
        {
            "is_premium": current_user.has_active_premium(),
            "monthly_used": used_this_month,
            "monthly_limit": None if current_user.has_active_premium() else FREE_MONTHLY_LIMIT,
            "max_duration_seconds": None if current_user.has_active_premium() else FREE_MAX_DURATION_SECONDS,
        }
    )


@app.route("/create-checkout-session", methods=["POST"])
@login_required
def create_checkout_session():
    if not stripe or not STRIPE_SECRET_KEY or not STRIPE_PRICE_ID:
        return jsonify({"error": "Stripe is not configured on the server yet."}), 500
    if STRIPE_CONFIG_ERROR:
        return jsonify({"error": STRIPE_CONFIG_ERROR}), 500

    customer_id = current_user.stripe_customer_id
    if not customer_id:
        customer = stripe.Customer.create(email=current_user.email)
        customer_id = customer.id
        current_user.stripe_customer_id = customer_id
        db.session.commit()

    checkout = stripe.checkout.Session.create(
        mode="subscription",
        customer=customer_id,
        line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
        success_url=url_for("stripe_success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=url_for("upgrade", _external=True),
    )
    return jsonify({"sessionId": checkout.id})


@app.route("/stripe/success")
@login_required
def stripe_success():
    session_id = request.args.get("session_id")
    if stripe and STRIPE_SECRET_KEY and session_id:
        try:
            session = stripe.checkout.Session.retrieve(session_id)
            subscription_id = session.get("subscription")
            if subscription_id:
                subscription = stripe.Subscription.retrieve(subscription_id)
                sync_user_subscription_from_stripe_subscription(subscription)
        except Exception as exc:
            app.logger.warning(f"Stripe success sync failed: {exc}")
    flash("Subscription updated.")
    return redirect(url_for("dashboard"))


@app.route("/stripe/webhook", methods=["POST"])
def stripe_webhook():
    if not stripe or not STRIPE_SECRET_KEY or not STRIPE_WEBHOOK_SECRET:
        return jsonify({"error": "Stripe not configured"}), 500

    payload = request.data
    sig_header = request.headers.get("Stripe-Signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except Exception as exc:
        return jsonify({"error": f"Invalid webhook: {exc}"}), 400

    event_type = event.get("type")
    data_obj = event.get("data", {}).get("object", {})

    if event_type in {"customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"}:
        sync_user_subscription_from_stripe_subscription(data_obj)
    elif event_type == "checkout.session.completed":
        subscription_id = data_obj.get("subscription")
        if subscription_id and stripe:
            try:
                subscription = stripe.Subscription.retrieve(subscription_id)
                sync_user_subscription_from_stripe_subscription(subscription)
            except Exception as exc:
                app.logger.warning(f"Stripe checkout completion sync failed: {exc}")

    return jsonify({"received": True})

@app.route("/billing-portal", methods=["POST"])
@login_required
def billing_portal():
    if not stripe or not STRIPE_SECRET_KEY:
        return jsonify({"error": "Stripe is not configured on the server yet."}), 500
    if not current_user.stripe_customer_id:
        return jsonify({"error": "No Stripe customer found for this account."}), 400
    try:
        session = stripe.billing_portal.Session.create(
            customer=current_user.stripe_customer_id,
            return_url=url_for("dashboard", _external=True),
        )
        return jsonify({"url": session.url})
    except Exception as exc:
        app.logger.exception("Stripe billing portal creation failed")
        return jsonify({"error": repr(exc)}), 400


def delete_stripe_customer_data(user):
    if not user.stripe_customer_id and not user.stripe_subscription_id:
        return None
    if not stripe or not STRIPE_SECRET_KEY:
        return "Stripe billing is linked to this account, but Stripe is not configured on the server right now."

    try:
        if user.stripe_subscription_id:
            stripe.Subscription.cancel(user.stripe_subscription_id)
    except stripe.error.InvalidRequestError as exc:
        if getattr(exc, "code", None) != "resource_missing":
            app.logger.warning("Stripe subscription cancellation failed for user %s: %s", user.id, exc)
            return "We couldn't cancel the Stripe subscription for this account yet. Please try again."
    except Exception as exc:
        app.logger.warning("Stripe subscription cancellation failed for user %s: %s", user.id, exc)
        return "We couldn't cancel the Stripe subscription for this account yet. Please try again."

    try:
        if user.stripe_customer_id:
            stripe.Customer.delete(user.stripe_customer_id)
    except stripe.error.InvalidRequestError as exc:
        if getattr(exc, "code", None) != "resource_missing":
            app.logger.warning("Stripe customer deletion failed for user %s: %s", user.id, exc)
            return "We couldn't remove the Stripe customer for this account yet. Please try again."
    except Exception as exc:
        app.logger.warning("Stripe customer deletion failed for user %s: %s", user.id, exc)
        return "We couldn't remove the Stripe customer for this account yet. Please try again."

    user.stripe_customer_id = None
    user.stripe_subscription_id = None
    user.is_premium = False
    user.subscription_expires_at = None
    return None


@app.route("/account/delete", methods=["POST"])
@login_required
def delete_account():
    payload = request.get_json(silent=True) or {}
    password = (payload.get("password") or "").strip()
    user = current_user._get_current_object()
    if not password:
        return jsonify({"error": "Enter your password to delete this account."}), 400
    if not user.check_password(password):
        return jsonify({"error": "Incorrect password."}), 400

    stripe_error = delete_stripe_customer_data(user)
    if stripe_error:
        return jsonify({"error": stripe_error}), 502

    user_id = user.id
    Ebook.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    ProcessingUsage.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    db.session.delete(user)
    db.session.commit()
    logout_user()

    return jsonify({"redirect_url": url_for("home")})


# --- eBook API routes ---
@app.route('/ebooks', methods=['GET'])
@login_required
def list_ebooks():
    ebooks = Ebook.query.filter_by(user_id=current_user.id).all()
    return jsonify([{'id': e.id, 'title': e.title} for e in ebooks])

@app.route('/ebooks/<int:ebook_id>', methods=['GET'])
@login_required
def get_ebook(ebook_id):
    ebook = Ebook.query.get_or_404(ebook_id)
    if ebook.user_id != current_user.id:
        return jsonify({'error': 'Forbidden'}), 403
    content = ebook.content or ''
    # Return HTML as-is (no markdown conversion)
    return jsonify({'id': ebook.id, 'title': ebook.title, 'content': content})

@app.route('/ebooks', methods=['POST'])
@login_required
def create_ebook():
    data = request.json
    # Try to get title from request, else fallback to video_title or audio_filename
    title = data.get('title')
    video_title = data.get('video_title')
    audio_filename = data.get('audio_filename')
    if not title:
        if video_title:
            title = video_title
        elif audio_filename:
            title = audio_filename
        else:
            title = 'Untitled eBook'
    content = data.get('content', '')
    print("=== QUILL CONTENT RECEIVED ===")
    print(content)
    print("=== END CONTENT ===")
    ebook = Ebook(user_id=current_user.id, title=title, content=content)
    db.session.add(ebook)
    db.session.commit()
    return jsonify({'id': ebook.id, 'title': ebook.title}), 201

@app.route('/ebooks/<int:ebook_id>', methods=['PUT'])
@login_required
def update_ebook(ebook_id):
    ebook = Ebook.query.get_or_404(ebook_id)
    if ebook.user_id != current_user.id:
        return jsonify({'error': 'Forbidden'}), 403
    data = request.json
    ebook.title = data.get('title', ebook.title)
    ebook.content = data.get('content', ebook.content)
    db.session.commit()
    return jsonify({'success': True})

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.session_protection = "strong"

@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
    except OperationalError:
        db.session.remove()
        app.logger.warning(
            "Database connection dropped while loading user %s; cleared the session and treating the request as anonymous.",
            user_id,
        )
        return None


serializer = URLSafeTimedSerializer(app.secret_key or 'dev-secret-key')


# Resend email sending function
resend.api_key = os.environ.get("RESEND_API_KEY")
def send_email(to_email, subject, html_content):
    params = {
        "from": os.environ.get("support@essayincoming.com", "essayincoming <support@essayincoming.com>"),
        "to": [to_email],
        "subject": subject,
        "html": html_content,
    }
    try:
        response = resend.Emails.send(params)
        print("Resend response:", response)
        return True
    except Exception as e:
        print("Resend error:", e)
        return False

# Local fallback for progress tracking if Redis is not available
USE_LOCAL_PROGRESS = False
try:
    redis_host = os.getenv("REDISHOST")
    redis_port = int(os.getenv("REDISPORT", 6379))
    redis_password = os.getenv("REDISPASSWORD")
    if redis_host:
        r = redis.Redis(host=redis_host, port=redis_port, password=redis_password, decode_responses=True)
        r.ping()
        print("Connected to Redis at", redis_host)
    else:
        raise Exception("No REDISHOST set")
except Exception as e:
    print(f"Redis not available or not configured ({e}), using local progress tracking.")
    USE_LOCAL_PROGRESS = True
    r = None
    progress_data = {}

SIGNUP_RATE_LIMIT = int(os.getenv("SIGNUP_RATE_LIMIT", "8"))
SIGNUP_RATE_WINDOW = int(os.getenv("SIGNUP_RATE_WINDOW", "3600"))
LOGIN_RATE_LIMIT = int(os.getenv("LOGIN_RATE_LIMIT", "15"))
LOGIN_RATE_WINDOW = int(os.getenv("LOGIN_RATE_WINDOW", "600"))
RECAPTCHA_SITE_KEY = os.getenv("RECAPTCHA_SITE_KEY", "").strip()
RECAPTCHA_SECRET_KEY = os.getenv("RECAPTCHA_SECRET_KEY", "").strip()
USE_RECAPTCHA = bool(RECAPTCHA_SITE_KEY and RECAPTCHA_SECRET_KEY)
print("USE_RECAPTCHA =", USE_RECAPTCHA)
print("RECAPTCHA_SITE_KEY =", bool(RECAPTCHA_SITE_KEY))
print("RECAPTCHA_SECRET_KEY =", bool(RECAPTCHA_SECRET_KEY))

rate_limit_lock = threading.Lock()
rate_limit_data = {}


def get_client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"


def redis_incr_with_expiry(key, window_seconds):
    if not r:
        return None
    try:
        value = r.incr(key)
        if value == 1:
            r.expire(key, window_seconds)
        return int(value)
    except Exception as exc:
        app.logger.warning("Redis rate limit error: %s", exc)
        return None


def increment_rate_limit(key, window_seconds):
    value = redis_incr_with_expiry(key, window_seconds)
    if value is not None:
        return value

    now = time.time()
    with rate_limit_lock:
        entry = rate_limit_data.get(key)
        if not entry or entry[1] < now:
            rate_limit_data[key] = [1, now + window_seconds]
            return 1
        entry[0] += 1
        return entry[0]


def check_rate_limit(prefix, identifier, limit, window_seconds):
    key = f"{prefix}:{identifier}"
    count = increment_rate_limit(key, window_seconds)
    return count > limit, count


def verify_recaptcha(response, remoteip):
    if not USE_RECAPTCHA:
        return True
    if not response:
        return False
    try:
        verify_resp = requests.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data={
                "secret": RECAPTCHA_SECRET_KEY,
                "response": response,
                "remoteip": remoteip,
            },
            timeout=10,
        )
        data = verify_resp.json()
        return data.get("success", False)
    except Exception as exc:
        app.logger.warning("reCAPTCHA verify failed: %s", exc)
        return False

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        client_ip = get_client_ip()
        blocked, signup_count = check_rate_limit("signup", client_ip, SIGNUP_RATE_LIMIT, SIGNUP_RATE_WINDOW)
        if blocked:
            flash('Too many signup attempts from your network. Please try again later.')
            return redirect(url_for('signup'))

        if request.form.get('website'):
            flash('Bot submission blocked.')
            return redirect(url_for('signup'))

        if USE_RECAPTCHA:
            recaptcha_response = request.form.get('g-recaptcha-response', '')
            if not verify_recaptcha(recaptcha_response, client_ip):
                flash('Please complete the captcha before signing up.')
                return redirect(url_for('signup'))

        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'

        if not first_name or not last_name or not email or not password:
            flash('Please complete all signup fields.')
            return redirect(url_for('signup'))

        if len(password) < 8:
            flash('Password must be at least 8 characters long.')
            return redirect(url_for('signup'))

        if '@' not in email or '.' not in email or ' ' in email:
            flash('Enter a valid email address.')
            return redirect(url_for('signup'))

        if len(first_name) > 64 or len(last_name) > 64:
            flash('First name and last name must be shorter than 65 characters.')
            return redirect(url_for('signup'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered.')
            return redirect(url_for('signup'))

        user = User(
            username=email,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        if not send_welcome_email(user):
            app.logger.warning("Welcome email failed for user %s (%s)", user.id, user.email)
        login_user(user, remember=remember)
        return redirect(url_for('dashboard'))
    return render_template('signup.html', recaptcha_site_key=RECAPTCHA_SITE_KEY if USE_RECAPTCHA else None)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        client_ip = get_client_ip()
        blocked, login_count = check_rate_limit("login", client_ip, LOGIN_RATE_LIMIT, LOGIN_RATE_WINDOW)
        if blocked:
            flash('Too many login attempts. Please wait a few minutes and try again.')
            return redirect(url_for('login'))

        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=remember)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.')
            return redirect(url_for('login'))
    return render_template('signin.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.')
    return redirect(url_for('home'))


@app.route("/account/profile", methods=["POST"])
@login_required
def update_profile():
    payload = request.get_json(silent=True) or {}
    user = current_user._get_current_object()
    first_name = (payload.get("first_name") or "").strip()
    last_name = (payload.get("last_name") or "").strip()
    email = (payload.get("email") or "").strip()

    if not first_name or not last_name:
        return jsonify({"error": "First and last name are required."}), 400
    if not email:
        return jsonify({"error": "Email is required."}), 400

    existing_user = User.query.filter(User.email == email, User.id != user.id).first()
    if existing_user:
        return jsonify({"error": "That email address is already in use."}), 400

    user.first_name = first_name
    user.last_name = last_name
    user.email = email
    user.username = email
    db.session.commit()

    return jsonify(
        {
            "message": "Profile updated.",
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
        }
    )

@app.route("/", methods=["GET"])
def home():
    return render_template("hero.html")

# Cancel endpoint: mark a task as canceled
@app.route('/cancel/<task_id>', methods=['POST'])
@login_required
def cancel_task(task_id):
    task_data = task_store_get(task_id)
    if not task_data or task_data.get('owner_id') != current_user.id:
        abort(404)
    cancel_obj = {'canceled': True}
    if USE_LOCAL_PROGRESS:
        progress_data[task_id + '_cancel'] = json.dumps(cancel_obj)
    else:
        r.set(task_id + '_cancel', json.dumps(cancel_obj))
    return jsonify({'status': 'canceled'})

# Progress tracking
progress_data = {}

@app.route('/progress/<task_id>')
@login_required
def progress_stream(task_id):
    task_data = task_store_get(task_id)
    if not task_data or task_data.get('owner_id') != current_user.id:
        abort(404)

    def generate():
        while True:
            data = task_store_get(task_id)
            if data:
                yield f"data: {json.dumps(data)}\n\n"
                if data.get('complete'):
                    break
            else:
                yield f"data: {json.dumps({'error': 'Task not found', 'complete': True})}\n\n"
                break
            time.sleep(0.5)
    return Response(generate(), mimetype='text/event-stream')

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    if request.method == "POST":
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        
        # Get form data
        youtube_url = request.form.get("youtube_url", "").strip()
        audio_file = request.files.get("audio_file")
        instructions = request.form.get("instructions", "").strip()
        
        #debug logging
        print(f"Debug - YouTube URL: '{youtube_url}'")
        print(f"Debug - Audio file: {audio_file}")
        print(f"Debug - Audio filename: {audio_file.filename if audio_file else 'None'}")
        
        # Validation
        if youtube_url and audio_file and audio_file.filename:
            return jsonify({'error': "Please provide either an audio file OR a YouTube link, not both."})

        if not youtube_url and not (audio_file and audio_file.filename):
            return jsonify({'error': "Please upload an audio file or paste a YouTube link."})

        source_type = "youtube" if youtube_url else "audio"
        detected_duration_seconds = None

        if youtube_url:
            detected_duration_seconds = youtube_duration_seconds(youtube_url)
            limit_error = enforce_plan_limits(current_user, source_type, detected_duration_seconds)
            if limit_error:
                return jsonify({"error": limit_error})

        # Handle file upload before threading (files can't be passed to threads)
        uploaded_filepath = None
        if audio_file and audio_file.filename:
            uploaded_filepath = os.path.join("uploads", audio_file.filename)
            os.makedirs("uploads", exist_ok=True)
            audio_file.save(uploaded_filepath)
            detected_duration_seconds = ffprobe_duration_seconds(uploaded_filepath)
            limit_error = enforce_plan_limits(current_user, source_type, detected_duration_seconds)
            if limit_error:
                try:
                    os.remove(uploaded_filepath)
                except OSError:
                    pass
                return jsonify({"error": limit_error})


        # Initialize progress tracking
        task_store_set(task_id, {'owner_id': current_user.id, 'progress': 0, 'status': 'Starting...', 'complete': False})
        logging.debug(f"Set task {task_id} in progress store (initial status)")

        # Start background processing
        thread = threading.Thread(target=process_audio_background, 
                                args=(
                                    task_id,
                                    current_user.id,
                                    source_type,
                                    detected_duration_seconds,
                                    youtube_url,
                                    uploaded_filepath,
                                    instructions,
                                ))
        thread.start()

        # Return task ID to client
        return jsonify({'task_id': task_id})
    return render_template("index.html")

def process_audio_background(
    task_id,
    user_id,
    source_type,
    detected_duration_seconds,
    youtube_url,
    uploaded_filepath,
    instructions,
):
    def is_canceled():
        key = task_id + '_cancel'
        if USE_LOCAL_PROGRESS:
            return progress_data.get(key) and json.loads(progress_data[key]).get('canceled')
        else:
            val = r.get(key)
            return val and json.loads(val).get('canceled')
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return
    try:
        # Update progress callback

        def write_task_data(data):
            data['owner_id'] = user_id
            task_store_set(task_id, data)

        def update_progress(progress, status):
            write_task_data({'progress': progress, 'status': status, 'complete': False})
            logging.debug(f"Updated task {task_id} in progress store: progress={progress}, status={status}")

        update_progress(5, "Processing request...")

        # Handle YouTube input
        video_title = None
        filepath = None
        transcript = None

        if youtube_url:
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return

            update_progress(10, "Trying to download audio from YouTube...")
            try:
                filepath, video_title = t.download_youtube_audio(youtube_url, progress_callback=update_progress)
                if not filepath or not os.path.exists(filepath):
                    filepath = None
                    update_progress(25, "Audio download failed. Trying caption extraction...")
            except Exception:
                logging.exception("YouTube audio download failed")
                update_progress(25, "Audio download failed. Trying caption extraction...")

            if not filepath:
                try:
                    transcript, caption_title = t.extract_youtube_subtitles(youtube_url, progress_callback=update_progress)
                    video_title = video_title or caption_title
                    update_progress(40, "Caption extraction complete.")
                except Exception:
                    logging.exception("Caption extraction failed")
                    write_task_data({
                        'error': (
                            "We couldn't access audio or captions for this video. Check that the link is public and "
                            "available in your region, refresh the YouTube cookies if it requires sign-in, or try "
                            "another video. Some videos do not provide captions and may block automated access."
                        ),
                        'complete': True,
                    })
                    return

        # Handle uploaded file input
        elif uploaded_filepath:
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return
            update_progress(10, "Processing uploaded file...")
            filepath = uploaded_filepath

        if transcript is None:
            if filepath is None:
                write_task_data({'error': "No audio file available to transcribe.", 'complete': True})
                return

            update_progress(15, "Preparing for transcription...")
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return

            # Check file size
            file_size = os.path.getsize(filepath)
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return
            if file_size > 24 * 1024 * 1024:  # 24MB
                update_progress(20, "Large file detected - preparing chunks...")
            else:
                update_progress(20, "Starting transcription...")

            # Transcribe with progress updates
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return
            transcript = transcribe_audio(filepath, lambda prog, status: (update_progress(prog, status), is_canceled() and (_ for _ in ()).throw(Exception("Canceled by user."))))

            if is_canceled():
                update_progress(0, "Canceled by user.")
                return

        update_progress(80, "Generating summary...")

        # Generate content (HTML)
        ebook_html = generate_ebook_content(transcript, user_instructions=instructions, video_title=video_title)
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return

        update_progress(95, "Formatting content...")
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return

        # Clean up audio file (uploaded or downloaded)
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
            print(f"Cleaned up audio file: {filepath}")

        update_progress(100, "Complete!")

        # Mark as complete with result (store HTML)
        ebook_title = None
        if video_title:
            ebook_title = video_title
        elif uploaded_filepath:
            ebook_title = os.path.basename(uploaded_filepath)
        result_obj = {
            'progress': 100,
            'status': 'Complete!',
            'complete': True,
            'result': ebook_html,  # Store HTML
            'ebook_title': ebook_title
        }
        write_task_data(result_obj)

        with app.app_context():
            usage = ProcessingUsage(
                user_id=user_id,
                source_type=source_type,
                duration_seconds=detected_duration_seconds,
            )
            db.session.add(usage)
            db.session.commit()

    except Exception as e:
        logging.exception(
            "Background processing failed for task_id=%s user_id=%s source_type=%s",
            task_id,
            user_id,
            source_type,
        )
        safe_error = user_safe_processing_error(e)
        write_task_data({'error': safe_error, 'complete': True})



@app.route('/result/<task_id>')
@login_required
def get_result(task_id):
    task_data = task_store_get(task_id)
    if not task_data or task_data.get('owner_id') != current_user.id:
        abort(404)
    logging.debug(f"Fetched task {task_id} from progress store in get_result: {task_data}")
    if task_data.get('complete'):
        task_store_delete(task_id)
        if 'result' in task_data:
            print("Debug - Serving result for AJAX or viewer")
            # If AJAX/fetch, return only the passage div
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.best == 'application/json':
                return f'<div id="passage-content" style="display:none;">{task_data["result"]}</div>'
            else:
                return render_template("viewer.html", content=task_data['result'])
        elif 'error' in task_data:
            print("Debug - Serving error via index.html")
            return render_template("index.html", error=task_data['error'])
    else:
        print("Debug - Task not complete yet")
        return render_template("index.html", error="Processing not complete yet")


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        user = User.query.filter_by(email=email).first()
        if user:
            token = serializer.dumps(email, salt='password-reset-salt')
            reset_url = url_for('reset_password', token=token, _external=True)
            subject = 'Password Reset Request'
            content = f'Click the link to reset your password: <a href="{reset_url}">{reset_url}</a>'
            if send_email(email, subject, content):
                flash('Password reset email sent!')
            else:
                flash('Failed to send password reset email. Please try again later.')
        else:
            flash('No account with that email.')
        return redirect(url_for('forgot_password'))
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    try:
        email = serializer.loads(token, salt='password-reset-salt', max_age=3600)
    except Exception:
        flash('The reset link is invalid or has expired.')
        return redirect(url_for('forgot_password'))
    user = User.query.filter_by(email=email).first()
    if request.method == 'POST':
        password = request.form['password']
        if user:
            user.set_password(password)
            db.session.commit()
            flash('Password updated! You can now log in.')
            return redirect(url_for('login'))
    return render_template('reset_password.html', token=token)

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=True
    )
