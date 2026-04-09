import json
import asyncio
import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from vectorstore import semantic_search
import random

router = APIRouter()

OLLAMA_URL   = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.2"

# ── Hardcoded follow-up questions (no LLM needed) ─────────────────────────────
# Asking a local LLM to rephrase "what genre do you want?" adds 2-5s of latency
# for zero benefit. These are warm, varied, and instant.

CATEGORY_QUESTIONS = [
    "What kind of books do you usually enjoy? Fiction, mystery, fantasy, romance, history, politics, sci-fi...?",
    "Great! What genre are you in the mood for — fiction, thriller, romance, fantasy, politics, biography?",
    "What's your go-to genre? Fiction, mystery, sci-fi, history, politics, self-help, something else?",
]
LENGTH_QUESTIONS = [
    "Are you after a quick weekend read, or something longer you can really sink into?",
    "Short and snappy, or a big book you can live in for a while?",
    "Do you want something you can finish in a few days, or a longer epic?",
]
VIBE_QUESTIONS = [
    "And what mood are you in — funny and light, gripping and tense, romantic, dark, uplifting?",
    "What kind of feeling do you want from it — fun and easy, thought-provoking, emotional, cozy?",
    "Last one — what's the vibe? Light and funny, sad and moving, exciting, romantic, something else?",
]

FOUND_LINES = [
    "Here's what I found for you:",
    "These should be right up your alley:",
    "I think you'll enjoy these:",
    "Here are my picks:",
]
NOT_FOUND_LINES = [
    "Hmm, I couldn't find a great match for that in our catalog. Want to try a different genre or mood?",
    "I don't have anything that fits perfectly — shall we try a different category or vibe?",
]

# ── Deterministic state extraction ────────────────────────────────────────────

CATEGORY_KEYWORDS = {
    "Science Fiction": ["science fiction", "sci-fi", "scifi", "space", "dystopia", "futuristic", "alien", "robot"],
    "Fiction":         ["fiction", "novel", "literary"],
    "History":         ["history", "historical", "war", "ancient", "medieval"],
    "Science":         ["science", "biology", "physics", "chemistry", "nature", "scientific"],
    "Politics":        ["politics", "political", "government", "democracy", "policy", "election", "diplomacy", "geopolitics"],
    "Fantasy":         ["fantasy", "magic", "wizard", "dragon", "mythical", "fairy", "enchanted"],
    "Mystery":         ["mystery", "detective", "crime", "thriller", "whodunit", "noir", "suspense"],
    "Romance":         ["romance", "romantic", "love story"],
    "Biography":       ["biography", "memoir", "autobiography", "true story"],
    "Self-Help":       ["self-help", "self help", "motivation", "productivity", "mindset"],
    "Horror":          ["horror", "scary", "ghost", "supernatural", "creepy"],
    "Adventure":       ["adventure", "action", "quest", "survival"],
    "Poetry":          ["poetry", "poems", "verse"],
    "Classics":        ["classic", "classics", "timeless", "vintage"],
}

LENGTH_KEYWORDS = {
    "short": ["short", "quick", "fast", "weekend", "light read", "brief", "few hours", "easy read"],
    "long":  ["long", "epic", "big", "lengthy", "doorstop", "series", "saga"],
}

VIBE_KEYWORDS = [
    "fun", "funny", "humorous", "comedy", "laugh", "lighthearted", "light-hearted",
    "light", "entertaining", "enjoyable", "cheerful", "playful", "witty",
    "sad", "emotional", "moving", "tearjerker", "melancholy",
    "easy", "cozy", "comfort", "relaxing",
    "thought-provoking", "deep", "philosophical", "intellectual", "complex",
    "gripping", "page-turner", "tense", "thrilling",
    "romantic", "swoony", "heartwarming",
    "dark", "gritty", "intense",
    "uplifting", "inspiring", "feel-good", "feelgood",
    "action-packed", "fast-paced",
]

VIBE_EXPAND = {
    "fun":               "humorous comedy lighthearted entertaining enjoyable",
    "funny":             "humorous comedy lighthearted entertaining",
    "humorous":          "funny comedy lighthearted entertaining",
    "light":             "accessible entertaining lighthearted easy-going",
    "entertaining":      "fun humorous engaging lighthearted",
    "cheerful":          "fun uplifting lighthearted positive",
    "playful":           "fun witty lighthearted humorous",
    "witty":             "clever funny humorous entertaining",
    "easy":              "accessible entertaining light popular",
    "cozy":              "warm comforting gentle cosy",
    "relaxing":          "gentle comforting easy-going peaceful",
    "gripping":          "suspenseful compelling page-turner",
    "thought-provoking": "philosophical intellectual deep meaningful",
    "sad":               "emotional moving melancholy poignant",
    "uplifting":         "inspiring hopeful feel-good optimistic",
    "romantic":          "love heartwarming relationship passion",
    "dark":              "gritty intense disturbing bleak",
    "action-packed":     "fast-paced thrilling exciting",
    "lighthearted":      "fun cheerful comedy breezy",
    "light-hearted":     "fun cheerful comedy breezy",
    "thrilling":         "suspense tension gripping exciting",
    "intense":           "gripping dark powerful emotional",
}


