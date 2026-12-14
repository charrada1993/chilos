"""
CHILO'S MONASTIR — Smart Menu
=============================

A read-only digital menu (QR Code based) for the restaurant CHILO'S in Monastir,
Tunisia. Customers browse categories, dishes, photos and prices — nothing else.

Deliberately NOT implemented (by design):
    * online ordering / cart / checkout / payment
    * delivery / table reservation / any purchase request

Backend  : Python + Flask + REST API + SQLite
Frontend : HTML5 / CSS3 / Vanilla JavaScript (served by this app)

Run:  python app.py   (then open http://localhost:5000)
"""
import os
import re
import uuid
import sqlite3
import secrets
from functools import wraps
from urllib.parse import quote

from flask import (
    Flask, g, jsonify, render_template, request, session,
    redirect, url_for,
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from config import Config

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    register_db(app)
    register_routes(app)
    register_cli(app)

    with app.app_context():
        init_db()

    return app


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app_config("DATABASE"),
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def current_app_config(key):
    from flask import current_app
    return current_app.config[key]


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def register_db(app):
    app.teardown_appcontext(close_db)


SCHEMA = """
CREATE TABLE IF NOT EXISTS admins (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    slug               TEXT UNIQUE NOT NULL,
    name_fr            TEXT NOT NULL,
    name_ar            TEXT,
    name_en            TEXT,
    icon               TEXT,
    sort_order         INTEGER DEFAULT 0,
    needs_verification INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS products (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id    INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    name_fr        TEXT NOT NULL,
    name_ar        TEXT,
    name_en        TEXT,
    description_fr TEXT,
    description_ar TEXT,
    description_en TEXT,
    price          REAL NOT NULL DEFAULT 0,
    image          TEXT,
    available      INTEGER DEFAULT 1,
    uncertain      INTEGER DEFAULT 0,
    sort_order     INTEGER DEFAULT 0,
    created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
"""


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    if db.execute("SELECT COUNT(*) AS n FROM categories").fetchone()["n"] == 0:
        seed_database(db)
    if db.execute("SELECT COUNT(*) AS n FROM admins").fetchone()["n"] == 0:
        create_default_admin(db)
    db.commit()


# ---------------------------------------------------------------------------
# Seed data — transcribed from the supplied CHILO'S menu image.
# Prices are in Tunisian Dinars (DT).
# Descriptions are intentionally left empty: they were NOT visible on the
# source image, so we do not invent them. The administrator can fill them in.
# ---------------------------------------------------------------------------


def _img(prompt, size="square"):
    """Build an image URL for a dish illustration (replaceable from the admin)."""
    return ("https://coresg-normal.trae.ai/api/ide/v1/text_to_image"
            "?prompt=" + quote(prompt) + "&image_size=" + size)


CATEGORIES_SEED = [
    {"slug": "sandwichs", "name_fr": "Sandwichs", "name_ar": "ساندويتشات",
     "name_en": "Sandwiches", "icon": "sandwich", "sort_order": 1, "needs_verification": 0},
    {"slug": "plats", "name_fr": "Plats", "name_ar": "أطباق",
     "name_en": "Plates", "icon": "plate", "sort_order": 2, "needs_verification": 0},
    {"slug": "supplements", "name_fr": "Suppléments", "name_ar": "إضافات",
     "name_en": "Extras", "icon": "skewer", "sort_order": 3, "needs_verification": 0},
    {"slug": "supplements-fromage", "name_fr": "Suppléments Fromage",
     "name_ar": "إضافات الجبن", "name_en": "Cheese Extras", "icon": "cheese",
     "sort_order": 4, "needs_verification": 0},
    {"slug": "boissons", "name_fr": "Boissons", "name_ar": "مشروبات",
     "name_en": "Drinks", "icon": "drink", "sort_order": 5, "needs_verification": 1},
]

PRODUCTS_SEED = [
    # --- Sandwichs ---------------------------------------------------------
    {"category": "sandwichs", "name_fr": "Chawarma", "name_ar": "شاورما", "name_en": "Shawarma",
     "price": 10.9,
     "image": "/static/images/sandwichs/chawarma.jpg"},
    {"category": "sandwichs", "name_fr": "Chich Taouk", "name_ar": "شيش طاووق", "name_en": "Shish Taouk",
     "price": 10.9,
     "image": "/static/images/sandwichs/chich-taouk.jpg"},
    {"category": "sandwichs", "name_fr": "Kebab Poulet", "name_ar": "كباب دجاج", "name_en": "Chicken Kebab",
     "price": 10.9,
     "image": "/static/images/sandwichs/kebab-poulet.jpg"},
    {"category": "sandwichs", "name_fr": "Escalope Panée", "name_ar": "اسكالوب بالبقسماط",
     "name_en": "Breaded Escalope", "price": 11.5,
     "image": "/static/images/sandwichs/escalope-panee.jpg"},
    {"category": "sandwichs", "name_fr": "Kebab Viande", "name_ar": "كباب لحم", "name_en": "Meat Kebab",
     "price": 12.5,
     "image": _img("beef kebab wrap sandwich, grilled minced meat skewer with onions and sauce, "
                   "dark moody background, professional food photography")},

    # --- Plats -------------------------------------------------------------
    {"category": "plats", "name_fr": "Chawarma", "name_ar": "شاورما", "name_en": "Shawarma",
     "price": 19.9,
     "image": "/static/images/plats/chawarma.jpg"},
    {"category": "plats", "name_fr": "Chich Taouk", "name_ar": "شيش طاووق", "name_en": "Shish Taouk",
     "price": 19.9,
     "image": "/static/images/plats/chich-taouk.jpg"},
    {"category": "plats", "name_fr": "Kebab Poulet", "name_ar": "كباب دجاج", "name_en": "Chicken Kebab",
     "price": 19.9,
     "image": "/static/images/plats/kebab-poulet.jpg"},
    {"category": "plats", "name_fr": "Escalope Crispy", "name_ar": "اسكالوب كريسبي",
     "name_en": "Crispy Escalope", "price": 23.0,
     "image": "/static/images/plats/escalope-crispy.jpg"},
    {"category": "plats", "name_fr": "Kebab Viande", "name_ar": "كباب لحم", "name_en": "Meat Kebab",
     "price": 23.9,
     "image": "/static/images/plats/kebab-viande.jpg"},
    {"category": "plats", "name_fr": "Plat Chilo's", "name_ar": "طبق شيلوز", "name_en": "Chilo's Plate",
     "price": 25.0,
     "image": "/static/images/plats/chilos-plate.jpg"},

    # --- Suppléments -------------------------------------------------------
    {"category": "supplements", "name_fr": "Brochette Kebab Viande", "name_ar": "سيخ كباب لحم",
     "name_en": "Meat Kebab Skewer", "price": 8.0,
     "image": _img("single grilled beef kebab skewer on a dark plate, professional food photography")},
    {"category": "supplements", "name_fr": "Brochette Chich Taouk", "name_ar": "سيخ شيش طاووق",
     "name_en": "Shish Taouk Skewer", "price": 6.0,
     "image": _img("single grilled chicken shish taouk skewer, dark background, professional food photography")},
    {"category": "supplements", "name_fr": "Brochette Kebab Poulet", "name_ar": "سيخ كباب دجاج",
     "name_en": "Chicken Kebab Skewer", "price": 6.0,
     "image": _img("single grilled chicken kebab skewer, dark background, professional food photography")},
    {"category": "supplements", "name_fr": "Chawarma", "name_ar": "شاورما", "name_en": "Shawarma",
     "price": 6.0,
     "image": _img("portion of sliced chicken shawarma meat on a small plate, "
                   "dark background, professional food photography")},
    {"category": "supplements", "name_fr": "Escalope Crispy", "name_ar": "اسكالوب كريسبي",
     "name_en": "Crispy Escalope", "price": 6.0,
     "image": _img("crispy fried breaded chicken escalope piece on a plate, "
                   "dark background, professional food photography")},

    # --- Suppléments Fromage ----------------------------------------------
    {"category": "supplements-fromage", "name_fr": "Mozzarella", "name_ar": "موزاريلا",
     "name_en": "Mozzarella", "price": 3.0,
     "image": _img("shredded mozzarella cheese in a small bowl, dark background, "
                   "professional food photography")},
    {"category": "supplements-fromage", "name_fr": "Raclette Fumée", "name_ar": "راكليت مدخّن",
     "name_en": "Smoked Raclette", "price": 4.0,
     "image": _img("slices of smoked raclette cheese stacked, dark background, "
                   "professional food photography")},
    {"category": "supplements-fromage", "name_fr": "Portion Frites (Crinkle)",
     "name_ar": "حصة بطاطس (كرينكل)", "name_en": "Fries Portion (Crinkle)", "price": 5.0,
     "image": _img("portion of crinkle cut french fries in a basket, dark background, "
                   "professional food photography")},

    # --- Boissons ----------------------------------------------------------
    {"category": "boissons", "name_fr": "Eau 0.5L", "name_ar": "ماء 0.5 لتر", "name_en": "Water 0.5L",
     "price": 1.0,
     "image": _img("bottle of still mineral water 0.5 liter on dark background, product photography")},
    {"category": "boissons", "name_fr": "Canette", "name_ar": "مشروب معلّب", "name_en": "Canned Soda",
     "price": 2.0, "uncertain": 1,
     "image": _img("cold soda can with condensation on dark background, product photography")},
]

SETTINGS_SEED = {
    "restaurant_name": "CHILO'S",
    "restaurant_city": "MONASTIR",
    "tagline_fr": "Saveurs orientales • Feu de bois",
    "tagline_ar": "مذاق شرقي • على الحطب",
    "tagline_en": "Oriental flavours • Wood fire",
    "welcome_fr": "Bienvenue chez CHILO'S. Découvrez nos sandwichs, plats et suppléments.",
    "welcome_ar": "مرحباً بكم في شيلوز. اكتشفوا ساندويتشاتنا وأطباقنا وإضافاتنا.",
    "welcome_en": "Welcome to CHILO'S. Discover our sandwiches, plates and extras.",
    "instagram": "https://www.instagram.com/chilos.monastir/",
    "phone": "+216 XX XXX XXX",
    "address": "Monastir, Tunisie",
    "logo": "",
    "hero_image": "/static/images/hero.jpg",
    "public_base_url": Config.PUBLIC_BASE_URL,
    "currency": "DT",
    "verification_note": (
        "La partie basse du menu d'origine était partiellement masquée. "
        "Vérifiez la catégorie Boissons et le contenu marqué « à vérifier »."
    ),
}


def seed_database(db):
    for cat in CATEGORIES_SEED:
        db.execute(
            "INSERT INTO categories (slug, name_fr, name_ar, name_en, icon, sort_order, "
            "needs_verification) VALUES (?,?,?,?,?,?,?)",
            (cat["slug"], cat["name_fr"], cat["name_ar"], cat["name_en"],
             cat["icon"], cat["sort_order"], cat["needs_verification"]),
        )
    slugs = {row["slug"]: row["id"]
             for row in db.execute("SELECT id, slug FROM categories").fetchall()}

    counters = {}
    for prod in PRODUCTS_SEED:
        cid = slugs[prod["category"]]
        counters[cid] = counters.get(cid, 0) + 1
        db.execute(
            "INSERT INTO products (category_id, name_fr, name_ar, name_en, description_fr, "
            "description_ar, description_en, price, image, available, uncertain, sort_order) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, prod["name_fr"], prod.get("name_ar"), prod.get("name_en"),
             "", "", "", prod["price"], prod.get("image"),
             1, prod.get("uncertain", 0), counters[cid]),
        )

    for key, value in SETTINGS_SEED.items():
        db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?,?)", (key, value))


