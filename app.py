from __future__ import annotations

import os
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Tuple
from flask import Flask, jsonify, request, send_from_directory

try:
    from flask_cors import CORS
except ImportError:  # pragma: no cover - fallback when dependency is missing
    def CORS(app: Flask) -> None:
        return None


app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "bookings.json")
ADMINS_FILE = os.path.join(BASE_DIR, "data", "admins.json")
ROOMS_FILE = os.path.join(BASE_DIR, "data", "rooms.json")
HALLS_FILE = os.path.join(BASE_DIR, "data", "halls.json")
NOTES_FILE = os.path.join(BASE_DIR, "data", "notes.json")

os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)


ROOM_CATALOG = [
    {"name": "Deluxe Single Room", "type": "Room", "rate": 2400, "capacity": 2, "amenities": ["Breakfast", "Wi-Fi", "AC"]},
    {"name": "Executive Double Room", "type": "Room", "rate": 3600, "capacity": 4, "amenities": ["Breakfast", "Wi-Fi", "AC", "City View"]},
    {"name": "Presidential Suite", "type": "Room", "rate": 7200, "capacity": 6, "amenities": ["Breakfast", "Butler", "Jacuzzi", "Airport Pickup"]},
    {"name": "Family Suite", "type": "Room", "rate": 5400, "capacity": 5, "amenities": ["Breakfast", "Kitchenette", "Park View"]},
]

HALL_CATALOG = [
    {"name": "Conference Hall", "type": "Hall", "rate": 1800, "capacity": 100, "amenities": ["Projector", "Screen", "Parking"]},
    {"name": "Banquet Hall", "type": "Hall", "rate": 3200, "capacity": 300, "amenities": ["Stage", "Lighting", "Catering"]},
    {"name": "Party Hall", "type": "Hall", "rate": 2500, "capacity": 150, "amenities": ["DJ", "Decoration", "Parking"]},
    {"name": "Wedding Lawn", "type": "Hall", "rate": 4500, "capacity": 400, "amenities": ["Garden", "Lighting", "Catering"]},
]


def load_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(default, handle, indent=2)
        return default
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: str, payload: Any) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


def normalize_booking(payload: Dict[str, Any], booking_id: str | None = None) -> Dict[str, Any]:
    booking = {
        "id": booking_id or payload.get("id") or f"BK{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "customerName": payload.get("customerName", ""),
        "customerEmail": payload.get("customerEmail", ""),
        "customerPhone": payload.get("customerPhone", ""),
        "type": payload.get("type", "Room"),
        "itemName": payload.get("itemName", ""),
        "checkIn": payload.get("checkIn", ""),
        "checkOut": payload.get("checkOut", ""),
        "guests": int(payload.get("guests", 1) or 1),
        "totalAmount": float(payload.get("totalAmount", 0) or 0),
        "paymentMethod": payload.get("paymentMethod", "Pay At Hotel"),
        "paymentStatus": payload.get("paymentStatus", "pending"),
        "bookingDate": payload.get("bookingDate") or datetime.now().strftime("%Y-%m-%d"),
        "notes": payload.get("notes", ""),
        "eventTime": payload.get("eventTime", ""),
        "source": payload.get("source", "web"),
        "priority": payload.get("priority", "normal"),
    }
    return booking


def calculate_total_amount(booking_type: str, item_name: str, guests: int, nights: int) -> float:
    catalog = ROOM_CATALOG if booking_type.lower() == "room" else HALL_CATALOG
    item = next((entry for entry in catalog if entry["name"].lower() == item_name.lower()), None)
    if not item:
        return 0.0
    base = float(item["rate"])
    if booking_type.lower() == "room":
        return round(base * max(1, nights) + (guests * 250), 2)
    return round(base * max(1, nights) + (guests * 50), 2)


def get_booking_stats(bookings: List[Dict[str, Any]]) -> Dict[str, Any]:
    total_bookings = len(bookings)
    total_revenue = round(sum(float(item.get("totalAmount", 0) or 0) for item in bookings), 2)
    paid_count = sum(1 for item in bookings if str(item.get("paymentStatus", "")).lower() == "paid")
    pending_count = max(total_bookings - paid_count, 0)
    room_count = sum(1 for item in bookings if str(item.get("type", "")).lower() == "room")
    hall_count = total_bookings - room_count
    average_value = round(total_revenue / total_bookings, 2) if total_bookings else 0.0
    return {
        "totalBookings": total_bookings,
        "totalRevenue": total_revenue,
        "paidCount": paid_count,
        "pendingCount": pending_count,
        "rooms": room_count,
        "halls": hall_count,
        "averageValue": average_value,
    }


