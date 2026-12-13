"""
Aapka original LangGraph + Gemini E-commerce Multi-Agent.
Sirf CLI input()/print() loop ko web ke liye function (handle_message) mein badla gaya hai.
Graph, nodes, prompts aur booking steps wahi hain.
"""
import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from database import init_db, add_order

# 1. ENV
load_dotenv()
if not os.getenv("GOOGLE_API_KEY"):
    raise ValueError("GOOGLE_API_KEY is missing in .env file")

init_db()

# 2. GEMINI MODEL
llm = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-3.6-flash"),
    temperature=0.2,
    google_api_key=os.getenv("GOOGLE_API_KEY"),
)


# 3. STATE
class EcommerceState(TypedDict):
    user_message: str
    intent: str
    response: str
    history: list[str]


def _text(result) -> str:
    """Gemini kabhi string kabhi list of parts deta hai - dono handle."""
    content = getattr(result, "content", "")
    if isinstance(content, list):
        return " ".join(
            p["text"] for p in content if isinstance(p, dict) and "text" in p
        )
    return str(content)


# 4. NODE 1 - UNDERSTAND USER
def understand_user(state: EcommerceState):
    prompt = f"""
You are an e-commerce intent classifier.

Classify the user's message into ONLY one category:

shopping
order
support

Rules:

shopping = product search, product recommendation, buying something

order = order status, tracking, delivery

support = return, refund, complaint, general help

User message:
{state["user_message"]}

Return ONLY the category name.
"""
    intent = _text(llm.invoke(prompt)).strip().lower()
    if intent not in ["shopping", "order", "support"]:
        intent = "support"
    print("[UNDERSTAND NODE] Intent:", intent)
    return {"intent": intent}


# 5. NODE 2 - SHOPPING AGENT
def shopping_agent(state: EcommerceState):
    prompt = f"""
You are an AI Shopping Agent.

Help the customer find products.

Our demo store has these products:

1. Nike Running Shoes - $89
2. Adidas Running Shoes - $99
3. Apple AirPods - $129
4. Samsung Galaxy Watch - $199

Customer:
{state["user_message"]}

Give a short helpful shopping response.
"""
    print("[SHOPPING AGENT]")
    return {"response": _text(llm.invoke(prompt))}


# 6. NODE 3 - ORDER AGENT
def order_agent(state: EcommerceState):
    prompt = f"""
You are an AI Order Agent.

Demo order information:

Order #1001
Status: Shipped
Expected Delivery: Tuesday
Tracking: UPS123456

Customer message:
{state["user_message"]}

Give a short helpful response.
"""
    print("[ORDER AGENT]")
    return {"response": _text(llm.invoke(prompt))}


# 7. NODE 4 - SUPPORT AGENT
def support_agent(state: EcommerceState):
    prompt = f"""
You are an AI Customer Support Agent.

Store policies:

Return period: 30 days
Refund available after approved return
Customer support available 24/7

Customer message:
{state["user_message"]}

Give a short helpful response.
"""
    print("[SUPPORT AGENT]")
    return {"response": _text(llm.invoke(prompt))}


# 8. ROUTER
def route_request(state: EcommerceState):
    intent = state["intent"]
    print("[ROUTER] Routing to:", intent)
    if intent == "shopping":
        return "shopping"
    elif intent == "order":
        return "order"
    return "support"


# 9. SAVE MEMORY
def save_conversation(state: EcommerceState):
    history = state.get("history", [])
    return {
        "history": history
        + [
            f"User: {state['user_message']}",
            f"Assistant: {state['response']}",
        ]
    }


# 10-17. BUILD GRAPH
builder = StateGraph(EcommerceState)
builder.add_node("understand", understand_user)
builder.add_node("shopping", shopping_agent)
builder.add_node("order", order_agent)
builder.add_node("support", support_agent)
builder.add_node("save_memory", save_conversation)

builder.add_edge(START, "understand")
builder.add_conditional_edges(
    "understand",
    route_request,
    {"shopping": "shopping", "order": "order", "support": "support"},
)
builder.add_edge("shopping", "save_memory")
builder.add_edge("order", "save_memory")
builder.add_edge("support", "save_memory")
builder.add_edge("save_memory", END)

memory = MemorySaver()
graph = builder.compile(checkpointer=memory)

# 20. PRODUCT CATALOG
products = {
    "nike": ("Nike Running Shoes", 89),
    "adidas": ("Adidas Running Shoes", 99),
    "airpods": ("Apple AirPods", 129),
    "samsung galaxy watch": ("Samsung Galaxy Watch", 199),
}

PURCHASE_WORDS = ["buy", "purchase", "order", "book", "i want", "get me"]

# 21. ORDER BOOKING STATE (har session/browser ka alag)
sessions: dict[str, dict] = {}


def _session(session_id: str) -> dict:
    return sessions.setdefault(session_id, {"step": None, "pending": {}})


# 22. CHAT (original while-loop ka web version)
def handle_message(session_id: str, user_message: str) -> str:
    s = _session(session_id)
    text = user_message.strip()
    low = text.lower()

    # STEP 1: ORDER CONFIRMATION
    if s["step"] == "confirm":
        if low in ["yes", "y", "confirm"]:
            s["step"] = "name"
            return "Please enter your name."
        elif low in ["no", "n", "cancel"]:
            s["step"], s["pending"] = None, {}
            return "Order booking cancelled."
        return "Please answer Yes or No."

    # STEP 2: CUSTOMER NAME
    if s["step"] == "name":
        if not text:
            return "Please enter a valid name."
        s["pending"]["customer_name"] = text
        s["step"] = "quantity"
        return "How many items do you want to buy?"

    # STEP 3: QUANTITY -> SAVE ORDER IN DATABASE
    if s["step"] == "quantity":
        try:
            quantity = int(text)
            if quantity <= 0:
                raise ValueError
        except ValueError:
            return "Please enter a valid quantity, such as 1 or 2."

        p = s["pending"]
        order_id = add_order(
            p["customer_name"], p["product_name"], p["price"], quantity
        )
        total = p["price"] * quantity
        s["step"], s["pending"] = None, {}
        return (
            "ORDER BOOKED SUCCESSFULLY\n"
            f"Order ID: {order_id}\n"
            f"Customer: {p['customer_name']}\n"
            f"Product: {p['product_name']}\n"
            f"Price: ${p['price']}\n"
            f"Quantity: {quantity}\n"
            f"Total: ${total}\n"
            "Status: Booked"
        )

    # STEP 4: RUN LANGGRAPH
    config = {"configurable": {"thread_id": session_id}}
    result = graph.invoke({"user_message": text}, config)

    # STEP 5: CHECK PRODUCT FOR BOOKING
    matched = None
    if any(w in low for w in PURCHASE_WORDS):
        for keyword, info in products.items():
            if keyword in low:
                matched = info
                break

    # STEP 6: START ORDER BOOKING
    if matched:
        name, price = matched
        s["pending"] = {"product_name": name, "price": price}
        s["step"] = "confirm"
        return (
            f"Product: {name}\nPrice: ${price}\n"
            "Do you want to buy this product? (Yes/No)"
        )

    return result["response"]
