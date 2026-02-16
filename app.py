from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
import secrets

# -----------------------------
# SERVICES
# -----------------------------
from services.db_service import (
    create_lead,
    get_lead_by_email,
    get_lead_by_token,
    mark_email_verified,
    save_lead_answer,
    get_lead_answers,
    update_lead_score,
    get_lead_by_id
)

from services.ai_service import normalize_lead_input
from services.scoring_service import calculate_lead_score
from services.email_service import send_verification_email
from utils.logger import logger

from config import QUESTIONS

# -----------------------------
# APP INIT
# -----------------------------
app = Flask(__name__)
app.secret_key = "dev-secret-key"  # move to env later


# -----------------------------
# UTILS
# -----------------------------
def generate_verify_token():
    return secrets.token_urlsafe(32)


def is_logged_in():
    return "lead_id" in session


# -----------------------------
# PUBLIC PAGES
# -----------------------------
@app.route("/")
@app.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")


@app.route("/register", methods=["GET"])
def register_page():
    return render_template("register.html")


# -----------------------------
# REGISTER
# -----------------------------
@app.route("/register", methods=["POST"])
def register():
    data = request.json or {}

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"message": "All fields are required"}), 400

    if get_lead_by_email(email):
        return jsonify({"message": "Email already registered"}), 400

    password_hash = generate_password_hash(password)
    token = generate_verify_token()

    create_lead(name, email, password_hash, token)
    send_verification_email(email, token)

    logger.info("New lead registered | email=%s", email)

    return jsonify({
        "message": "Verification email sent. Please check your inbox."
    })


# -----------------------------
# VERIFY EMAIL
# -----------------------------
@app.route("/verify-email")
def verify_email():
    token = request.args.get("token")

    if not token:
        return "Invalid verification link", 400

    lead = get_lead_by_token(token)
    if not lead:
        return "Invalid or expired verification link", 400

    mark_email_verified(lead["id"])
    logger.info("Email verified | lead_id=%s", lead["id"])

    return "Email verified successfully. You can now login."


# -----------------------------
# LOGIN
# -----------------------------
@app.route("/login", methods=["POST"])
def login():
    data = request.json or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"message": "Email and password required"}), 400

    lead = get_lead_by_email(email)
    if not lead:
        return jsonify({"message": "Invalid credentials"}), 401

    if not lead["email_verified"]:
        return jsonify({"message": "Please verify your email first"}), 403

    if not check_password_hash(lead["password_hash"], password):
        return jsonify({"message": "Invalid credentials"}), 401

    # reset session
    session.clear()
    session["lead_id"] = lead["id"]

    logger.info("Login successful | lead_id=%s", lead["id"])

    return jsonify({
        "success": True,
        "message": "Login successful"
    })


# -----------------------------
# QUESTIONS PAGE
# -----------------------------
@app.route("/questions")
def questions_page():
    if not is_logged_in():
        return "Unauthorized", 401
    return render_template("questions.html")


# -----------------------------
# SUBMIT ANSWER (AI + RULE ENGINE)
# -----------------------------
@app.route("/submit-answer", methods=["POST"])
def submit_answer():
    if not is_logged_in():
        return jsonify({"error": "Unauthorized"}), 401

    data = request.json or {}
    free_text = data.get("free_text")
    manual_answers = data.get("manual_answers", {})

    extracted = {}

    # -----------------------------
    # STEP 1: AI EXTRACTION (OpenAI)
    # -----------------------------
    if free_text:
        logger.info("AI extraction started | lead_id=%s", session["lead_id"])
        extracted = normalize_lead_input(free_text)

    # -----------------------------
    # STEP 2: MANUAL FALLBACK
    # -----------------------------
    extracted.update(manual_answers)

    # -----------------------------
    # STEP 3: VALIDATION
    # -----------------------------
    required_fields = ["business_sector", "company_size", "urgency"]
    missing = [f for f in required_fields if not extracted.get(f)]

    if missing:
        logger.info(
            "Missing fields | lead_id=%s | missing=%s",
            session["lead_id"],
            missing
        )
        return jsonify({
            "fallback_required": True,
            "missing_fields": missing
        })

    # -----------------------------
    # STEP 4: SAVE ANSWERS (IDEMPOTENT)
    # -----------------------------
    for key, value in extracted.items():
        save_lead_answer(
            lead_id=session["lead_id"],
            question_key=key,
            answer=value
        )

    # -----------------------------
    # STEP 5: SCORING
    # -----------------------------
    answers = get_lead_answers(session["lead_id"])
    status, score, reason = calculate_lead_score(answers)

    update_lead_score(
        lead_id=session["lead_id"],
        lead_status=status,
        score_reason=reason
    )

    logger.info(
        "Lead qualified | lead_id=%s | status=%s | score=%s",
        session["lead_id"],
        status,
        score
    )

    return jsonify({"redirect": "/confirmation"})


# -----------------------------
# CONFIRMATION
# -----------------------------
@app.route("/confirmation")
def confirmation():
    if not is_logged_in():
        return "Unauthorized", 401

    lead = get_lead_by_id(session["lead_id"])
    answers = get_lead_answers(session["lead_id"])

    return render_template(
        "confirmation.html",
        lead=lead,
        answers=answers
    )


# -----------------------------
# LOGOUT
# -----------------------------
@app.route("/logout")
def logout():
    session.clear()
    return render_template("login.html")


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
