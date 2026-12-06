import random
import re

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
    "Self-Help":       ["self-help", "self help", "motivation", "productivity", "mindset", "spirituality"],
    "Horror":          ["horror", "scary", "ghost", "supernatural", "creepy"],
    "Adventure":       ["adventure", "action", "quest", "survival"],
    "Poetry":          ["poetry", "poems", "verse"],
    "Classics":        ["classic", "classics", "timeless", "vintage"],
    "Computers":       ["computers", "programming", "software", "tech", "data", "internet", "coding"],
    "Business":        ["business", "economics", "finance", "money", "marketing", "management"],
    "Cooking":         ["cooking", "food", "recipe", "chef", "cookbook", "culinary"],
    "Art":             ["art", "design", "painting", "artist", "photography", "drawing"],
    "Philosophy":      ["philosophy", "philosophical", "ethics", "logic", "wisdom"],
}

LENGTH_KEYWORDS = {
    "short": ["short", "quick", "fast", "weekend", "light read", "brief", "few hours", "easy read"],
    "long":  ["long", "epic", "big", "lengthy", "doorstop", "series", "saga"],
    "any":   ["don't mind", "do not mind", "doesn't matter", "does not matter", "anything", "surprise me"],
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
    "any", "don't mind", "do not mind", "doesn't matter", "does not matter", "anything", "surprise me"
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

FOUND_LINE_MARKERS = [
    "here's what i found",
    "these should be right up your alley",
    "i think you'll enjoy these",
    "here are my picks",
]

def _has_word(text: str, keyword: str) -> bool:
    """True if `keyword` appears in `text` as a whole word (or phrase).

    Plain substring checks caused false positives, e.g. "art" matching inside
    "start" or "party", and "any" matching inside "company". A trailing
    "s"/"es" is allowed so plurals ("novels", "robots") still match.
    `text` must already be lower-cased.
    """
    pattern = r"(?<![a-z0-9])" + re.escape(keyword) + r"(?:s|es)?(?![a-z0-9])"
    return re.search(pattern, text) is not None


def _find_session_start(history: list) -> int:
    for i in range(len(history) - 1, -1, -1):
        m = history[i]
        if m["role"] == "bookseller":
            text = m["text"].lower()
            if any(marker in text for marker in FOUND_LINE_MARKERS):
                return i + 1 
    return 0

def extract_state(history: list, new_message: str) -> dict:
    lower_msg = new_message.lower()
    explicit_reset = any(_has_word(lower_msg, t) for t in NEW_SEARCH_TRIGGERS)

    if explicit_reset:
        relevant_text = new_message
    else:
        session_start = _find_session_start(history)
        session_history = history[session_start:]
        relevant_text = " ".join(
            m["text"] for m in session_history if m["role"] == "user"
        ) + " " + new_message

    lower = relevant_text.lower()

    category = None
    for cat, keywords in sorted(CATEGORY_KEYWORDS.items(), key=lambda x: -max(len(k) for k in x[1])):
        if any(_has_word(lower, kw) for kw in keywords):
            category = cat
            break

    length = None
    for val, keywords in LENGTH_KEYWORDS.items():
        if any(_has_word(lower, kw) for kw in keywords):
            length = val
            break

    vibe = None
    for kw in VIBE_KEYWORDS:
        if _has_word(lower, kw):
            # Re-map standard dismissal terms to 'any'
            if kw in ["don't mind", "do not mind", "doesn't matter", "does not matter", "anything", "surprise me"]:
                vibe = "any"
            else:
                vibe = kw
            break

    return {"category": category, "length": length, "vibe": vibe}

def next_question(state: dict) -> str:
    if not state.get("category"):
        return random.choice(CATEGORY_QUESTIONS)
    if not state.get("length"):
        return random.choice(LENGTH_QUESTIONS)
    return random.choice(VIBE_QUESTIONS)

def build_query(category: str, vibe: str) -> str:
    vibe_phrase = VIBE_EXPAND.get(vibe, vibe) if vibe else ""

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
        "Computers":       "computers technology software programming internet",
        "Business":        "business economics finance money management",
        "Cooking":         "cooking food recipes culinary baking",
        "Art":             "art design creative painting artist",
        "Philosophy":      "philosophy ethics logic wisdom thought",
    }
    category_phrase = CATEGORY_EXPAND.get(category, category) if category else ""

    return " ".join(p for p in [vibe_phrase, category_phrase] if p)
