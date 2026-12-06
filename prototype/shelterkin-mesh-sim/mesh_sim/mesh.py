"""A small flood-mesh model: positions, radio range, hop-limited text.

Nothing here transmits. Nodes are objects in a flat plane. A link exists
when both nodes are up and the distance between them is inside both radio
ranges. Messages spread by flooding, with a hop limit and duplicate
suppression.
"""

from __future__ import annotations

import math
import uuid
from collections import deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Position:
    x: float
    y: float

    def distance_to(self, other: Position) -> float:
        return math.hypot(self.x - other.x, self.y - other.y)


@dataclass(frozen=True)
class Packet:
    """One copy of a message, as a node received it."""

    msg_id: str
    origin_id: str
    text: str
    ttl: int
    kind: str
    path: tuple[str, ...]


@dataclass
class Node:
    node_id: str
    position: Position
    radio_range: float
    up: bool = True
    flood_level: float = 0.0
    flood_threshold: float = 1.0
    inbox: list[Packet] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.node_id:
            raise ValueError("node_id must be non-empty")
        if not math.isfinite(self.radio_range) or self.radio_range < 0:
            raise ValueError("radio_range must be a finite number >= 0")
        if not math.isfinite(self.flood_threshold):
            raise ValueError("flood_threshold must be finite")


@dataclass
class FloodResult:
    """Who kept the first copy of a message, and how it reached them."""

    msg_id: str
    origin_id: str
    text: str
    kind: str
    paths: dict[str, tuple[str, ...]]
    suppressed: int

    @property
    def delivered_to(self) -> tuple[str, ...]:
        return tuple(self.paths)

    def hops_to(self, node_id: str) -> int:
        return len(self.paths[node_id]) - 1


class Mesh:
    """A set of nodes and the floods that travel between them."""

    def __init__(self, nodes: list[Node] | None = None) -> None:
        self.nodes: dict[str, Node] = {}
        if nodes:
            for node in nodes:
                self.add_node(node)

    def add_node(self, node: Node) -> None:
        if node.node_id in self.nodes:
            raise ValueError(f"duplicate node id: {node.node_id}")
        self.nodes[node.node_id] = node

    def set_up(self, node_id: str, up: bool) -> None:
        self._node(node_id).up = up

    def link_exists(self, left_id: str, right_id: str) -> bool:
        return any(node.node_id == right_id for node in self.neighbors(left_id))

    def neighbors(self, node_id: str) -> list[Node]:
        """Up nodes this node can exchange with, sorted by id."""
        node = self._node(node_id)
        if not node.up:
            return []
        found: list[Node] = []
        for other in self.nodes.values():
            if other.node_id == node_id or not other.up:
                continue
            if self._in_range(node, other):
                found.append(other)
        found.sort(key=lambda item: item.node_id)
        return found

    def send_text(
        self,
        origin_id: str,
        text: str,
        ttl: int,
        msg_id: str | None = None,
    ) -> FloodResult:
        """Flood a text message from an up node."""
        origin = self._node(origin_id)
        if not origin.up:
            raise RuntimeError(f"{origin_id} is down and cannot send")
        return self._flood(origin_id, text, ttl, "text", msg_id)

    def set_flood_level(
        self,
        node_id: str,
        level: float,
        ttl: int = 8,
        msg_id: str | None = None,
    ) -> FloodResult | None:
        """Store a flood reading. Broadcast a warning at or above threshold.

        A down node stores the reading and does not transmit. A reading
        under the threshold updates the node and sends nothing.
        """
        node = self._node(node_id)
        if not math.isfinite(level):
            raise ValueError("flood level must be finite")
        node.flood_level = level
        if not node.up or level < node.flood_threshold:
            return None
        text = (
            f"FLOOD WARNING from {node_id}: level {level:g} "
            f"reached threshold {node.flood_threshold:g}"
        )
        return self._flood(node_id, text, ttl, "alert", msg_id)

    def _flood(
        self,
        origin_id: str,
        text: str,
        ttl: int,
        kind: str,
        msg_id: str | None,
    ) -> FloodResult:
        if ttl < 0:
            raise ValueError("ttl must be >= 0")
        origin = self._node(origin_id)
        chosen_id = msg_id if msg_id is not None else uuid.uuid4().hex
        if chosen_id in origin.seen:
            raise ValueError(f"message id already seen by {origin_id}: {chosen_id}")

        initial = Packet(
            msg_id=chosen_id,
            origin_id=origin_id,
            text=text,
            ttl=ttl,
            kind=kind,
            path=(origin_id,),
        )
        queue: deque[Packet] = deque([initial])
        paths: dict[str, tuple[str, ...]] = {}
        suppressed = 0

        while queue:
            packet = queue.popleft()
            receiver = self.nodes[packet.path[-1]]
            if not receiver.up:
                continue
            if packet.msg_id in receiver.seen:
                suppressed += 1
                continue
            receiver.seen.add(packet.msg_id)
            receiver.inbox.append(packet)
            paths[receiver.node_id] = packet.path
            if packet.ttl <= 0:
                continue
            previous = packet.path[-2] if len(packet.path) >= 2 else None
            for neighbor in self.neighbors(receiver.node_id):
                if neighbor.node_id == previous:
                    continue
                queue.append(
                    Packet(
                        msg_id=packet.msg_id,
                        origin_id=packet.origin_id,
                        text=packet.text,
                        ttl=packet.ttl - 1,
                        kind=packet.kind,
                        path=packet.path + (neighbor.node_id,),
                    )
                )

        return FloodResult(
            msg_id=chosen_id,
            origin_id=origin_id,
            text=text,
            kind=kind,
            paths=paths,
            suppressed=suppressed,
        )

    def _node(self, node_id: str) -> Node:
        try:
            return self.nodes[node_id]
        except KeyError as exc:
            raise KeyError(f"unknown node: {node_id}") from exc

    @staticmethod
    def _in_range(left: Node, right: Node) -> bool:
        reach = min(left.radio_range, right.radio_range)
        return left.position.distance_to(right.position) <= reach + 1e-9
