from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()


class Message(BaseModel):
    role: str       # "user" | "bookseller"
    text: str


class ChatRequest(BaseModel):
    history: List[Message]
    message: str


class ChatResponse(BaseModel):
    reply: str
    keywords: List[str]
    should_recommend: bool


# ── Placeholder — swap the body of get_reply() for an LLM call when ready ────

STOP_WORDS = {
    "a","an","the","i","me","my","want","would","like","looking","for","book","books",
    "about","something","some","any","give","find","can","you","please","suggest",
    "read","reading","good","great","nice","set","in","is","are","was","with","and",
    "or","but","of","to","from","by","on","at","it","its","story","novel","genre",
}

GENRE_KEYWORDS = [
    "fiction","mystery","thriller","crime","romance","love","science fiction","sci-fi",
    "fantasy","magic","wizard","dragon","classic","biography","memoir","history",
    "historical","self-help","horror","adventure","poetry","dystopia","space",
]

MOOD_KEYWORDS = [
    "happy","fun","funny","light","cheerful","comedy","humor","cozy","sad","emotional",
    "moving","adventure","exciting","action","thrill","deep","philosophical","romantic",
    "scary","dark","creepy","suspense","futuristic","robot","alien",
]


def extract_keywords(text: str) -> List[str]:
    lower = text.lower()
    found = []
    for kw in GENRE_KEYWORDS + MOOD_KEYWORDS:
        if kw in lower:
            found.append(kw)
    # content words
    for word in lower.split():
        word = word.strip(".,!?\"'")
        if len(word) > 2 and word not in STOP_WORDS and word not in found:
            found.append(word)
    # bigrams
    words = lower.split()
    for i in range(len(words) - 1):
        a, b = words[i].strip(".,"), words[i+1].strip(".,")
        if a not in STOP_WORDS and b not in STOP_WORDS:
            found.append(f"{a} {b}")
    return list(dict.fromkeys(found))  # dedupe, preserve order


def rule_based_reply(history: List[Message], message: str):
    """Simple state machine — replace with LLM call when API key is available."""
    turn = len([m for m in history if m.role == "user"])
    keywords = extract_keywords(message)

    if turn == 0:
        return "Lovely! And how are you feeling today — something light and fun, or deeper and thought-provoking?", keywords, False
    if turn == 1:
        return "Perfect. Do you prefer a quick read for the weekend, or a long epic to really sink into?", keywords, False
    # turn 2+ → recommend
    return "Let me have a look through the shelves...", keywords, True


@router.post("/message", response_model=ChatResponse)
def chat_message(req: ChatRequest):
    """
    Process one chat turn and return a reply + keywords for book lookup.
    Swap rule_based_reply() for an LLM call here when ready.
    """
    reply, keywords, should_recommend = rule_based_reply(req.history, req.message)
    return ChatResponse(reply=reply, keywords=keywords, should_recommend=should_recommend)
