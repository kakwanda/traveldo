import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def reset_graph_singleton():
    """Reset the LangGraph singleton between tests so each test gets a clean graph."""
    import app.graph.itinerary_graph as graph_module
    original = graph_module._graph
    graph_module._graph = None
    yield
    graph_module._graph = original


@pytest.fixture(autouse=True)
def reset_llm_singleton():
    """Reset the LLM singleton between tests."""
    import app.graph.nodes as nodes_module
    original = nodes_module._llm
    nodes_module._llm = None
    yield
    nodes_module._llm = original
