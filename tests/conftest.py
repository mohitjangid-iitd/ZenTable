"""
tests/conftest.py — Pytest fixtures & mocks

Real Neon DB ko touch NAHI karta. Sab kuch mock hai.

Run:
    pytest tests/ -v
"""

import os
import sys
import pytest
from unittest.mock import patch, MagicMock

try:
    from fastapi.testclient import TestClient
except ImportError:
    from starlette.testclient import TestClient

# ── Env vars (test ke liye fake values) ──
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only")
os.environ.setdefault("GLB_SECRET", "test-glb-secret")
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")
os.environ.setdefault("DATABASE_URL", "postgresql://fake:fake@fake/fake")
os.environ.setdefault("ZENTABLE_UPI_ID", "test@upi")

# ════════════════════════════════
# STEP 1 — psycopg2 mock (kisi bhi app import se PEHLE)
# ════════════════════════════════

_mock_pool = MagicMock()
_mock_pool.getconn.return_value = MagicMock()

_psycopg2_mock = MagicMock()
_psycopg2_mock.pool.ThreadedConnectionPool.return_value = _mock_pool
_psycopg2_mock.extras.RealDictCursor = None
_psycopg2_mock.OperationalError = Exception

sys.modules["psycopg2"]            = _psycopg2_mock
sys.modules["psycopg2.pool"]       = _psycopg2_mock.pool
sys.modules["psycopg2.extras"]     = _psycopg2_mock.extras
sys.modules["psycopg2.extensions"] = MagicMock()

# ════════════════════════════════
# MOCK DATA
# ════════════════════════════════

MOCK_RESTAURANT = {
    "client_id": "test_resto",
    "name": "Test Restaurant",
    "status": "active",
}

MOCK_OWNER_TOKEN_PAYLOAD = {
    "sub":       "test_resto",
    "client_id": "test_resto",
    "branch_id": None,
    "role":      "owner",
    "name":      "Test Owner",
    "owner_id":  1,
}

MOCK_ADMIN_TOKEN_PAYLOAD = {
    "sub":      "admin",
    "role":     "admin",
    "name":     "Super Admin",
    "admin_id": 1,
}

MOCK_SUBSCRIPTION = {
    "client_id":        "test_resto",
    "status":           "active",
    "plan_key":         "pro",
    "period":           "monthly",
    "base_price":       2999,
    "final_price":      2999,
    "discount_percent": 0,
    "discount_flat":    0,
    "starts_at":        "2025-01-01",
    "ends_at":          "2099-12-31",
    "trial_ends_at":    None,
    "admin_notes":      None,
}

MOCK_PLANS = [
    {
        "key": "basic", "name": "Basic", "monthly_price": 1499,
        "features": {"included": ["website", "qr_ordering"], "labels": {}},
    },
    {
        "key": "pro", "name": "Pro", "monthly_price": 2999,
        "features": {"included": ["website", "qr_ordering", "owner_analytics"], "labels": {}},
    },
    {
        "key": "elite", "name": "Elite", "monthly_price": 5499,
        "features": {"included": ["website", "qr_ordering", "owner_analytics", "centralized_reporting"], "labels": {}},
    },
]

MOCK_ADDONS = [
    {"key": "ar_menu", "name": "AR Menu", "monthly_price": 499, "one_time_only": False},
    {"key": "kitchen_tab", "name": "Kitchen Tab", "monthly_price": 299, "one_time_only": True},
]

MOCK_CLIENT_DATA = {
    "restaurant": {
        "num_tables": 5,
        "name": "Test",
        "tagline": "Test Tagline",
        "logo": "/static/assets/logo.png",
        "banner": "/static/assets/banner.png",
        "timings": {"lunch": "12-3", "dinner": "7-11", "closed": "Monday"},
        "social": {"instagram": "", "facebook": "", "twitter": ""},
    },
    "theme": {
        "primary_color": "#D4AF37", "secondary_color": "#1a1a1a",
        "accent_color": "#8B4513", "text_color": "#333333",
        "background": "#ffffff", "font_primary": "Playfair Display",
        "font_secondary": "Poppins",
    },
    "items": [],
}