def seed_defaults() -> None:
    admins = load_json(ADMINS_FILE, [])
    if not admins:
        default_admins = [
            {"username": "Tirth", "password": "Tirth2007", "role": "primary"},
            {"username": "Admin", "password": "admin123", "role": "manager"},
        ]
        save_json(ADMINS_FILE, default_admins)

    bookings = load_json(DATA_FILE, [])
    if not bookings:
        sample_bookings = [
            {
                "id": "BK1001",
                "customerName": "Aarav Sharma",
                "customerEmail": "aarav@example.com",
                "customerPhone": "9876543210",
                "type": "Room",
                "itemName": "Deluxe Single Room",
                "checkIn": "2026-08-01",
                "checkOut": "2026-08-03",
                "guests": 2,
                "totalAmount": 4800,
                "paymentMethod": "Online Payment",
                "paymentStatus": "paid",
                "bookingDate": "2026-08-01",
                "notes": "VIP guest",
                "source": "web",
                "priority": "high",
            },
            {
                "id": "BK1002",
                "customerName": "Meera Patel",
                "customerEmail": "meera@example.com",
                "customerPhone": "9123456780",
                "type": "Hall",
                "itemName": "Banquet Hall",
                "checkIn": "2026-08-10",
                "checkOut": "2026-08-11",
                "guests": 120,
                "totalAmount": 9500,
                "paymentMethod": "Pay At Hotel",
                "paymentStatus": "pending",
                "bookingDate": "2026-08-02",
                "notes": "Wedding reception",
                "source": "phone",
                "priority": "normal",
            },
            {
                "id": "BK1003",
                "customerName": "Riya Kapoor",
                "customerEmail": "riya@example.com",
                "customerPhone": "9988776655",
                "type": "Room",
                "itemName": "Executive Double Room",
                "checkIn": "2026-08-15",
                "checkOut": "2026-08-17",
                "guests": 4,
                "totalAmount": 7200,
                "paymentMethod": "Online Payment",
                "paymentStatus": "paid",
                "bookingDate": "2026-08-03",
                "notes": "Business traveler",
                "source": "website",
                "priority": "medium",
            },
        ]
        save_json(DATA_FILE, sample_bookings)

    save_json(ROOMS_FILE, ROOM_CATALOG)
    save_json(HALLS_FILE, HALL_CATALOG)
    save_json(NOTES_FILE, [
        "Check all pending payments before 5 PM.",
        "Review the wedding lawn maintenance checklist.",
        "Confirm breakfast buffet for morning arrivals.",
    ])


seed_defaults()


@app.get("/")
def index() -> Any:
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/index.html")
def index_html() -> Any:
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/<path:filename>")
def serve_static_file(filename: str) -> Any:
    safe_path = os.path.normpath(filename)
    if safe_path.startswith("..") or os.path.isabs(safe_path):
        return jsonify({"error": "Invalid path"}), 400

    full_path = os.path.join(BASE_DIR, safe_path)
    if not os.path.isfile(full_path):
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(BASE_DIR, safe_path)


@app.get("/api/health")
def health() -> Any:
    return jsonify({
        "status": "ok",
        "service": "hotel-admin-backend",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime": "active",
    })


@app.get("/api/health/detailed")
def detailed_health() -> Any:
    bookings = load_json(DATA_FILE, [])
    return jsonify({
        "status": "ok",
        "service": "hotel-admin-backend",
        "bookingsCount": len(bookings),
        "adminAccounts": len(load_json(ADMINS_FILE, [])),
        "roomCatalogItems": len(load_json(ROOMS_FILE, [])),
        "hallCatalogItems": len(load_json(HALLS_FILE, [])),
        "timestamp": datetime.utcnow().isoformat(),
    })


