import json
import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from vectorstore import semantic_search, get_collection

router = APIRouter()

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.2"  # change to any model you have pulled, e.g. mistral, llama3.1

SYSTEM_PROMPT = """You are Margaret, a warm and knowledgeable independent bookseller.
Your job is to help customers find books they'll love through friendly conversation.
You have access to tools to search the book catalog — use them whenever you have enough
information to make a recommendation. Keep replies short and conversational.
Never list books yourself; always use a tool to fetch them from the catalog."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "recommend_books",
            "description": "Recommend books based on keywords, mood, genre, or themes. Use this when you know what the user is looking for.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "string",
                        "description": "Comma-separated keywords, genres, moods or themes. E.g. 'fantasy,magic,adventure' or 'cozy mystery,detective'"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of books to return (default 8)",
                        "default": 8
                    }
                },
                "required": ["keywords"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_books",
            "description": "Search books by title or author name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "q": {"type": "string", "description": "Title or author to search for"}
                },
                "required": ["q"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "similar_books",
            "description": "Find books similar to one or more titles the user already likes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "titles": {
                        "type": "string",
                        "description": "Comma-separated book titles to base recommendations on"
                    }
                },
                "required": ["titles"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "books_by_category",
            "description": "Get top-rated books in a specific category or genre.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Genre name, e.g. Fantasy, Mystery, Romance, Science Fiction, Horror, Biography"
                    }
                },
                "required": ["category"]
            }
        }
    }
]


# ── Tool execution ─────────────────────────────────────────────────────────────

def _run_tool(name: str, args: dict) -> list:
    if name == "recommend_books":
        keywords = args.get("keywords", "")
        limit    = int(args.get("limit", 8))
        return semantic_search(keywords, n=limit)

    if name == "search_books":
        return semantic_search(args.get("q", ""), n=10)

    if name == "similar_books":
        query = f"books similar to {args.get('titles', '')}"
        return semantic_search(query, n=8)

    if name == "books_by_category":
        category = args.get("category", "")
        return semantic_search(f"{category} books", n=12)

    return []


# ── Ollama agent loop ──────────────────────────────────────────────────────────

def _ollama_agent(history: list, user_message: str):
    """
    Runs the Ollama tool-calling loop.
    Returns (reply_text, books_list).
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in history:
        role = "user" if m["role"] == "user" else "assistant"
        messages.append({"role": role, "content": m["text"]})
    messages.append({"role": "user", "content": user_message})

    books_result = []

    # Agentic loop — keep going until the model stops calling tools
    for _ in range(5):  # max 5 tool calls per turn
        payload = {
            "model": OLLAMA_MODEL,
            "messages": messages,
            "tools": TOOLS,
            "stream": False,
        }

        resp = httpx.post(OLLAMA_URL, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        msg = data["message"]

        # No tool call — we have the final reply
        if not msg.get("tool_calls"):
            return msg["content"], books_result

        # Execute each tool call
        messages.append(msg)  # add assistant message with tool_calls
        for tc in msg["tool_calls"]:
            fn_name = tc["function"]["name"]
            fn_args = tc["function"]["arguments"]
            if isinstance(fn_args, str):
                fn_args = json.loads(fn_args)

            result = _run_tool(fn_name, fn_args)

            # Keep the last book result for the response
            if result:
                books_result = result

            messages.append({
                "role": "tool",
                "content": json.dumps([
                    {"title": b["title"], "authors": b["authors"],
                     "categories": b["categories"], "average_rating": b["average_rating"]}
                    for b in result[:8]
                ])
            })

    # Fallback if loop exhausted
    return "Here are some books I think you'll enjoy!", books_result


# ── Models ─────────────────────────────────────────────────────────────────────

class Message(BaseModel):
    role: str   # "user" | "bookseller"
    text: str


class ChatRequest(BaseModel):
    history: List[Message]
    message: str


class ChatResponse(BaseModel):
    reply: str
    books: List[dict] = []
    should_recommend: bool


# ── Endpoint ───────────────────────────────────────────────────────────────────

@router.post("/message", response_model=ChatResponse)
def chat_message(req: ChatRequest):
    history = [{"role": m.role, "text": m.text} for m in req.history]

    try:
        reply, books = _ollama_agent(history, req.message)
        return ChatResponse(
            reply=reply,
            books=books,
            should_recommend=len(books) > 0
        )
    except httpx.ConnectError:
        return ChatResponse(
            reply="I'm having trouble connecting to my brain right now. Make sure Ollama is running (`ollama serve`) and the model is pulled (`ollama pull llama3.2`).",
            books=[],
            should_recommend=False
        )
    except Exception as e:
        return ChatResponse(
            reply=f"Something went wrong: {str(e)}",
            books=[],
            should_recommend=False
        )