# ════════════════════════════════
# STEP 2 — Patches MODULE LEVEL pe start karo
# conftest.py sabse pehle load hota hai, to koi bhi test file ya
# `import main` se pehle patches lag jaate hain. Isse `from x import y`
# karne wale modules (main, routers.*) mock hi bind karte hain.
# ════════════════════════════════

_patches = [
    # Database
    patch("db.init_all"),
    patch("db.seed_tables"),
    patch("db.get_all_restaurants_info", return_value=[MOCK_RESTAURANT]),
    patch("db.get_all_site_settings", return_value={}),
    patch("db.get_db", return_value=MagicMock()),
    patch("db.get_restaurant_branches",
          return_value=[{"branch_id": "__default__", "config": {}}]),

    # Billing DB
    patch("db.billing_db.init_billing_tables"),
    patch("db.billing_db.sync_plan_features"),
    patch("db.billing_db.run_daily_billing_cron"),
    patch("db.billing_db.get_all_plans", return_value=MOCK_PLANS),
    patch("db.billing_db.get_all_addons", return_value=MOCK_ADDONS),
    patch("db.billing_db.get_subscription", return_value=MOCK_SUBSCRIPTION),
    patch("db.billing_db.get_all_subscriptions", return_value=[MOCK_SUBSCRIPTION]),
    patch("db.billing_db.get_plan",
          side_effect=lambda key: next((p for p in MOCK_PLANS if p["key"] == key), None)),
    patch("db.billing_db.get_addon",
          side_effect=lambda key: next((a for a in MOCK_ADDONS if a["key"] == key), None)),
    patch("db.billing_db.get_subscription_addons", return_value=[]),

    # Blog DB
    patch("db.blog_db.init_blog_tables"),
    patch("db.blog_db.get_published_posts", return_value=[]),

    # Helpers
    patch("helpers.get_client_data", return_value=MOCK_CLIENT_DATA),
    patch("helpers.is_restaurant_active", return_value=True),
    patch("helpers.get_restaurant_branches",
          return_value=[{"branch_id": "__default__", "config": {}}], create=True),

    # Trash
    patch("trash_utils.purge_expired_trash"),

    # R2
    patch("r2.USE_R2", False),
    patch("r2.IS_PROD", False),
    patch("r2.r2_public_url", return_value="http://fake-r2/file.glb"),
]

for _p in _patches:
    _p.start()

# Ab app import karo — patches already active hain
import main  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def mock_patches():
    """Session end pe saare patches stop karo."""
    yield _patches
    for p in _patches:
        try:
            p.stop()
        except RuntimeError:
            pass


# ════════════════════════════════
# CLIENT
# ════════════════════════════════

@pytest.fixture(scope="session")
def client(mock_patches):
    """
    TestClient. Lifespan ke startup functions main ke namespace mein
    bhi patch hain (belt-and-suspenders), aur restaurants loop skip hota hai.
    """
    with patch.object(main, "init_all"), \
         patch.object(main, "sync_plan_features"), \
         patch.object(main, "purge_expired_trash"), \
         patch.object(main, "get_all_restaurants_info", return_value=[]), \
         patch.object(main, "get_all_site_settings", return_value={}), \
         patch.object(main, "get_all_plans", return_value=MOCK_PLANS), \
         patch.object(main, "get_all_addons", return_value=MOCK_ADDONS), \
         patch.object(main, "run_daily_billing_cron"):
        with TestClient(main.app, raise_server_exceptions=True, follow_redirects=False) as c:
            yield c


# ════════════════════════════════
# TOKENS & AUTH CLIENTS
# ════════════════════════════════

def make_token(payload: dict) -> str:
    """Test ke liye valid JWT token banao"""
    from auth import create_token
    return create_token(payload, payload.get("role", "owner"))


@pytest.fixture
def owner_token():
    return make_token(MOCK_OWNER_TOKEN_PAYLOAD)


@pytest.fixture
def admin_token():
    return make_token(MOCK_ADMIN_TOKEN_PAYLOAD)


@pytest.fixture
def owner_client(client, owner_token):
    client.cookies.set("auth_token", owner_token)
    yield client
    client.cookies.clear()


@pytest.fixture
def admin_client(client, admin_token):
    client.cookies.set("auth_token", admin_token)
    yield client
    client.cookies.clear()