# services/db_service.py

import mysql.connector
from config import DB_CONFIG


# -----------------------------
# DB CONNECTION
# -----------------------------
def get_db_connection():
    return mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        database=DB_CONFIG["database"],
        autocommit=False
    )


# -----------------------------
# LEAD AUTH / PROFILE
# -----------------------------
def create_lead(name, email, password_hash, verify_token):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO leads (name, email, password_hash, email_verify_token)
        VALUES (%s, %s, %s, %s)
        """,
        (name, email, password_hash, verify_token)
    )

    conn.commit()
    lead_id = cur.lastrowid

    cur.close()
    conn.close()
    return lead_id


def get_lead_by_email(email):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT * FROM leads WHERE email=%s",
        (email,)
    )
    lead = cur.fetchone()

    cur.close()
    conn.close()
    return lead


def get_lead_by_token(token):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT * FROM leads WHERE email_verify_token=%s",
        (token,)
    )
    lead = cur.fetchone()

    cur.close()
    conn.close()
    return lead


def mark_email_verified(lead_id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE leads
        SET email_verified = TRUE,
            email_verify_token = NULL
        WHERE id = %s
        """,
        (lead_id,)
    )

    conn.commit()
    cur.close()
    conn.close()


def get_lead_by_id(lead_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT * FROM leads WHERE id=%s",
        (lead_id,)
    )
    lead = cur.fetchone()

    cur.close()
    conn.close()
    return lead


# -----------------------------
# LEAD ANSWERS (UPSERT SAFE)
# -----------------------------
def save_lead_answer(lead_id, question_key, answer):
    """
    Saves or updates a lead answer.
    Requires UNIQUE(lead_id, question_key)
    """
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO lead_answers (lead_id, question_key, answer)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
            answer = VALUES(answer)
        """,
        (lead_id, question_key, answer)
    )

    conn.commit()
    cur.close()
    conn.close()


def get_lead_answers(lead_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        """
        SELECT question_key, answer
        FROM lead_answers
        WHERE lead_id=%s
        """,
        (lead_id,)
    )

    answers = cur.fetchall()

    cur.close()
    conn.close()
    return answers


# -----------------------------
# LEAD SCORING UPDATE
# -----------------------------
def update_lead_score(lead_id, lead_status, score_reason):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE leads
        SET lead_status=%s,
            score_reason=%s
        WHERE id=%s
        """,
        (lead_status, score_reason, lead_id)
    )

    conn.commit()
    cur.close()
    conn.close()
