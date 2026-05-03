from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user

from models import db, Admin, Opportunity

main = Blueprint("main", __name__)


# Test Route
@main.route("/")
def home():
    return {"message": "Backend running successfully"}


# Signup
@main.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    # Support both backend and common frontend key styles.
    full_name = (data.get("full_name") or data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password")

    if not full_name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    existing_user = Admin.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({"error": "Email already exists"}), 400

    hashed_pw = generate_password_hash(password)

    new_admin = Admin(
        full_name=full_name,
        email=email,
        password_hash=hashed_pw,
    )

    db.session.add(new_admin)
    db.session.commit()

    return jsonify({"message": "Signup successful"}), 201


# Login
@main.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip()
    password = data.get("password")
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = Admin.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid email or password"}), 401

    login_user(user)

    return jsonify({"message": "Login successful"}), 200


# Logout
@main.route("/api/logout", methods=["GET"])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logged out successfully"}), 200


# Get current user
@main.route("/api/me", methods=["GET"])
@login_required
def get_current_user():
    return jsonify(
        {
            "message": "Current user fetched successfully",
            "data": {
                "id": current_user.id,
                "name": current_user.full_name,
                "email": current_user.email,
            },
        }
    )


def _opportunity_to_dict(opportunity):
    return {
        "id": opportunity.id,
        "title": opportunity.title,
        "name": opportunity.title,
        "category": opportunity.category,
        "description": opportunity.description,
        "duration": opportunity.duration,
        "start_date": opportunity.start_date,
        "startDate": opportunity.start_date,
        "admin_id": opportunity.admin_id,
    }


# List opportunities for logged-in admin
@main.route("/api/opportunities", methods=["GET"])
@login_required
def list_opportunities():
    opportunities = Opportunity.query.filter_by(admin_id=current_user.id).all()
    return (
        jsonify(
            {
                "message": "Opportunities fetched successfully",
                "data": [_opportunity_to_dict(opportunity) for opportunity in opportunities],
            }
        ),
        200,
    )


# Create opportunity for logged-in admin
@main.route("/api/opportunities", methods=["POST"])
@login_required
def create_opportunity():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or data.get("name") or "").strip()
    start_date = (data.get("start_date") or data.get("startDate") or "").strip()

    required_fields = {
        "title": title,
        "category": (data.get("category") or "").strip(),
        "description": (data.get("description") or "").strip(),
        "duration": (data.get("duration") or "").strip(),
        "start_date": start_date,
    }
    missing_fields = [field for field, value in required_fields.items() if not value]

    if missing_fields:
        return jsonify({"error": f"Missing required fields: {', '.join(missing_fields)}"}), 400

    opportunity = Opportunity(
        title=title,
        category=required_fields["category"],
        description=required_fields["description"],
        duration=required_fields["duration"],
        start_date=start_date,
        admin_id=current_user.id,
    )
    db.session.add(opportunity)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Opportunity created successfully",
                "data": _opportunity_to_dict(opportunity),
            }
        ),
        201,
    )


# Get one opportunity if owned by logged-in admin
@main.route("/api/opportunities/<int:opportunity_id>", methods=["GET"])
@login_required
def get_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(
        id=opportunity_id, admin_id=current_user.id
    ).first()
    if not opportunity:
        return jsonify({"error": "Opportunity not found"}), 404

    return (
        jsonify(
            {
                "message": "Opportunity fetched successfully",
                "data": _opportunity_to_dict(opportunity),
            }
        ),
        200,
    )


# Update one opportunity if owned by logged-in admin
@main.route("/api/opportunities/<int:opportunity_id>", methods=["PUT"])
@login_required
def update_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(
        id=opportunity_id, admin_id=current_user.id
    ).first()
    if not opportunity:
        return jsonify({"error": "Opportunity not found"}), 404

    data = request.get_json(silent=True) or {}
    field_updates = {
        "title": (data.get("title") or data.get("name") or "").strip(),
        "category": (data.get("category") or "").strip(),
        "description": (data.get("description") or "").strip(),
        "duration": (data.get("duration") or "").strip(),
        "start_date": (data.get("start_date") or data.get("startDate") or "").strip(),
    }
    if not any(field_updates.values()):
        return jsonify({"error": "At least one field is required to update"}), 400

    for field, value in field_updates.items():
        if value:
            setattr(opportunity, field, value)

    db.session.commit()
    return (
        jsonify(
            {
                "message": "Opportunity updated successfully",
                "data": _opportunity_to_dict(opportunity),
            }
        ),
        200,
    )


# Delete one opportunity if owned by logged-in admin
@main.route("/api/opportunities/<int:opportunity_id>", methods=["DELETE"])
@login_required
def delete_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(
        id=opportunity_id, admin_id=current_user.id
    ).first()
    if not opportunity:
        return jsonify({"error": "Opportunity not found"}), 404

    db.session.delete(opportunity)
    db.session.commit()
    return jsonify({"message": "Opportunity deleted successfully"}), 200