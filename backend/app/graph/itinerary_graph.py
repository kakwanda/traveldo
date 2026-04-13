from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import TravelState
from .nodes import classify_intent, generate_itinerary, refine_itinerary, handle_off_topic, route_intent
from .interviewer_nodes import start_interview, continue_interview
from .weather_nodes import handle_weather

_graph = None


def get_graph():
    """Build and return the compiled itinerary graph (singleton)."""
    global _graph
    if _graph is not None:
        return _graph

    builder = StateGraph(TravelState)

    builder.add_node("classify_intent", classify_intent)
    builder.add_node("generate_itinerary", generate_itinerary)
    builder.add_node("refine_itinerary", refine_itinerary)
    builder.add_node("handle_off_topic", handle_off_topic)
    builder.add_node("start_interview", start_interview)
    builder.add_node("continue_interview", continue_interview)
    builder.add_node("handle_weather", handle_weather)

    builder.set_entry_point("classify_intent")

    builder.add_conditional_edges(
        "classify_intent",
        route_intent,
        {
            "generate_itinerary": "generate_itinerary",
            "refine_itinerary":   "refine_itinerary",
            "handle_off_topic":   "handle_off_topic",
            "start_interview":    "start_interview",
            "continue_interview": "continue_interview",
            "handle_weather":     "handle_weather",
        },
    )

    builder.add_edge("generate_itinerary", END)
    builder.add_edge("refine_itinerary", END)
    builder.add_edge("handle_off_topic", END)
    builder.add_edge("start_interview", END)
    builder.add_edge("continue_interview", END)
    builder.add_edge("handle_weather", END)

    memory = MemorySaver()
    _graph = builder.compile(checkpointer=memory)
    return _graph
