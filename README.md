# SimQ

Queueing network tool based on SimPy.

# Installation

```bash
pip install SimQ
```

# Example

The following is a simple example of using SimQ to simulate a single-node queueing system.

```python
import simpy
from simdist import dists
from simq.core import Network, Node

SIMULATION_TIME: float = 30.0

def leave(customer_id: int, current_queue: Node, queue_system: Network) -> None:
    queue_system.log(
        {
            "customer": customer_id,
            "action": "routing",
            "node": current_queue.name,
            "destination": "exit",
        }
    )


env = simpy.Environment()

queue = Node(
    env,
    name="Queue 2",
    num_servers=1,
    service_time_dist=dists.Gamma(5, 5),
    inter_arrival_dist=dists.Gamma(1, 2),
    routing_strategy=leave,
)

system = Network(env, [queue])

system.start_customer_generation()

_ = env.run(until=SIMULATION_TIME)

for entry in system.event_log:
    print(entry)
```

# Routing between nodes

A node's `routing_strategy` is called after service and receives
`(customer_id, current_node, network)`. Set it to `None` (or use
`leave_router`) to send every customer out of the network.

`probability_router` chooses the next destination from a mapping of node names
to non-negative weights. The special destination `"exit"` ends the customer's
path. Bind the probabilities with `functools.partial`:

```python
from functools import partial

from simq.routers import probability_router

queue1.routing_strategy = partial(
    probability_router,
    probs={"Queue 2": 0.7, "exit": 0.3},
)
```

Weights are normalised, so they need not sum to one. A destination that is not
`"exit"` must name a node in the network.
