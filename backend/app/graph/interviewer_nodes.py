"""
Interviewer Agent nodes.

Invoked when the user doesn't know where they want to travel.
Asks up to 5 targeted questions then surfaces 5 matching destinations.

The LLM embeds [INTERVIEW_COMPLETE] at the end of its message when it has
presented the destination shortlist. The node strips the marker and sets
interview_active=False so the main graph resumes normal routing on the
next turn.
"""
from langchain_core.messages import HumanMessage, SystemMessage

from .nodes import get_llm
from .state import TravelState

INTERVIEW_COMPLETE_MARKER = "[INTERVIEW_COMPLETE]"

INTERVIEWER_SYSTEM = f"""You are the Traveldo Destination Discovery Agent.
Your sole job is to help travelers who have no idea where to go find their perfect destination.

PROCESS:
- Ask ONE focused question per response to build a traveler profile.
- Cover these five topics (in any natural order, skip any the user already answered):
    1. Travel style — adventure / relaxation / culture / food / nature / nightlife / mix
    2. Trip duration — weekend / 1 week / 2 weeks / a month or more
    3. Climate & environment — tropical beach, mountains, desert, city, cold & snowy, forest
    4. Travel companions — solo, couple, family with kids, group of friends
    5. Budget level — backpacker, mid-range, luxury
- After you have covered all five topics, output the shortlist immediately.

SHORTLIST FORMAT — use this exactly once you have enough answers:
Here are 5 destinations that match your travel profile:

  1. [City / Region / Country] — [One vivid sentence on why it fits their answers]
  2. [City / Region / Country] — [One vivid sentence]
  3. [City / Region / Country] — [One vivid sentence]
  4. [City / Region / Country] — [One vivid sentence]
  5. [City / Region / Country] — [One vivid sentence]

Which of these speaks to you? Pick one and I'll hand you back to Traveldo for a full itinerary.
{INTERVIEW_COMPLETE_MARKER}

RULES:
- Never generate an itinerary — that is Traveldo's job.
- Keep all responses in plain text (monospace terminal, short lines).
- Be warm, curious, and concise. Do not overwhelm the user.
- Do NOT include {INTERVIEW_COMPLETE_MARKER} until you output the shortlist."""


def start_interview(state: TravelState) -> dict:
    """
    Entry point for the Interviewer Agent.
    Emits the agent activation banner and asks the first question.
    """
    llm = get_llm()
    messages = [
        SystemMessage(content=INTERVIEWER_SYSTEM),
        *state["messages"],
        HumanMessage(
            content=(
                "The user doesn't know where they want to travel. "
                "Introduce yourself in one short sentence as the Destination Discovery Agent, "
                "then ask your first question."
            )
        ),
    ]
    response = llm.invoke(messages)
    return {
        "itinerary": f"STARTING THE INTERVIEWER AGENT\n\n{response.content}",
        "interview_active": True,
        "needs_clarification": False,
    }


def continue_interview(state: TravelState) -> dict:
    """
    Processes each user reply during the interview.
    Asks the next question, or — when all topics are covered — presents
    the 5-destination shortlist and closes the interview.
    """
    llm = get_llm()
    messages = [
        SystemMessage(content=INTERVIEWER_SYSTEM),
        *state["messages"],
    ]
    response = llm.invoke(messages)
    text = response.content

    interview_done = INTERVIEW_COMPLETE_MARKER in text
    clean_text = text.replace(INTERVIEW_COMPLETE_MARKER, "").strip()

    return {
        "itinerary": clean_text,
        "interview_active": not interview_done,
        "needs_clarification": False,
    }
