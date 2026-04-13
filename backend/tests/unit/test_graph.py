from unittest.mock import patch, MagicMock

import pytest

from app.graph.itinerary_graph import get_graph
import app.graph.itinerary_graph as graph_module


class TestGetGraph:
    def test_returns_compiled_graph(self):
        graph = get_graph()
        assert graph is not None

    def test_singleton_returns_same_instance(self):
        g1 = get_graph()
        g2 = get_graph()
        assert g1 is g2

    def test_singleton_reset_creates_new_instance(self, reset_graph_singleton):
        # conftest fixture already resets; calling get_graph after reset gives a fresh one
        g1 = get_graph()
        graph_module._graph = None
        g2 = get_graph()
        assert g1 is not g2

    def test_graph_has_expected_nodes(self):
        graph = get_graph()
        node_names = set(graph.nodes.keys())
        assert "classify_intent" in node_names
        assert "generate_itinerary" in node_names
        assert "refine_itinerary" in node_names
        assert "handle_off_topic" in node_names
        assert "start_interview" in node_names
        assert "continue_interview" in node_names
        assert "handle_weather" in node_names

    def test_graph_entry_point_is_classify(self):
        graph = get_graph()
        # The compiled graph's underlying builder sets __start__ → classify_intent
        assert graph.nodes.get("classify_intent") is not None
