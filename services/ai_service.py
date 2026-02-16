# services/ai_service.py

import os
import json
from openai import OpenAI
from utils.logger import logger

# Initialize OpenAI client
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

SYSTEM_PROMPT = """
You are a lead qualification assistant.

Extract the following fields from user input:
- business_sector
- company_size
- urgency

Rules:
- Return ONLY valid JSON
- Do not add explanations
- If a field is missing, set it to null

Examples:
{
  "business_sector": "IT",
  "company_size": "11-50",
  "urgency": "Within 1 month"
}
"""


def normalize_lead_input(text: str) -> dict:
    """
    Uses LLM to extract structured lead info from free text.
    """
    logger.info("LLM extraction started")

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",  # stable + cheap
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text}
            ],
            temperature=0,  # IMPORTANT: deterministic
        )

        content = response.choices[0].message.content.strip()

        logger.info("LLM raw response: %s", content)

        data = json.loads(content)

        # Safety filter
        return {
            "business_sector": data.get("business_sector"),
            "company_size": data.get("company_size"),
            "urgency": data.get("urgency")
        }

    except Exception as e:
        logger.error("LLM extraction failed: %s", str(e))
        return {}
