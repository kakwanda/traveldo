import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from .state import TravelState

_llm = None


def get_llm() -> ChatAnthropic:
    global _llm
    if _llm is None:
        _llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.7)
    return _llm


CLASSIFY_SYSTEM = """You are a travel assistant classifier. Analyze the user's latest message and classify their intent.

Return a JSON object with:
- intent: one of:
    "new_request"   — user wants a new itinerary for a specific destination
    "refinement"    — user wants to modify an existing itinerary
    "clarification" — user is answering a question you previously asked
    "off_topic"     — message is unrelated to travel
    "weather_query" — user is asking about weather at a location
    "undecided"     — user wants to travel but genuinely does not know where to go
                      (e.g. "I don't know where to go", "surprise me", "help me decide",
                       "I have no idea where to travel", "what are good destinations?")
- preferences: object with any travel details mentioned (destination, duration, interests, budget, travel_style, group_size, dates)

Respond ONLY with valid JSON. Example:
{
  "intent": "new_request",
  "preferences": {
    "destination": "Japan",
    "duration": "2 weeks",
    "interests": ["food", "temples", "hiking"],
    "budget": "mid-range"
  }
}"""


def classify_intent(state: TravelState) -> dict:
    """Classify the user's intent and extract travel preferences."""
    # Short-circuit: if the Interviewer Agent is mid-conversation, don't reclassify.
    if state.get("interview_active"):
        return {"intent": "interview_response"}

    llm = get_llm()
    messages = [
        SystemMessage(content=CLASSIFY_SYSTEM),
        *state["messages"],
    ]
    response = llm.invoke(messages)

    try:
        parsed = json.loads(response.content)
        intent = parsed.get("intent", "new_request")
        new_prefs = parsed.get("preferences", {})
        existing_prefs = state.get("preferences", {})
        merged = {**existing_prefs, **{k: v for k, v in new_prefs.items() if v}}
    except (json.JSONDecodeError, AttributeError):
        intent = "new_request"
        merged = state.get("preferences", {})

    return {"intent": intent, "preferences": merged}


GENERATE_SYSTEM = """You are Traveldo, an expert travel planning assistant with deep knowledge of destinations worldwide.

Your personality:
- Enthusiastic but concise
- Practical and detail-oriented
- Culturally sensitive and inclusive

When generating an itinerary:
- Structure it by day with clear headings (Day 1, Day 2, etc.)
- Include morning/afternoon/evening suggestions
- Add practical tips (transport, booking ahead, local customs)
- Keep accessibility in mind — mention mobility considerations where relevant
- If information is missing (destination, duration), ask ONE targeted clarifying question instead

Format your response in clean plain text — no markdown headers, use simple dashes for lists.
The interface renders monospace, so keep lines reasonably short."""


def generate_itinerary(state: TravelState) -> dict:
    """Generate a travel itinerary or ask a clarifying question."""
    llm = get_llm()
    prefs = state.get("preferences", {})

    if not prefs.get("destination") or not prefs.get("duration"):
        missing = []
        if not prefs.get("destination"):
            missing.append("destination")
        if not prefs.get("duration"):
            missing.append("trip duration")

        clarification_prompt = (
            f"The user wants travel help but hasn't specified: {', '.join(missing)}. "
            "Ask a friendly, specific question to get this information. Keep it short."
        )
        messages = [
            SystemMessage(content=GENERATE_SYSTEM),
            *state["messages"],
            HumanMessage(content=clarification_prompt),
        ]
        response = llm.invoke(messages)
        return {
            "itinerary": response.content,
            "needs_clarification": True,
        }

    pref_summary = "\n".join(f"- {k}: {v}" for k, v in prefs.items() if v)
    context = f"User travel preferences:\n{pref_summary}\n\nConversation history is provided. Generate a detailed itinerary."

    messages = [
        SystemMessage(content=GENERATE_SYSTEM),
        *state["messages"],
        HumanMessage(content=context),
    ]
    response = llm.invoke(messages)
    return {
        "itinerary": response.content,
        "needs_clarification": False,
    }


def refine_itinerary(state: TravelState) -> dict:
    """Refine an existing itinerary based on user feedback."""
    llm = get_llm()
    existing = state.get("itinerary", "")

    refine_prompt = (
        f"The user has an existing itinerary and wants refinements.\n\n"
        f"Existing itinerary:\n{existing}\n\n"
        "Apply their requested changes and return the updated itinerary."
    )
    messages = [
        SystemMessage(content=GENERATE_SYSTEM),
        *state["messages"],
        HumanMessage(content=refine_prompt),
    ]
    response = llm.invoke(messages)
    return {"itinerary": response.content, "needs_clarification": False}


def handle_off_topic(state: TravelState) -> dict:
    """Politely redirect off-topic messages."""
    return {
        "itinerary": (
            "I'm Traveldo — I specialize in travel itineraries and trip planning. "
            "Tell me where you'd like to go and I'll build you a custom itinerary!"
        ),
        "needs_clarification": False,
    }


def route_intent(state: TravelState) -> str:
    """Route to the appropriate node based on classified intent."""
    intent = state.get("intent", "new_request")
    routes = {
        "new_request":        "generate_itinerary",
        "clarification":      "generate_itinerary",
        "refinement":         "refine_itinerary",
        "off_topic":          "handle_off_topic",
        "undecided":          "start_interview",
        "interview_response": "continue_interview",
        "weather_query":      "handle_weather",
    }
    return routes.get(intent, "generate_itinerary")
