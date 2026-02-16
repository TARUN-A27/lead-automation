import re


def clean_text(text: str) -> str:
    if not text:
        return ""

    text = text.lower().strip()

    # normalize dashes
    text = text.replace("–", "-").replace("—", "-").replace("�", "-")

    # remove extra spaces
    text = re.sub(r"\s+", " ", text)

    return text