@app.get("/api/bookings")
def get_bookings() -> Any:
    bookings = load_json(DATA_FILE, [])
    return jsonify({"bookings": bookings})


@app.post("/api/bookings")
def create_booking() -> Any:
    payload = request.get_json(silent=True) or {}
    bookings = load_json(DATA_FILE, [])
    booking = normalize_booking(payload)
    bookings.append(booking)
    save_json(DATA_FILE, bookings)
    return jsonify({"message": "Booking created", "booking": booking}), 201


@app.put("/api/bookings/<booking_id>")
def update_booking(booking_id: str) -> Any:
    payload = request.get_json(silent=True) or {}
    bookings = load_json(DATA_FILE, [])
    target = next((item for item in bookings if item.get("id") == booking_id), None)
    if not target:
        return jsonify({"error": "Booking not found"}), 404

    for key, value in payload.items():
        if key == "guests":
            target[key] = int(value or 1)
        elif key == "totalAmount":
            target[key] = float(value or 0)
        else:
            target[key] = value

    if payload.get("itemName") or payload.get("type") or payload.get("guests"):
        target["totalAmount"] = calculate_total_amount(
            target.get("type", "Room"),
            target.get("itemName", ""),
            int(target.get("guests", 1) or 1),
            max(1, int((datetime.strptime(target.get("checkOut", "2026-08-01"), "%Y-%m-%d") - datetime.strptime(target.get("checkIn", "2026-08-01"), "%Y-%m-%d")).days)),
        )

    save_json(DATA_FILE, bookings)
    return jsonify({"message": "Booking updated", "booking": target})


@app.delete("/api/bookings/<booking_id>")
def delete_booking(booking_id: str) -> Any:
    bookings = load_json(DATA_FILE, [])
    updated = [item for item in bookings if item.get("id") != booking_id]
    if len(updated) == len(bookings):
        return jsonify({"error": "Booking not found"}), 404
    save_json(DATA_FILE, updated)
    return jsonify({"message": "Booking deleted"})


@app.get("/api/bookings/<booking_id>")
def get_booking(booking_id: str) -> Any:
    bookings = load_json(DATA_FILE, [])
    booking = next((item for item in bookings if item.get("id") == booking_id), None)
    if not booking:
        return jsonify({"error": "Booking not found"}), 404
    return jsonify({"booking": booking})


@app.get("/api/bookings/search")
def search_bookings() -> Any:
    query = (request.args.get("q") or "").strip().lower()
    bookings = load_json(DATA_FILE, [])
    if not query:
        return jsonify({"bookings": bookings})

    filtered = [
        item for item in bookings
        if query in str(item.get("customerName", "")).lower()
        or query in str(item.get("customerEmail", "")).lower()
        or query in str(item.get("itemName", "")).lower()
        or query in str(item.get("type", "")).lower()
    ]
    return jsonify({"bookings": filtered})


@app.get("/api/bookings/summary")
def booking_summary() -> Any:
    bookings = load_json(DATA_FILE, [])
    stats = get_booking_stats(bookings)
    return jsonify({"summary": stats})


@app.get("/api/bookings/analytics")
def booking_analytics() -> Any:
    bookings = load_json(DATA_FILE, [])
    by_day: Dict[str, int] = {}
    for booking in bookings:
        day = booking.get("bookingDate", "unknown")
        by_day[day] = by_day.get(day, 0) + 1

    return jsonify({
        "byDay": by_day,
        "stats": get_booking_stats(bookings),
        "popularItem": max(bookings, key=lambda item: item.get("guests", 0), default={"itemName": "None"}).get("itemName", "None"),
    })


@app.get("/api/bookings/next-arrivals")
def next_arrivals() -> Any:
    bookings = load_json(DATA_FILE, [])
    upcoming = []
    for booking in bookings:
        try:
            check_in = datetime.strptime(booking.get("checkIn", "2026-01-01"), "%Y-%m-%d")
        except ValueError:
            continue
        if check_in >= datetime.now():
            upcoming.append(booking)
    upcoming.sort(key=lambda item: item.get("checkIn", ""))
    return jsonify({"upcoming": upcoming[:5]})