NEW_SEARCH_TRIGGERS = [
    "new book", "new search", "different book", "something else", "another book",
    "start over", "start again", "new one", "different one", "change", "instead",
    "actually", "forget that", "never mind", "how about", "what about",
]

# Bookseller lines that signal a completed recommendation (used to find session boundary)
FOUND_LINE_MARKERS = [
    "here's what i found",
    "these should be right up your alley",
    "i think you'll enjoy these",
    "here are my picks",
]

def _find_session_start(history: list) -> int:
    """
    Return the index in history where the current search session starts.
    This is right after the last completed recommendation, so old searches
    never bleed into the current one.
    """
    for i in range(len(history) - 1, -1, -1):
        m = history[i]
        if m["role"] == "bookseller":
            text = m["text"].lower()
            if any(marker in text for marker in FOUND_LINE_MARKERS):
                return i + 1  # session starts after this message
    return 0  # no previous recommendation found — use full history


def _extract_state(history: list, new_message: str, last_recommended: bool = False) -> dict:
    lower_msg = new_message.lower()
    explicit_reset = any(t in lower_msg for t in NEW_SEARCH_TRIGGERS)

    if explicit_reset or last_recommended:
        # Fresh request — only look at the new message
        relevant_text = new_message
    else:
        # Find where the current session starts and only scan from there
        session_start = _find_session_start(history)
        session_history = history[session_start:]
        relevant_text = " ".join(
            m["text"] for m in session_history if m["role"] == "user"
        ) + " " + new_message

    lower = relevant_text.lower()

    category = None
    for cat, keywords in sorted(CATEGORY_KEYWORDS.items(), key=lambda x: -max(len(k) for k in x[1])):
        if any(kw in lower for kw in keywords):
            category = cat
            break

    length = None
    for val, keywords in LENGTH_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            length = val
            break

    vibe = None
    for kw in VIBE_KEYWORDS:
        if kw in lower:
            vibe = kw
            break

    return {"category": category, "length": length, "vibe": vibe}


def _build_query(state: dict) -> str:
    category    = state.get("category", "")
    vibe        = state.get("vibe", "")
    vibe_phrase = VIBE_EXPAND.get(vibe, vibe)

    # Expand category into a richer phrase so single-word queries embed better.
    # Keep it concise — too many words dilute the vibe signal.
    CATEGORY_EXPAND = {
        "History":         "history historical past civilizations",
        "Politics":        "politics political government democracy policy power leadership",
        "Fiction":         "fiction novel story narrative",
        "Science Fiction": "science fiction future technology space",
        "Fantasy":         "fantasy magic adventure mythical worlds",
        "Mystery":         "mystery detective crime thriller suspense",
        "Romance":         "romance love relationship heartwarming",
        "Biography":       "biography memoir autobiography real life",
        "Science":         "science nature biology physics discovery",
        "Self-Help":       "self help personal development motivation",
        "Horror":          "horror scary supernatural ghost dark",
        "Adventure":       "adventure action quest journey survival",
        "Poetry":          "poetry poems verse lyrical",
        "Classics":        "classic literature timeless great books",
    }
    category_phrase = CATEGORY_EXPAND.get(category, category)

    # Put vibe first — it should dominate the embedding when present
    return " ".join(p for p in [vibe_phrase, category_phrase] if p)


def _next_question(state: dict) -> str:
    """Return the next hardcoded question for the first missing field. Instant — no LLM."""
    if not state.get("category"):
        return random.choice(CATEGORY_QUESTIONS)
    if not state.get("length"):
        return random.choice(LENGTH_QUESTIONS)
    return random.choice(VIBE_QUESTIONS)


# ── Models ────────────────────────────────────────────────────────────────────

class Message(BaseModel):
    role: str
    text: str

class ChatRequest(BaseModel):
    history: List[Message]
    message: str
    last_recommended: bool = False  # true if the previous turn returned books

class ChatResponse(BaseModel):
    reply: str
    books: List[dict] = []
    should_recommend: bool
    state: dict = {}


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/message", response_model=ChatResponse)
async def chat_message(req: ChatRequest):
    history = [{"role": m.role, "text": m.text} for m in req.history]
    state   = _extract_state(history, req.message, req.last_recommended)
    print(f"[state] {state}")

    try:
        if not all(state.get(k) for k in ("category", "length", "vibe")):
            # Still gathering — reply instantly with a hardcoded question
            reply = _next_question(state)
            return ChatResponse(reply=reply, books=[], should_recommend=False, state=state)

        # All 3 collected — search directly (no LLM call needed)
        query = _build_query(state)
        print(f"[search] query={query!r}")

        books = await asyncio.to_thread(semantic_search, query, 8)
        print(f"[search] returned {len(books)}: {[b['title'] for b in books]}")

        if books:
            reply = random.choice(FOUND_LINES)
        else:
            reply = random.choice(NOT_FOUND_LINES)

        return ChatResponse(reply=reply, books=books, should_recommend=len(books) > 0, state=state)

    except httpx.ConnectError:
        return ChatResponse(
            reply="I can't reach my brain right now. Make sure Ollama is running.",
            books=[], should_recommend=False, state={}
        )
    except Exception as e:
        return ChatResponse(
            reply=f"Something went wrong: {str(e)}",
            books=[], should_recommend=False, state={}
        )
