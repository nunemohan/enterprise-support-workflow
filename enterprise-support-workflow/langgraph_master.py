
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command


# =====================================================
# LEVEL 1: DEFINE SHARED STATE
# =====================================================

class AgentState(TypedDict):
    customer_query: str
    request_type: str
    order_id: str
    refund_amount: float
    order_status: str
    response: str
    attempts: int
    max_attempts: int
    approval_required: bool
    approval_status: str
    error: str


# =====================================================
# TRACE HELPER
# =====================================================

def trace(node_name, state):
    print(f"\n[TRACE] Executing Node: {node_name}")
    print(f"[TRACE] Request Type: {state.get('request_type')}")
    print(f"[TRACE] Attempts: {state.get('attempts')}")


# =====================================================
# LEVEL 2: DEFINE NODES
# =====================================================

# Node 1: Classify customer request
def classify_request(state: AgentState):

    trace("classify_request", state)

    query = state["customer_query"].lower()

    if "refund" in query:
        request_type = "refund"
    else:
        request_type = "order"

    print(f"Classified as: {request_type}")

    return {"request_type": request_type}


# Node 2: Fetch order details
def order_lookup(state: AgentState):

    trace("order_lookup", state)

    try:
        order_id = state["order_id"]

        # Simulate an API failure
        if order_id == "ERR":
            raise ValueError("Order API is unavailable")

        # Simulated database/API response
        order_status = "SHIPPED"

        print(f"Order Status: {order_status}")

        return {
            "order_status": order_status,
            "error": ""
        }

    except Exception as e:

        print(f"[ERROR] {e}")

        return {
            "error": str(e)
        }


# Node 3: Validate refund
def refund_check(state: AgentState):

    trace("refund_check", state)

    amount = state["refund_amount"]

    approval_required = amount > 10000

    print(f"Refund Amount: Rs.{amount}")
    print(f"Approval Required: {approval_required}")

    return {
        "approval_required": approval_required,
        "approval_status": "PENDING" if approval_required else "NOT_REQUIRED"
    }


# Node 4: Human approval
def human_approval(state: AgentState):

    trace("human_approval", state)

    # Pause execution and wait for human input
    decision = interrupt({
        "message": "Human approval required",
        "refund_amount": state["refund_amount"],
        "question": "Approve this refund? Type approve or reject."
    })

    status = (
        "APPROVED"
        if decision.lower() == "approve"
        else "REJECTED"
    )

    print(f"Human Decision: {status}")

    return {
        "approval_status": status
    }


# Node 5: Generate response
def generate_response(state: AgentState):

    trace("generate_response", state)

    attempts = state["attempts"] + 1

    if state["request_type"] == "order":

        response = (
            f"Your order {state['order_id']} "
            f"is {state['order_status']}."
        )

    elif state["approval_status"] == "REJECTED":

        response = "Your refund request was rejected."

    elif state["approval_status"] == "APPROVED":

        response = "Your refund has been approved."

    else:

        response = (
            f"Your refund request for "
            f"Rs.{state['refund_amount']} is accepted."
        )

    print(f"Generated Response: {response}")

    return {
        "response": response,
        "attempts": attempts
    }


# Node 6: Quality validation
def quality_check(state: AgentState):

    trace("quality_check", state)

    # Simulate first attempt failure
    if state["attempts"] < 2:

        print("Quality Check Failed. Retrying...")

        return {"response": ""}

    print("Quality Check Passed.")

    return {}


# Node 7: Error handling
def error_handler(state: AgentState):

    trace("error_handler", state)

    return {
        "response": (
            "Sorry, we could not retrieve your order. "
            "Please try again later."
        )
    }


# =====================================================
# LEVEL 2: CONDITIONAL ROUTING FUNCTIONS
# =====================================================

def route_request(state: AgentState):

    return state["request_type"]


def route_after_order(state: AgentState):

    if state["error"]:
        return "error"

    return "generate"


def route_refund(state: AgentState):

    if state["approval_required"]:
        return "approval"

    return "generate"


def route_quality(state: AgentState):

    if state["attempts"] < state["max_attempts"]:
        return "retry"

    return "finish"


# =====================================================
# BUILD LANGGRAPH
# =====================================================

builder = StateGraph(AgentState)

# Register all nodes
builder.add_node("classify", classify_request)
builder.add_node("order_lookup", order_lookup)
builder.add_node("refund_check", refund_check)
builder.add_node("human_approval", human_approval)
builder.add_node("generate_response", generate_response)
builder.add_node("quality_check", quality_check)
builder.add_node("error_handler", error_handler)

# Starting point
builder.add_edge(START, "classify")

# Conditional routing: Order or Refund
builder.add_conditional_edges(
    "classify",
    route_request,
    {
        "order": "order_lookup",
        "refund": "refund_check"
    }
)

# Order API error handling
builder.add_conditional_edges(
    "order_lookup",
    route_after_order,
    {
        "error": "error_handler",
        "generate": "generate_response"
    }
)

# Refund approval routing
builder.add_conditional_edges(
    "refund_check",
    route_refund,
    {
        "approval": "human_approval",
        "generate": "generate_response"
    }
)

# Human approval continues to response generation
builder.add_edge("human_approval", "generate_response")

# Response -> Quality validation
builder.add_edge("generate_response", "quality_check")

# Cycle: Retry or finish
builder.add_conditional_edges(
    "quality_check",
    route_quality,
    {
        "retry": "generate_response",
        "finish": END
    }
)

# Error handler ends the graph
builder.add_edge("error_handler", END)


# =====================================================
# LEVEL 3: CHECKPOINTING
# =====================================================

checkpointer = InMemorySaver()

app = builder.compile(
    checkpointer=checkpointer
)


# =====================================================
# MAIN EXECUTION
# =====================================================

def run_agent():

    print("\n===== LANGGRAPH CUSTOMER SUPPORT AGENT =====")

    print("\n1. Order Status")
    print("2. Refund Request")
    print("3. Simulate Order API Error")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        query = "Where is my order?"
        order_id = input("Enter Order ID: ").strip()
        refund_amount = 0.0

    elif choice == "2":
        query = "I want a refund"
        order_id = ""
        refund_amount = float(
            input("Enter refund amount: ")
        )

    elif choice == "3":
        query = "Where is my order?"
        order_id = "ERR"
        refund_amount = 0.0

    else:
        print("Invalid choice")
        return

    thread_id = f"customer-{choice}-101"

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    initial_state = {
        "customer_query": query,
        "request_type": "",
        "order_id": order_id,
        "refund_amount": refund_amount,
        "order_status": "",
        "response": "",
        "attempts": 0,
        "max_attempts": 2,
        "approval_required": False,
        "approval_status": "",
        "error": ""
    }

    try:

        # Execute graph
        result = app.invoke(initial_state, config=config)

        # Check whether execution is paused
        if app.get_state(config).next:

            print("\n[PAUSED] Waiting for Human Approval")

            approval = input(
                "\nEnter approve or reject: "
            ).strip().lower()

            # Resume using the same thread/checkpoint
            result = app.invoke(
                Command(resume=approval),
                config=config
            )

        print("\n===== FINAL RESULT =====")
        print(result["response"])

        print("\n===== EXECUTION SUMMARY =====")
        print("Request Type:", result["request_type"])
        print("Attempts:", result["attempts"])
        print("Approval:", result["approval_status"])
        print("Error:", result["error"])

    except Exception as e:

        print("\n[GRAPH ERROR]", str(e))


if __name__ == "__main__":
    run_agent()
