"""Unit tests for the Shelterkin mesh simulation."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from mesh_sim.demo import build_demo_mesh, run_demo
from mesh_sim.mesh import Mesh, Node, Position

ROOT = Path(__file__).resolve().parents[1]


def chain(count: int, spacing: float = 1.0, radio_range: float = 1.0) -> Mesh:
    nodes = [
        Node(f"n{index}", Position(index * spacing, 0.0), radio_range)
        for index in range(count)
    ]
    return Mesh(nodes)


def test_neighbors_are_symmetric_inside_range() -> None:
    mesh = chain(3, spacing=1.0, radio_range=1.0)
    assert mesh.link_exists("n0", "n1")
    assert mesh.link_exists("n1", "n0")
    assert mesh.link_exists("n1", "n2")
    assert not mesh.link_exists("n0", "n2")


def test_shorter_range_blocks_the_link() -> None:
    mesh = Mesh(
        [
            Node("loud", Position(0.0, 0.0), 5.0),
            Node("quiet", Position(2.0, 0.0), 1.0),
        ]
    )
    assert not mesh.link_exists("loud", "quiet")
    assert not mesh.link_exists("quiet", "loud")


def test_exact_range_is_in_and_just_past_is_out() -> None:
    mesh = Mesh(
        [
            Node("a", Position(0.0, 0.0), 1.0),
            Node("b", Position(1.0, 0.0), 1.0),
            Node("c", Position(1.01, 0.0), 1.0),
        ]
    )
    assert mesh.link_exists("a", "b")
    assert not mesh.link_exists("a", "c")


def test_multihop_flood_crosses_a_chain() -> None:
    mesh = chain(4)
    result = mesh.send_text("n0", "hello from the end", ttl=3, msg_id="m1")
    assert result.paths["n3"] == ("n0", "n1", "n2", "n3")
    assert result.hops_to("n3") == 3
    assert result.kind == "text"
    assert mesh.nodes["n3"].inbox[-1].text == "hello from the end"


def test_ttl_stops_the_flood_early() -> None:
    mesh = chain(4)
    short = mesh.send_text("n0", "short", ttl=1, msg_id="short")
    assert set(short.paths) == {"n0", "n1"}
    assert "n2" not in short.paths
    farther = mesh.send_text("n0", "farther", ttl=2, msg_id="farther")
    assert set(farther.paths) == {"n0", "n1", "n2"}
    assert "n3" not in farther.paths


def test_duplicate_is_delivered_once() -> None:
    mesh = Mesh(
        [
            Node("a", Position(0.0, 0.0), 1.5),
            Node("b", Position(1.0, 1.0), 1.5),
            Node("c", Position(1.0, -1.0), 1.5),
            Node("d", Position(2.0, 0.0), 1.5),
        ]
    )
    result = mesh.send_text("a", "two ways", ttl=2, msg_id="diamond")
    assert result.paths["d"][0] == "a"
    assert result.paths["d"][-1] == "d"
    assert len(mesh.nodes["d"].inbox) == 1
    assert result.suppressed == 1
    assert {result.paths["b"][1], result.paths["c"][1]} == {"b", "c"}


def test_a_later_message_is_not_treated_as_a_duplicate() -> None:
    mesh = chain(2)
    first = mesh.send_text("n0", "one", ttl=1, msg_id="one")
    second = mesh.send_text("n0", "two", ttl=1, msg_id="two")
    assert [packet.text for packet in mesh.nodes["n1"].inbox] == ["one", "two"]
    assert first.msg_id != second.msg_id


def test_down_node_neither_receives_nor_forwards() -> None:
    mesh = chain(3)
    mesh.set_up("n1", False)
    result = mesh.send_text("n0", "blocked", ttl=5, msg_id="blocked")
    assert list(result.paths) == ["n0"]
    assert mesh.nodes["n1"].inbox == []
    assert mesh.nodes["n2"].inbox == []


def test_message_still_arrives_when_one_relay_is_down() -> None:
    mesh = Mesh(
        [
            Node("a", Position(0.0, 0.0), 1.0),
            Node("b", Position(1.0, 0.0), 1.0),
            Node("c", Position(0.0, 1.0), 1.0),
            Node("d", Position(1.0, 1.0), 1.0),
        ]
    )
    both_up = mesh.send_text("a", "either way", ttl=2, msg_id="either")
    assert both_up.paths["d"] == ("a", "b", "d")

    mesh.set_up("b", False)
    around = mesh.send_text("a", "the other way", ttl=2, msg_id="around")
    assert "b" not in around.paths
    assert around.paths["d"] == ("a", "c", "d")
    assert all(packet.msg_id != "around" for packet in mesh.nodes["b"].inbox)
    assert mesh.nodes["d"].inbox[-1].text == "the other way"


def test_flood_threshold_broadcasts_a_warning() -> None:
    mesh = chain(3)
    mesh.nodes["n0"].flood_threshold = 2.0
    quiet = mesh.set_flood_level("n0", 1.5, ttl=5, msg_id="quiet")
    assert quiet is None
    assert mesh.nodes["n0"].flood_level == 1.5
    assert mesh.nodes["n2"].inbox == []

    alert = mesh.set_flood_level("n0", 2.0, ttl=5, msg_id="alert")
    assert alert is not None
    assert alert.kind == "alert"
    assert alert.text.startswith("FLOOD WARNING from n0")
    assert alert.paths["n2"] == ("n0", "n1", "n2")
    assert mesh.nodes["n2"].inbox[-1].kind == "alert"


def test_down_node_stores_a_high_reading_without_sending() -> None:
    mesh = chain(2)
    mesh.nodes["n0"].flood_threshold = 1.0
    mesh.set_up("n0", False)
    result = mesh.set_flood_level("n0", 9.0, ttl=5, msg_id="silent")
    assert result is None
    assert mesh.nodes["n0"].flood_level == 9.0
    assert mesh.nodes["n0"].inbox == []
    assert mesh.nodes["n1"].inbox == []


def test_down_origin_cannot_send_text() -> None:
    mesh = chain(2)
    mesh.set_up("n0", False)
    with pytest.raises(RuntimeError):
        mesh.send_text("n0", "nope", ttl=1)


def test_unknown_node_and_bad_ttl_and_duplicate_id() -> None:
    mesh = chain(1)
    with pytest.raises(KeyError):
        mesh.send_text("missing", "x", ttl=1)
    with pytest.raises(ValueError):
        mesh.send_text("n0", "x", ttl=-1)
    mesh.send_text("n0", "x", ttl=0, msg_id="same")
    with pytest.raises(ValueError):
        mesh.send_text("n0", "again", ttl=0, msg_id="same")


def test_demo_keeps_a_path_after_a_node_goes_down() -> None:
    report = run_demo()
    assert report.below_threshold_sent is False
    assert report.before_paths["n6"] == ("n1", "n2", "n4", "n5", "n6")
    assert set(report.alert_paths) == {"n1", "n2", "n3", "n4", "n5", "n6"}
    assert "FLOOD WARNING from n6" in report.text
    assert report.down_node == "n2"
    assert "n2" not in report.after_paths
    assert report.after_paths["n6"] == ("n1", "n3", "n4", "n5", "n6")
    assert "n2" not in report.after_paths["n6"]
    assert "software only" in report.text.lower()
    assert "has not been tested" in report.text.lower()
    mesh = build_demo_mesh()
    assert mesh.link_exists("n1", "n2")
    assert not mesh.link_exists("n1", "n4")


def test_cli_demo_exits_cleanly() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "mesh_sim"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert "Shelterkin mesh simulation" in completed.stdout
    assert "n2 did not receive this message." in completed.stdout
    assert "n6 still received it" in completed.stdout
    assert "FLOOD WARNING from n6" in completed.stdout