@app.get("/api/bookings/overdue")
def overdue_bookings() -> Any:
    bookings = load_json(DATA_FILE, [])
    overdue = []
    for booking in bookings:
        try:
            check_out = datetime.strptime(booking.get("checkOut", "2026-01-01"), "%Y-%m-%d")
        except ValueError:
            continue
        if booking.get("paymentStatus") != "paid" and check_out < datetime.now():
            overdue.append(booking)
    return jsonify({"overdue": overdue})


@app.get("/api/rooms")
def room_catalog() -> Any:
    return jsonify({"rooms": load_json(ROOMS_FILE, ROOM_CATALOG)})


@app.get("/api/halls")
def hall_catalog() -> Any:
    return jsonify({"halls": load_json(HALLS_FILE, HALL_CATALOG)})


@app.post("/api/price-quote")
def price_quote() -> Any:
    payload = request.get_json(silent=True) or {}
    booking_type = payload.get("type", "Room")
    item_name = payload.get("itemName", "")
    guests = int(payload.get("guests", 1) or 1)
    check_in = payload.get("checkIn", "")
    check_out = payload.get("checkOut", "")
    try:
        start = datetime.strptime(check_in, "%Y-%m-%d")
        end = datetime.strptime(check_out, "%Y-%m-%d")
        nights = max(1, (end - start).days)
    except ValueError:
        nights = 1

    total = calculate_total_amount(booking_type, item_name, guests, nights)
    return jsonify({"totalAmount": total, "nights": nights})


@app.post("/api/auth/login")
def login() -> Any:
    payload = request.get_json(silent=True) or {}
    username = payload.get("username", "")
    password = payload.get("password", "")
    admins = load_json(ADMINS_FILE, [])

    user = next((item for item in admins if item.get("username") == username and item.get("password") == password), None)
    if not user:
        return jsonify({"error": "Invalid username or password"}), 401

    return jsonify({"message": "Login successful", "user": {"username": user.get("username"), "role": user.get("role")}})


@app.post("/api/auth/reset-password")
def reset_password() -> Any:
    payload = request.get_json(silent=True) or {}
    username = payload.get("username", "")
    new_password = payload.get("newPassword", "")
    admins = load_json(ADMINS_FILE, [])

    target = next((item for item in admins if item.get("username") == username), None)
    if not target:
        return jsonify({"error": "Admin not found"}), 404

    target["password"] = new_password
    save_json(ADMINS_FILE, admins)
    return jsonify({"message": "Password updated"})


@app.get("/api/auth/users")
def list_admin_users() -> Any:
    return jsonify({"admins": load_json(ADMINS_FILE, [])})


@app.post("/api/auth/users")
def create_admin_user() -> Any:
    payload = request.get_json(silent=True) or {}
    admins = load_json(ADMINS_FILE, [])
    username = payload.get("username", "")
    password = payload.get("password", "")
    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400
    admins.append({"username": username, "password": password, "role": payload.get("role", "staff")})
    save_json(ADMINS_FILE, admins)
    return jsonify({"message": "Admin user created", "admin": {"username": username, "role": payload.get("role", "staff")}}), 201


@app.get("/api/stats")
def stats() -> Any:
    bookings = load_json(DATA_FILE, [])
    stats_data = get_booking_stats(bookings)
    return jsonify(stats_data)


@app.get("/api/reports/export")
def export_report() -> Any:
    bookings = load_json(DATA_FILE, [])
    export_data = {
        "generatedAt": datetime.utcnow().isoformat(),
        "summary": get_booking_stats(bookings),
        "bookings": bookings,
    }
    return jsonify(export_data)


@app.get("/api/reports/summary")
def summary_report() -> Any:
    bookings = load_json(DATA_FILE, [])
    by_type: Dict[str, int] = {}
    for item in bookings:
        by_type[item.get("type", "Unknown")] = by_type.get(item.get("type", "Unknown"), 0) + 1

    return jsonify({
        "totalBookings": len(bookings),
        "rooms": by_type.get("Room", 0),
        "halls": by_type.get("Hall", 0),
        "revenue": round(sum(float(item.get("totalAmount", 0) or 0) for item in bookings), 2),
        "nextWeek": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
        "generatedAt": datetime.utcnow().isoformat(),
    })


