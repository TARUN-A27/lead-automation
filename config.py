# config.py

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "tarun200727",
    "database": "database lead_automation_db"
}


EMAIL_CONFIG = {
    "SMTP_SERVER": "smtp.gmail.com",
    "SMTP_PORT": 587,
    "EMAIL": "tarunflash20@gmail.com",
    "PASSWORD": "vlte qiqj ouuq gdmd"
}


APP_BASE_URL = "http://127.0.0.1:5000"


QUESTIONS = [
    {
        "id": 1,
        "key": "business_sector",
        "question": "What industry is your business in?",
        "options": ["IT", "E-commerce", "Manufacturing", "Other"]
    },
    {
        "id": 2,
        "key": "company_size",
        "question": "What is your company size?",
        "options": ["1–10", "11–50", "51–200", "200+"]
    },
    {
        "id": 3,
        "key": "urgency",
        "question": "How soon are you looking to start?",
        "options": ["Immediately", "Within 1 month", "Just exploring"]
    }
]


# -----------------------------
# LEAD SCORING CONFIG
# -----------------------------
SCORING_RULES = {
    "business_sector": {
        "IT": 3,
        "E-commerce": 3,
        "Manufacturing": 2,
        "Other": 1
    },
    "company_size": {
        "1–10": 1,
        "11–50": 2,
        "51–200": 3,
        "200+": 4
    },
    "urgency": {
        "Immediately": 4,
        "Within 1 month": 3,
        "Within 3 months": 2,
        "Just exploring": 1
    }
}

SCORE_THRESHOLDS = {
    "HOT": 8,
    "WARM": 5
}


NORMALIZATION_MAP = {
    "business_sector": {
        "it": "IT",
        "tech": "IT",
        "e-commerce": "E-commerce",
        "ecommerce": "E-commerce",
        "manufacturing": "Manufacturing",
    },

    "company_size": {
        "10-20": "11–50",
        "20-30": "11-50",
        "30-40": "11–50",
        "11-50": "11–50",
        "50-100": "51–200",
    },

    "urgency": {
        # textual
        "asap": "Immediately",
        "urgent": "Immediately",
        "immediate": "Immediately",
        "immediately": "Immediately",
        "soon": "Within 1 month",
        "exploring": "Just exploring",

        # ranges (fallback handled in code)
    }
}
