
import base64
import io
import json
import zipfile

def _decode_data_url(data_url):
    if not data_url or "," not in data_url:
        return None
    _, b64 = data_url.split(",", 1)
    try:
        return base64.b64decode(b64)
    except (ValueError, TypeError):
        return None


HEADER = [
    "participant_code", "session_code", "language", "consent_given",
    "interview_qa_json","final_feedback",
]

def _loads(raw, default):
    try:
        value = json.loads(raw) if raw else default
        return value if value is not None else default
    except (ValueError, TypeError):
        return default

def clean_conversation(conversation_raw):
    turns = _loads(conversation_raw, [])
    return [
        {"question": turn.get("question", ""), "answer": turn.get("answer", "")}
        for turn in turns
        if turn.get("question") or turn.get("answer")
    ]

def build_row(p):
    conversation = clean_conversation(p.get("conversation_json"))

    return [
        p.get("participant_code", ""),
        p.get("session_code", ""),
        p.get("language", ""),
        p.get("consent_given", ""),
        json.dumps(conversation, ensure_ascii=False),
        p.get("final_feedback", ""),
    ]
