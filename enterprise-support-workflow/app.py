
import sqlite3
import logging
import json
import uuid

from typing import TypedDict

from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

# ==========================================
# 1. PYDANTIC MODELS
# ==========================================

class SupportClassification(BaseModel):
    intents: list[str]
    priority: str = "MEDIUM"

class SupportState(TypedDict, total=False):
    request_id: str
    customer_request: str
    classification: dict
    departments: list[str]
    policies: list[dict]
    response: str
    status: str

# ==========================================
# 2. STRUCTURED LOGGING
# ==========================================

class JsonFormatter(logging.Formatter):

    def format(self, record):
        return json.dumps({
            "level": record.levelname,
            "message": record.getMessage(),
            "node": getattr(record, "node", "SYSTEM")
        })

logger = logging.getLogger("support_workflow")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)

# ==========================================
# 3. MOCK KNOWLEDGE BASE
# ==========================================

POLICY_KB = [
    {
        "id": "POL001",
        "intent": "ACCOUNT_ACCESS",
        "policy": (
            "For account access issues, verify customer identity "
            "before initiating password reset or account recovery."
        )
    },
    {
        "id": "POL002",
        "intent": "BILLING",
        "policy": (
            "For invoice enquiries, verify the invoice number "
            "and customer account before sharing billing details."
        )
    }
]

# ==========================================
# 4. SQLITE DATABASE
# ==========================================

def initialize_database():

    conn = sqlite3.connect("support.db")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS support_requests (
            request_id TEXT PRIMARY KEY,
            customer_request TEXT,
            classification TEXT,
            departments TEXT,
            response TEXT,
            status TEXT
        )
    """)

    conn.commit()
    conn.close()

# ==========================================
# 5. NODE 1 - CLASSIFICATION
# ==========================================

def classify_request(state: SupportState):

    request = state["customer_request"].lower()

    intents = []

    if any(word in request for word in [
        "account", "login", "password", "access"
    ]):
        intents.append("ACCOUNT_ACCESS")

    if any(word in request for word in [
        "invoice", "billing", "payment", "charge"
    ]):
        intents.append("BILLING")

    if not intents:
        intents.append("GENERAL_SUPPORT")

    classification = SupportClassification(
        intents=intents,
        priority="HIGH" if "account" in intents else "MEDIUM"
    )

    logger.info(
        "Request classified",
        extra={"node": "CLASSIFICATION"}
    )

    return {
        "classification": classification.model_dump()
    }

# ==========================================
# 6. NODE 2 - DEPARTMENT ROUTING
# ==========================================

def route_request(state: SupportState):

    intents = state["classification"]["intents"]

    departments = []

    if "ACCOUNT_ACCESS" in intents:
        departments.append("ACCOUNT_SUPPORT")

    if "BILLING" in intents:
        departments.append("BILLING_SUPPORT")

    if "GENERAL_SUPPORT" in intents:
        departments.append("GENERAL_SUPPORT")

    logger.info(
        "Request routed",
        extra={"node": "ROUTING"}
    )

    return {"departments": departments}

# ==========================================
# 7. NODE 3 - POLICY RETRIEVAL
# ==========================================

def retrieve_policy(state: SupportState):

    intents = state["classification"]["intents"]

    policies = [
        policy
        for policy in POLICY_KB
        if policy["intent"] in intents
    ]

    logger.info(
        "Relevant policies retrieved",
        extra={"node": "POLICY_RETRIEVAL"}
    )

    return {"policies": policies}

# ==========================================
# 8. NODE 4 - RESPONSE DRAFTING
# ==========================================

def draft_response(state: SupportState):

    departments = ", ".join(state["departments"])

    policy_text = "\n".join(
        policy["policy"]
        for policy in state["policies"]
    )

    response = f"""
Dear Customer,

Thank you for contacting our support team.

We understand that you are experiencing issues
with your account access and latest invoice.

Your request has been routed to:
{departments}

Our applicable support policies:

{policy_text}

Our support team will verify your account details
and assist you with both concerns.

Regards,
Enterprise Customer Support Team
"""

    logger.info(
        "Customer response drafted",
        extra={"node": "RESPONSE_DRAFTING"}
    )

    return {"response": response}

# ==========================================
# 9. NODE 5 - SQLITE LOGGING
# ==========================================

def log_outcome(state: SupportState):

    conn = sqlite3.connect("support.db")

    conn.execute("""
        INSERT INTO support_requests
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        state["request_id"],
        state["customer_request"],
        json.dumps(state["classification"]),
        json.dumps(state["departments"]),
        state["response"],
        "COMPLETED"
    ))

    conn.commit()
    conn.close()

    logger.info(
        "Request successfully logged",
        extra={"node": "DATABASE_LOGGING"}
    )

    return {"status": "COMPLETED"}

# ==========================================
# 10. BUILD LANGGRAPH WORKFLOW
# ==========================================

def build_workflow():

    graph = StateGraph(SupportState)

    graph.add_node("classify", classify_request)
    graph.add_node("route", route_request)
    graph.add_node("retrieve_policy", retrieve_policy)
    graph.add_node("draft_response", draft_response)
    graph.add_node("log_outcome", log_outcome)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "route")
    graph.add_edge("route", "retrieve_policy")
    graph.add_edge("retrieve_policy", "draft_response")
    graph.add_edge("draft_response", "log_outcome")
    graph.add_edge("log_outcome", END)

    return graph.compile()

# ==========================================
# 11. APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    initialize_database()

    customer_request = (
        "I am unable to access my account, "
        "and I need help with my latest invoice."
    )

    workflow = build_workflow()

    initial_state = {
        "request_id": str(uuid.uuid4()),
        "customer_request": customer_request
    }

    result = workflow.invoke(initial_state)

    print("\n========== SUPPORT WORKFLOW RESULT ==========")

    print("\nRequest ID:")
    print(result["request_id"])

    print("\nClassification:")
    print(result["classification"])

    print("\nDepartments:")
    print(result["departments"])

    print("\nRetrieved Policies:")
    for policy in result["policies"]:
        print(policy)

    print("\nDraft Response:")
    print(result["response"])

    print("\nProcessing Status:")
    print(result["status"])