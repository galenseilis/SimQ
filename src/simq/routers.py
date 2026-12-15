"""Routing functions and related utilities related to routing."""

from __future__ import annotations

import random
from collections.abc import Generator, Mapping
from typing import Any

from .core import Network, Node

# TODO: Routing class?


def leave_router(customer_id: int, node: Node, network: Network) -> None:
    """Route to leave the network."""
    network.log(
        {
            "customer": customer_id,
            "action": "routing",
            "node": node.name,
            "destination": "exit",
        }
    )


def probability_router(
    customer_id: int,
    node: Node,
    network: Network,
    probs: Mapping[str, float],
    *,
    rng: random.Random | None = None,
) -> Generator[Any, Any, Any] | None:
    """Route a customer to a destination sampled from ``probs``.

    ``probs`` maps destination names to non-negative weights. The special name
    ``"exit"`` sends the customer out of the network; any other name must match
    a node in ``network.nodes``. Weights are normalised internally, so they do
    not need to sum to one.

    Bind ``probs`` with :func:`functools.partial` to use this as a node's
    ``routing_strategy``::

        from functools import partial

        routing_strategy = partial(
            probability_router,
            probs={"Queue 2": 0.7, "exit": 0.3},
        )

    Args:
        customer_id: Identifier of the customer being routed.
        node: Node the customer is leaving.
        network: Network containing all nodes and the event log.
        probs: Mapping of destination name to non-negative weight.
        rng: Optional random number generator (useful for deterministic tests).

    Returns:
        A generator that runs the destination node's service process, or
        ``None`` when the customer exits the network.

    Raises:
        ValueError: If ``probs`` is empty, contains a negative weight, has a
            non-positive total, or names an unknown destination.
    """
    if not probs:
        raise ValueError("probs must contain at least one destination.")

    destinations = list(probs)
    weights = [float(weight) for weight in probs.values()]
    if any(weight < 0 for weight in weights):
        raise ValueError("probs weights must be non-negative.")
    if sum(weights) <= 0:
        raise ValueError("probs weights must sum to a positive value.")

    sampler = rng if rng is not None else random
    destination = sampler.choices(destinations, weights=weights, k=1)[0]

    network.log(
        {
            "customer": customer_id,
            "action": "routing",
            "node": node.name,
            "destination": destination,
            "time": network.env.now,
        }
    )

    if destination == "exit":
        return

    nodes_by_name = {candidate.name: candidate for candidate in network.nodes}
    try:
        target = nodes_by_name[destination]
    except KeyError as exc:
        raise ValueError(
            f"probs destination {destination!r} is not a node in the network."
        ) from exc

    yield network.env.process(target.service(customer_id, network))