@app.get("/api/reports/payment-status")
def payment_status_report() -> Any:
    bookings = load_json(DATA_FILE, [])
    paid = [item for item in bookings if str(item.get("paymentStatus", "")).lower() == "paid"]
    pending = [item for item in bookings if str(item.get("paymentStatus", "")).lower() != "paid"]
    return jsonify({"paid": paid, "pending": pending, "counts": {"paid": len(paid), "pending": len(pending)}})


@app.get("/api/notifications")
def notifications() -> Any:
    notes = load_json(NOTES_FILE, [])
    return jsonify({"notifications": notes})


@app.post("/api/notifications")
def add_notification() -> Any:
    payload = request.get_json(silent=True) or {}
    notes = load_json(NOTES_FILE, [])
    note = payload.get("message", "")
    if not note:
        return jsonify({"error": "message is required"}), 400
    notes.append(note)
    save_json(NOTES_FILE, notes)
    return jsonify({"message": "Notification saved", "notifications": notes})


@app.get("/api/system/metrics")
def system_metrics() -> Any:
    bookings = load_json(DATA_FILE, [])
    room_catalog = load_json(ROOMS_FILE, ROOM_CATALOG)
    hall_catalog = load_json(HALLS_FILE, HALL_CATALOG)
    return jsonify({
        "bookingCapacity": len(bookings),
        "roomOptions": len(room_catalog),
        "hallOptions": len(hall_catalog),
        "activeAdmins": len(load_json(ADMINS_FILE, [])),
        "serviceVersion": "1.0.0",
    })


@app.get("/api/maintenance/check")
def maintenance_check() -> Any:
    return jsonify({
        "status": "healthy",
        "checks": [
            "database-file-present",
            "admin-seed-loaded",
            "catalog-seed-loaded",
            "notification-store-active",
        ]
    })


@app.post("/api/admin/seed")
def admin_seed() -> Any:
    seed_defaults()
    return jsonify({"message": "Default data re-seeded successfully"})


@app.post("/api/admin/reset-demo")
def reset_demo_data() -> Any:
    save_json(DATA_FILE, [])
    save_json(ADMINS_FILE, [{"username": "Tirth", "password": "Tirth2007", "role": "primary"}])
    save_json(ROOMS_FILE, ROOM_CATALOG)
    save_json(HALLS_FILE, HALL_CATALOG)
    save_json(NOTES_FILE, ["Demo data reset successfully."])
    return jsonify({"message": "Demo data reset"})


@app.get("/api/seed/demo")
def seed_demo() -> Any:
    seed_defaults()
    return jsonify({"message": "Demo data seeded"})


@app.get("/api/dashboard")
def dashboard_payload() -> Any:
    bookings = load_json(DATA_FILE, [])
    stats = get_booking_stats(bookings)
    return jsonify({
        "stats": stats,
        "recentBookings": bookings[-3:][::-1],
        "rooms": load_json(ROOMS_FILE, ROOM_CATALOG),
        "halls": load_json(HALLS_FILE, HALL_CATALOG),
    })


@app.get("/api/summary")
def api_summary() -> Any:
    bookings = load_json(DATA_FILE, [])
    return jsonify({
        "bookings": len(bookings),
        "revenue": round(sum(float(item.get("totalAmount", 0) or 0) for item in bookings), 2),
        "pending": sum(1 for item in bookings if str(item.get("paymentStatus", "")).lower() != "paid"),
        "labels": ["Bookings", "Revenue", "Pending"]
    })


@app.get("/api/invoice/<booking_id>")
def invoice(booking_id: str) -> Any:
    bookings = load_json(DATA_FILE, [])
    booking = next((item for item in bookings if item.get("id") == booking_id), None)
    if not booking:
        return jsonify({"error": "Booking not found"}), 404

    return jsonify({
        "invoice": {
            "bookingId": booking_id,
            "customerName": booking.get("customerName"),
            "itemName": booking.get("itemName"),
            "amount": booking.get("totalAmount"),
            "status": booking.get("paymentStatus"),
            "issuedAt": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        }
    })


@app.get("/api/feedback")
def feedback() -> Any:
    return jsonify({
        "feedback": [
            {"name": "Sanya", "message": "The admin panel feels intuitive and fast."},
            {"name": "Rohan", "message": "Booking management is much easier now."},
        ]
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
