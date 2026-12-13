"""Tests for :mod:`simq.routers`."""

from __future__ import annotations

import random
from collections.abc import Iterable
from typing import Any

import pytest
from simq.routers import leave_router, probability_router


class FakeEnvironment:
    """Minimal stand-in for :class:`simpy.Environment`."""

    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def process(self, generator: Iterable[Any]) -> Iterable[Any]:
        return generator


class FakeNetwork:
    """Minimal network exposing just what the routers touch."""

    def __init__(self, nodes: list[FakeNode]) -> None:
        self.nodes = nodes
        self.env = FakeEnvironment()
        self.event_log: list[dict[str, Any]] = []

    def log(self, entry: dict[str, Any]) -> None:
        self.event_log.append(entry)


class FakeNode:
    """Minimal node that records the customers it services."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.serviced: list[int] = []

    def service(self, customer_id: int, network: FakeNetwork) -> Iterable[Any]:
        self.serviced.append(customer_id)
        return iter(())


def _consume(router_result: Iterable[Any] | None) -> list[Any]:
    if router_result is None:
        return []
    return list(router_result)


def test_leave_router_logs_exit() -> None:
    node = FakeNode("entry")
    network = FakeNetwork([node])

    leave_router(7, node, network)

    assert network.event_log == [
        {
            "customer": 7,
            "action": "routing",
            "node": "entry",
            "destination": "exit",
        }
    ]


def test_probability_router_routes_to_only_destination() -> None:
    source = FakeNode("source")
    target = FakeNode("target")
    network = FakeNetwork([source, target])

    _consume(probability_router(3, source, network, {"target": 1.0}))

    assert target.serviced == [3]
    assert network.event_log[-1]["destination"] == "target"
    assert network.event_log[-1]["customer"] == 3


def test_probability_router_exit_does_not_service_any_node() -> None:
    source = FakeNode("source")
    network = FakeNetwork([source])

    _consume(probability_router(4, source, network, {"exit": 1.0}))

    assert source.serviced == []
    assert network.event_log[-1]["destination"] == "exit"


def test_probability_router_is_deterministic_with_seeded_rng() -> None:
    source = FakeNode("source")
    target = FakeNode("target")
    network = FakeNetwork([source, target])
    probs = {"target": 0.5, "exit": 0.5}

    expected = random.Random(0).choices(list(probs), weights=[0.5, 0.5], k=1)[0]

    _consume(probability_router(1, source, network, probs, rng=random.Random(0)))

    assert network.event_log[-1]["destination"] == expected


@pytest.mark.parametrize(
    "probs",
    [
        {},
        {"target": -1.0},
        {"target": 0.0, "exit": 0.0},
    ],
)
def test_probability_router_rejects_invalid_weights(
    probs: dict[str, float],
) -> None:
    source = FakeNode("source")
    network = FakeNetwork([source])

    with pytest.raises(ValueError):
        _consume(probability_router(1, source, network, probs))


def test_probability_router_rejects_unknown_destination() -> None:
    source = FakeNode("source")
    network = FakeNetwork([source])

    with pytest.raises(ValueError, match="not a node"):
        _consume(probability_router(1, source, network, {"missing": 1.0}))
