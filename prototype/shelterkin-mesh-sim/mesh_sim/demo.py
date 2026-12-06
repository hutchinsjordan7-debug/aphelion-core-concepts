"""A fixed six-node story the command-line demo prints.

The layout is a small ladder. n2 is a useful relay, and n3 is another
way around it. After n2 goes down, text from n1 can still reach n6.
"""

from __future__ import annotations

from dataclasses import dataclass

from mesh_sim.mesh import FloodResult, Mesh, Node, Position

RADIO_RANGE = 1.2
DEMO_TTL = 4


@dataclass
class DemoReport:
    text: str
    down_node: str
    before_paths: dict[str, tuple[str, ...]]
    after_paths: dict[str, tuple[str, ...]]
    alert_paths: dict[str, tuple[str, ...]]
    below_threshold_sent: bool


def build_demo_mesh() -> Mesh:
    """Six nodes. Adjacent steps of 1.0 are in range. The diagonal is not."""
    spots = {
        "n1": (0.0, 0.0),
        "n2": (1.0, 0.0),
        "n3": (0.0, 1.0),
        "n4": (1.0, 1.0),
        "n5": (2.0, 1.0),
        "n6": (3.0, 1.0),
    }
    nodes = [
        Node(node_id, Position(x, y), RADIO_RANGE)
        for node_id, (x, y) in spots.items()
    ]
    mesh = Mesh(nodes)
    mesh.nodes["n6"].flood_threshold = 2.0
    return mesh


def run_demo() -> DemoReport:
    mesh = build_demo_mesh()
    lines: list[str] = []
    lines.append("Shelterkin mesh simulation")
    lines.append(
        "Software only. This models positions, radio range, and hop-by-hop text."
    )
    lines.append("It does not use LoRa hardware, and it has not been tested on any.")
    lines.append("")
    lines.append(
        f"Six nodes. Each radio range is {RADIO_RANGE:g}. "
        "A link exists when both nodes are up and the distance is inside both ranges."
    )
    lines.append("")
    lines.append("Nodes")
    for node_id in sorted(mesh.nodes):
        node = mesh.nodes[node_id]
        state = "up" if node.up else "down"
        lines.append(
            f"  {node_id}  position ({node.position.x:g}, {node.position.y:g})  {state}"
        )
    lines.append("")
    lines.append("Links")
    for node_id in sorted(mesh.nodes):
        names = ", ".join(node.node_id for node in mesh.neighbors(node_id))
        lines.append(f"  {node_id}: {names}")

    before = mesh.send_text("n1", "store the water jugs", DEMO_TTL)
    lines.append("")
    lines.append(f'Text from n1, hop limit {DEMO_TTL}: "store the water jugs"')
    _write_delivery(lines, before)

    quiet = mesh.set_flood_level("n6", 1.0, ttl=DEMO_TTL)
    alert = mesh.set_flood_level("n6", 3.5, ttl=DEMO_TTL)
    if alert is None:
        raise RuntimeError("demo expected the high water reading to warn")
    lines.append("")
    lines.append("Sensor on n6, flood threshold 2")
    lines.append("  level 1: no warning sent")
    lines.append(f"  level 3.5: {alert.text}")
    lines.append(
        "  warning reached: " + ", ".join(_by_hops(alert))
    )

    down_node = "n2"
    mesh.set_up(down_node, False)
    after = mesh.send_text("n1", "n2 is down, checking the long way", DEMO_TTL)
    lines.append("")
    lines.append(f"{down_node} goes down.")
    lines.append(
        f'Text from n1, hop limit {DEMO_TTL}: "n2 is down, checking the long way"'
    )
    _write_delivery(lines, after)
    if down_node in after.paths:
        lines.append(f"{down_node} received this message.")
    else:
        lines.append(f"{down_node} did not receive this message.")
    if "n6" in after.paths:
        lines.append(
            "n6 still received it, by the path "
            + _format_path(after.paths["n6"])
            + "."
        )
    else:
        lines.append("n6 did not receive it with this hop limit.")
    lines.append("")

    return DemoReport(
        text="\n".join(lines),
        down_node=down_node,
        before_paths=dict(before.paths),
        after_paths=dict(after.paths),
        alert_paths=dict(alert.paths),
        below_threshold_sent=quiet is not None,
    )


def _write_delivery(lines: list[str], result: FloodResult) -> None:
    lines.append("Delivered")
    for node_id, path in _by_hops_items(result):
        hops = len(path) - 1
        lines.append(f"  {node_id}  hops {hops}  path {_format_path(path)}")
    lines.append(f"Duplicates suppressed: {result.suppressed}")


def _by_hops(result: FloodResult) -> list[str]:
    return [node_id for node_id, _path in _by_hops_items(result)]


def _by_hops_items(result: FloodResult) -> list[tuple[str, tuple[str, ...]]]:
    return sorted(result.paths.items(), key=lambda item: (len(item[1]) - 1, item[0]))


def _format_path(path: tuple[str, ...]) -> str:
    return " -> ".join(path)