def create_default_admin(db):
    db.execute(
        "INSERT INTO admins (username, password_hash) VALUES (?,?)",
        (Config.DEFAULT_ADMIN_USERNAME,
         generate_password_hash(Config.DEFAULT_ADMIN_PASSWORD)),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def get_settings():
    rows = get_db().execute("SELECT key, value FROM settings").fetchall()
    return {row["key"]: row["value"] for row in rows}


def set_setting(key, value):
    get_db().execute(
        "INSERT INTO settings (key, value) VALUES (?,?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def serialize_product(row):
    return {
        "id": row["id"],
        "category_id": row["category_id"],
        "name": {"fr": row["name_fr"], "ar": row["name_ar"], "en": row["name_en"]},
        "description": {"fr": row["description_fr"], "ar": row["description_ar"],
                        "en": row["description_en"]},
        "price": row["price"],
        "image": row["image"] or "",
        "available": bool(row["available"]),
        "uncertain": bool(row["uncertain"]),
        "sort_order": row["sort_order"],
    }


def serialize_category(row, products=None):
    data = {
        "id": row["id"],
        "slug": row["slug"],
        "name": {"fr": row["name_fr"], "ar": row["name_ar"], "en": row["name_en"]},
        "icon": row["icon"] or "",
        "sort_order": row["sort_order"],
        "needs_verification": bool(row["needs_verification"]),
    }
    if products is not None:
        data["products"] = products
    return data


def get_menu_payload():
    db = get_db()
    cats = db.execute("SELECT * FROM categories ORDER BY sort_order, id").fetchall()
    prods = db.execute("SELECT * FROM products ORDER BY category_id, sort_order, id").fetchall()
    by_cat = {}
    for p in prods:
        by_cat.setdefault(p["category_id"], []).append(serialize_product(p))
    return {
        "settings": get_settings(),
        "categories": [serialize_category(c, by_cat.get(c["id"], [])) for c in cats],
    }


def is_valid_price(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v < 0 or v > 100000:
        return None
    return round(v, 3)


def allowed_file(filename):
    return ("." in filename and
            filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS)


def save_upload(file_storage):
    """Validate and store an uploaded image. Returns the public URL path."""
    if not file_storage or file_storage.filename == "":
        raise ValueError("Aucun fichier fourni.")
    if not allowed_file(file_storage.filename):
        raise ValueError("Format d'image non autorisé (png, jpg, jpeg, webp, gif).")
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    safe = secure_filename(file_storage.filename) or "image"
    unique = f"{uuid.uuid4().hex}_{safe.rsplit('.', 1)[0][:40]}.{ext}"
    dest = os.path.join(Config.UPLOAD_FOLDER, unique)
    file_storage.save(dest)
    return f"/static/uploads/{unique}"


# ---------------------------------------------------------------------------
# Authentication / CSRF
# ---------------------------------------------------------------------------


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            return jsonify({"error": "Authentification requise."}), 401
        if request.method in ("POST", "PUT", "DELETE", "PATCH"):
            token = request.headers.get("X-CSRF-Token", "")
            if not token or token != session.get("csrf"):
                return jsonify({"error": "Jeton CSRF invalide."}), 403
        return fn(*args, **kwargs)
    return wrapper


def ensure_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


def register_routes(app):

    # ---- Pages ----------------------------------------------------------
    @app.route("/")
    def index():
        return render_template("index.html", settings=get_settings())

    @app.route("/admin")
    def admin_entry():
        if session.get("admin_id"):
            return redirect(url_for("admin_dashboard"))
        return render_template("admin_login.html")

    @app.route("/admin/dashboard")
    def admin_dashboard():
        if not session.get("admin_id"):
            return redirect(url_for("admin_entry"))
        return render_template("admin_dashboard.html")

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    # ---- Public API -----------------------------------------------------
    @app.route("/api/menu")
    def api_menu():
        return jsonify(get_menu_payload())

    @app.route("/api/product/<int:product_id>")
    def api_product(product_id):
        row = get_db().execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            return jsonify({"error": "Produit introuvable."}), 404
        return jsonify(serialize_product(row))

    # ---- Auth API -------------------------------------------------------
    @app.route("/api/login", methods=["POST"])
    def api_login():
        data = request.get_json(silent=True) or {}
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""
        if not username or not password:
            return jsonify({"error": "Identifiants requis."}), 400

        row = get_db().execute(
            "SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        if row is None or not check_password_hash(row["password_hash"], password):
            return jsonify({"error": "Identifiant ou mot de passe incorrect."}), 401

        session.clear()
        session["admin_id"] = row["id"]
        session["admin_username"] = row["username"]
        session["csrf"] = secrets.token_hex(16)
        return jsonify({"ok": True, "username": row["username"], "csrf": session["csrf"]})

    @app.route("/api/logout", methods=["POST"])
    def api_logout():
        session.clear()
        return jsonify({"ok": True})

    @app.route("/api/admin/session")
    def api_admin_session():
        if not session.get("admin_id"):
            return jsonify({"authenticated": False}), 200
        return jsonify({
            "authenticated": True,
            "username": session.get("admin_username"),
            "csrf": ensure_csrf(),
        })

    # ---- Admin API : products ------------------------------------------
    @app.route("/api/admin/products", methods=["GET"])
    @admin_required
    def admin_list_products():
        return jsonify(get_menu_payload())

    @app.route("/api/admin/products", methods=["POST"])
    @admin_required
    def admin_create_product():
        data = request.get_json(silent=True) or {}
        name_fr = (data.get("name_fr") or "").strip()
        if not name_fr:
            return jsonify({"error": "Le nom (FR) est obligatoire."}), 400
        price = is_valid_price(data.get("price"))
        if price is None:
            return jsonify({"error": "Prix invalide."}), 400
        cid = data.get("category_id")
        exists = get_db().execute("SELECT 1 FROM categories WHERE id = ?", (cid,)).fetchone()
        if not exists:
            return jsonify({"error": "Catégorie invalide."}), 400

        db = get_db()
        order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS o FROM products "
                           "WHERE category_id = ?", (cid,)).fetchone()["o"]
        cur = db.execute(
            "INSERT INTO products (category_id, name_fr, name_ar, name_en, description_fr, "
            "description_ar, description_en, price, image, available, uncertain, sort_order) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, name_fr, data.get("name_ar", ""), data.get("name_en", ""),
             data.get("description_fr", ""), data.get("description_ar", ""),
             data.get("description_en", ""), price, data.get("image", ""),
             1 if data.get("available", True) else 0,
             1 if data.get("uncertain", False) else 0, order),
        )
        db.commit()
        row = db.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(serialize_product(row)), 201

    @app.route("/api/admin/products/<int:product_id>", methods=["PUT"])
    @admin_required
    def admin_update_product(product_id):
        db = get_db()
        row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            return jsonify({"error": "Produit introuvable."}), 404
        data = request.get_json(silent=True) or {}

        name_fr = (data.get("name_fr", row["name_fr"]) or "").strip()
        if not name_fr:
            return jsonify({"error": "Le nom (FR) est obligatoire."}), 400
        price = is_valid_price(data.get("price", row["price"]))
        if price is None:
            return jsonify({"error": "Prix invalide."}), 400

        cid = data.get("category_id", row["category_id"])
        if not db.execute("SELECT 1 FROM categories WHERE id = ?", (cid,)).fetchone():
            return jsonify({"error": "Catégorie invalide."}), 400

        db.execute(
            "UPDATE products SET category_id=?, name_fr=?, name_ar=?, name_en=?, "
            "description_fr=?, description_ar=?, description_en=?, price=?, image=?, "
            "available=?, uncertain=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (cid,
             name_fr,
             data.get("name_ar", row["name_ar"]),
             data.get("name_en", row["name_en"]),
             data.get("description_fr", row["description_fr"]),
             data.get("description_ar", row["description_ar"]),
             data.get("description_en", row["description_en"]),
             price,
             data.get("image", row["image"]),
             1 if data.get("available", bool(row["available"])) else 0,
             1 if data.get("uncertain", bool(row["uncertain"])) else 0,
             product_id),
        )
        db.commit()
        updated = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return jsonify(serialize_product(updated))

    @app.route("/api/admin/products/<int:product_id>", methods=["DELETE"])
    @admin_required
    def admin_delete_product(product_id):
        db = get_db()
        row = db.execute("SELECT 1 FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            return jsonify({"error": "Produit introuvable."}), 404
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))
        db.commit()
        return jsonify({"ok": True})

    # ---- Admin API : categories ----------------------------------------
    @app.route("/api/admin/categories", methods=["POST"])
    @admin_required
    def admin_create_category():
        data = request.get_json(silent=True) or {}
        name_fr = (data.get("name_fr") or "").strip()
        if not name_fr:
            return jsonify({"error": "Le nom (FR) de la catégorie est obligatoire."}), 400
        slug = (data.get("slug") or name_fr).strip().lower()
        slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-") or f"cat-{uuid.uuid4().hex[:6]}"

        db = get_db()
        if db.execute("SELECT 1 FROM categories WHERE slug = ?", (slug,)).fetchone():
            slug = f"{slug}-{uuid.uuid4().hex[:4]}"
        order = db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS o "
                           "FROM categories").fetchone()["o"]
        cur = db.execute(
            "INSERT INTO categories (slug, name_fr, name_ar, name_en, icon, sort_order, "
            "needs_verification) VALUES (?,?,?,?,?,?,?)",
            (slug, name_fr, data.get("name_ar", ""), data.get("name_en", ""),
             data.get("icon", ""), order,
             1 if data.get("needs_verification", False) else 0),
        )
        db.commit()
        row = db.execute("SELECT * FROM categories WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(serialize_category(row, [])), 201

    @app.route("/api/admin/categories/<int:category_id>", methods=["PUT"])
    @admin_required
    def admin_update_category(category_id):
        db = get_db()
        row = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            return jsonify({"error": "Catégorie introuvable."}), 404
        data = request.get_json(silent=True) or {}
        name_fr = (data.get("name_fr", row["name_fr"]) or "").strip()
        if not name_fr:
            return jsonify({"error": "Le nom (FR) de la catégorie est obligatoire."}), 400
        db.execute(
            "UPDATE categories SET name_fr=?, name_ar=?, name_en=?, icon=?, sort_order=?, "
            "needs_verification=? WHERE id=?",
            (name_fr,
             data.get("name_ar", row["name_ar"]),
             data.get("name_en", row["name_en"]),
             data.get("icon", row["icon"]),
             data.get("sort_order", row["sort_order"]),
             1 if data.get("needs_verification", bool(row["needs_verification"])) else 0,
             category_id),
        )
        db.commit()
        updated = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
        return jsonify(serialize_category(updated, []))

    @app.route("/api/admin/categories/<int:category_id>", methods=["DELETE"])
    @admin_required
    def admin_delete_category(category_id):
        db = get_db()
        row = db.execute("SELECT 1 FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            return jsonify({"error": "Catégorie introuvable."}), 404
        count = db.execute("SELECT COUNT(*) AS n FROM products WHERE category_id = ?",
                           (category_id,)).fetchone()["n"]
        if count > 0:
            return jsonify({"error": "Impossible : la catégorie contient encore des produits. "
                                     "Déplacez ou supprimez-les d'abord."}), 400
        db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        db.commit()
        return jsonify({"ok": True})

    # ---- Admin API : settings ------------------------------------------
    @app.route("/api/admin/settings", methods=["GET"])
    @admin_required
    def admin_get_settings():
        return jsonify(get_settings())

    @app.route("/api/admin/settings", methods=["PUT"])
    @admin_required
    def admin_update_settings():
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return jsonify({"error": "Format invalide."}), 400
        allowed_keys = set(SETTINGS_SEED.keys()) | {"public_base_url"}
        db = get_db()
        for key, value in data.items():
            if key in allowed_keys:
                set_setting(key, str(value) if value is not None else "")
        db.commit()
        return jsonify(get_settings())

    # ---- Admin API : password ------------------------------------------
    @app.route("/api/admin/password", methods=["POST"])
    @admin_required
    def admin_change_password():
        data = request.get_json(silent=True) or {}
        current = data.get("current_password") or ""
        new = data.get("new_password") or ""
        if len(new) < 8:
            return jsonify({"error": "Le nouveau mot de passe doit contenir au moins 8 caractères."}), 400
        db = get_db()
        row = db.execute("SELECT * FROM admins WHERE id = ?", (session["admin_id"],)).fetchone()
        if row is None or not check_password_hash(row["password_hash"], current):
            return jsonify({"error": "Mot de passe actuel incorrect."}), 400
        db.execute("UPDATE admins SET password_hash = ? WHERE id = ?",
                   (generate_password_hash(new), row["id"]))
        db.commit()
        return jsonify({"ok": True})

    # ---- Admin API : image upload --------------------------------------
    @app.route("/api/admin/upload", methods=["POST"])
    @admin_required
    def admin_upload():
        if "file" not in request.files:
            return jsonify({"error": "Aucun fichier fourni."}), 400
        try:
            url = save_upload(request.files["file"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify({"url": url})

    # ---- Admin API : QR code -------------------------------------------
    @app.route("/api/admin/qr", methods=["POST"])
    @admin_required
    def admin_regenerate_qr():
        data = request.get_json(silent=True) or {}
        url = (data.get("url") or get_settings().get("public_base_url")
               or Config.PUBLIC_BASE_URL).strip()
        try:
            path = generate_qr_image(url)
        except Exception as exc:  # pragma: no cover
            return jsonify({"error": f"Erreur de génération: {exc}"}), 500
        return jsonify({"ok": True, "url": url, "path": path})

    # ---- Error handlers -------------------------------------------------
    @app.errorhandler(413)
    def too_large(e):
        return jsonify({"error": "Image trop lourde (5 Mo maximum)."}), 413

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Ressource introuvable."}), 404
        return render_template("index.html", settings=get_settings()), 404


# ---------------------------------------------------------------------------
# QR Code generation
# ---------------------------------------------------------------------------


def _make_qr_image(url, box_size=12, border=3):
    """Return a PIL image of a QR Code encoding ``url``."""
    import qrcode  # lazy import so the app can boot without the optional dep

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)
    return qr.make_image(fill_color="#111111", back_color="white").convert("RGB")


def generate_qr_image(url):
    """Generate the menu QR Code and store it in static/images + qr_codes."""
    img = _make_qr_image(url, box_size=12, border=3)

    app_dir = Config.BASE_DIR
    out_dir = os.path.join(app_dir, "qr_codes")
    os.makedirs(out_dir, exist_ok=True)
    targets = [
        os.path.join(out_dir, "chilos_qr.png"),
        os.path.join(app_dir, "static", "images", "chilos_qr.png"),
    ]
    for t in targets:
        img.save(t)
    return "/static/images/chilos_qr.png"


def _load_font(size, bold=True):
    """Best-effort font loader with graceful fallback."""
    from PIL import ImageFont
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ] if bold else [
        "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _spaced(text, gap=" "):
    return gap.join(list(text))


def generate_table_tent(url):
    """Render a branded, printable QR table tent (A6 portrait, 150 dpi)."""
    from PIL import Image, ImageDraw

    W, H = 1050, 1480
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    # Outer border
    draw.rounded_rectangle([28, 28, W - 28, H - 28], radius=40,
                           outline="#e11d2a", width=8)

    # Brand
    title = _load_font(150)
    sub = _load_font(38)
    script = _load_font(46, bold=False)
    cta = _load_font(52)
    small = _load_font(30, bold=False)

    def center(text, font, y, fill="#111111"):
        bbox = draw.textbbox((0, 0), text, font=font)
        draw.text(((W - (bbox[2] - bbox[0])) / 2 - bbox[0], y), text, font=font, fill=fill)

    center("CHILO'S", title, 70)
    center(_spaced("MONASTIR"), sub, 240, "#e11d2a")
    center(_spaced("SAVEURS ORIENTALES", "  "), small, 300, "#666666")

    # QR
    qr = _make_qr_image(url, box_size=12, border=2).resize((620, 620), Image.NEAREST)
    qr_x = (W - 620) // 2
    draw.rounded_rectangle([qr_x - 20, 400, qr_x + 640, 1040], radius=24, fill="#f6f6f6")
    img.paste(qr, (qr_x, 410))

    center("Scannez pour découvrir notre menu", cta, 1110)
    center("Scan to discover our menu", small, 1185, "#666666")
    center(_spaced("@chilos.monastir", " "), script, 1290, "#e11d2a")

    out_dir = os.path.join(Config.BASE_DIR, "qr_codes")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "chilos_table_tent.png")
    img.save(path)
    return path


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


def register_cli(app):
    @app.cli.command("init-db")
    def cli_init_db():
        """Create the database and seed the CHILO'S menu."""
        init_db()
        print("Base de données initialisée.")

    @app.cli.command("set-password")
    def cli_set_password():
        """Update the administrator password (interactive)."""
        username = input("Nom d'utilisateur [admin]: ").strip() or "admin"
        password = input("Nouveau mot de passe: ").strip()
        if len(password) < 8:
            print("Mot de passe trop court (8 caractères minimum).")
            return
        db = get_db()
        row = db.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        if row is None:
            db.execute("INSERT INTO admins (username, password_hash) VALUES (?,?)",
                       (username, generate_password_hash(password)))
        else:
            db.execute("UPDATE admins SET password_hash = ? WHERE username = ?",
                       (generate_password_hash(password), username))
        db.commit()
        print(f"Mot de passe mis à jour pour « {username} ».")

    @app.cli.command("qr")
    def cli_qr():
        """Generate the QR Code PNG and the printable table tent."""
        from config import Config as C
        url = C.PUBLIC_BASE_URL
        path = generate_qr_image(url)
        tent = generate_table_tent(url)
        print(f"QR Code généré ({url}) -> {path}")
        print(f"Chevalet de table imprimable -> {tent}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
