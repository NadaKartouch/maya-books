import asyncio
import operator
import random
from typing import Annotated, TypedDict, List
from langchain_core.messages import BaseMessage, AnyMessage, SystemMessage, AIMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langchain_ollama import ChatOllama

from vectorstore import semantic_search
import nlu

llm = ChatOllama(model="llama3.2", base_url="http://localhost:11434", temperature=0.3)

class AgentState(TypedDict):
    messages: Annotated[List[AnyMessage], operator.add]
    books: List[dict]
    reply: str
    should_recommend: bool

bookseller_llm = llm

async def bookseller_node(state: AgentState):
    history_list = []
    for m in state.get('messages', []):
        role = "user" if type(m).__name__ == "HumanMessage" else "bookseller"
        history_list.append({"role": role, "text": getattr(m, 'content', '')})
        
    last_msg = history_list[-1]["text"] if history_list else ""
    # We pass history minus the last message
    extracted = nlu.extract_state(history_list[:-1], last_msg)
    
    if not all(extracted.get(k) for k in ("category", "length", "vibe")):
        reply = nlu.next_question(extracted)
        return {"messages": [AIMessage(content=reply)]}
        
    # All 3 details extracted
    cat = extracted["category"]
    length = extracted["length"]
    vibe = extracted["vibe"]
    
    return {"messages": [AIMessage(content=f"[SEARCH] {cat} | {length} | {vibe}")]}

async def librarian_node(state: AgentState):
    print(f"\\n[LangGraph] 🔍 Librarian Node executing search criteria...")
    last_msg = state["messages"][-1]
    
    content = last_msg.content if hasattr(last_msg, "content") else ""
    
    if "[SEARCH]" in content:
        # Extract the search line
        lines = content.split('\\n')
        search_line = next((l for l in lines if l.startswith("[SEARCH]")), "")
        parts = [p.strip() for p in search_line.replace("[SEARCH]", "").split('|')]
        
        category = parts[0] if len(parts) > 0 else ""
        length = parts[1] if len(parts) > 1 else "any"
        vibe = parts[2] if len(parts) > 2 else "any"
        
        reply = content.replace(search_line, "").strip()
        if not reply:
            reply = random.choice(nlu.FOUND_LINES)
        
        # Build strict main-branch compliant query mapping
        query = nlu.build_query(category, vibe)
        if not query:
            query = "popular critically acclaimed bestselling book"
            
        print(f"[LangGraph] 🔍 Semantic Search Query: '{query}'")
        try:
            books = await asyncio.to_thread(semantic_search, query, 8)
            print(f"[LangGraph] 🔍 Retrieved {len(books)} books from ChromaDB.")
        except Exception as e:
            print(f"[langgraph error] {e}")
            books = []
            
        tool_msg = AIMessage(content=f"Search completed. Found {len(books)} books.")
        
        return {
            "messages": [tool_msg],
            "books": books,
            "reply": reply,
            "should_recommend": len(books) > 0
        }
        
    return {"books": [], "reply": "Hmm, I got a little confused in the stacks.", "should_recommend": False}

def route_bookseller(state: AgentState):
    last_msg = state["messages"][-1]
    if hasattr(last_msg, "content") and "[SEARCH]" in last_msg.content:
        return "librarian"
    return END

graph_builder = StateGraph(AgentState)
graph_builder.add_node("bookseller", bookseller_node)
graph_builder.add_node("librarian", librarian_node)

graph_builder.add_edge(START, "bookseller")
graph_builder.add_conditional_edges("bookseller", route_bookseller, {"librarian": "librarian", END: END})
graph_builder.add_edge("librarian", END)

graph = graph_builder.compile()
