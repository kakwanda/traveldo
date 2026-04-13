from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages


class TravelState(TypedDict):
    """State passed between nodes in the itinerary graph."""
    messages: Annotated[list, add_messages]
    intent: str          # "new_request" | "refinement" | "clarification" | "off_topic"
    preferences: dict    # extracted travel preferences (destination, duration, interests, budget, etc.)
    itinerary: str       # the generated itinerary text
    needs_clarification: bool
    interview_active: bool  # True while the Interviewer Agent is running
