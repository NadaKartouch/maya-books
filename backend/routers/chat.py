import json
import asyncio
import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

from langchain_core.messages import HumanMessage, AIMessage

# Import our new graph
from graph import graph

router = APIRouter()

class Message(BaseModel):
    role: str
    text: str

class ChatRequest(BaseModel):
    history: List[Message]
    message: str
    last_recommended: bool = False

class ChatResponse(BaseModel):
    reply: str
    books: List[dict] = []
    should_recommend: bool
    state: dict = {}

@router.post("/message", response_model=ChatResponse)
async def chat_message(req: ChatRequest):
    # Convert history for LangGraph. Pass full history for regex extraction.
    graph_messages = []
    for m in req.history:
        if m.role == "user":
            graph_messages.append(HumanMessage(content=m.text))
        else:
            graph_messages.append(AIMessage(content=m.text))
            
    # Add the current message
    graph_messages.append(HumanMessage(content=req.message))
    
    print(f"\\n{'='*40}")
    print(f"🗨️  NEW CHAT ROUND: '{req.message}'")
    print(f"{'='*40}")

    try:
        print("⏳ Invoking LangGraph local LLM (llama3.2)...")
        result = await asyncio.wait_for(
            graph.ainvoke({"messages": graph_messages, "books": []}), 
            timeout=40.0
        )
        
        reply = result.get("reply", "")
        # If the LLM returned a direct message instead of a tool response
        if not reply and result.get("messages"):
            last_msg = result["messages"][-1]
            if isinstance(last_msg, AIMessage) and not getattr(last_msg, "tool_calls", None):
                reply = last_msg.content
                
        books = result.get("books", [])
        should_recommend = result.get("should_recommend", False)
        
        print(f"✅ LLM Processing Complete! Reply length: {len(reply)} chars. Books ready: {len(books)}.")
        return ChatResponse(
            reply=reply, 
            books=books, 
            should_recommend=should_recommend, 
            state={} # State handled internally by graph messages now
        )
        
    except asyncio.TimeoutError:
        return ChatResponse(
            reply="I'm taking a bit too much time thinking. Let's try that again.",
            books=[], should_recommend=False, state={}
        )
    except httpx.ConnectError:
        return ChatResponse(
            reply="I can't reach my brain right now. Make sure Ollama is running.",
            books=[], should_recommend=False, state={}
        )
    except Exception as e:
        print(f"[chat.py Exception] {str(e)}")
        import traceback
        traceback.print_exc()
        return ChatResponse(
            reply=f"Something went wrong: {str(e)}",
            books=[], should_recommend=False, state={}
        )
