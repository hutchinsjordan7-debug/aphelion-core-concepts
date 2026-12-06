# Shelterkin mesh simulation

This is a small Python 3 program that **simulates** the Shelterkin mesh in software. It is an early prototype of the networking idea: nodes, distance, a radio range, text that hops, and a flood reading that can raise a warning.

It is not the Shelterkin box. It does not drive a Raspberry Pi, a radio, a sensor, or a solar panel. It has not been tested on real LoRa hardware. Nothing in the output is a measurement from a radio.

## What it does

You place N nodes on a flat plane. Each node has a position and a radio range. A link exists only when both nodes are up and the distance between them is inside both ranges. In the demo every range is the same, so a link is simply "close enough, and both still up."

Text spreads by flooding. The sender keeps a copy, then hands the message to each linked neighbor. Each hop spends one from a hop limit (TTL). A node that has already kept a message drops later copies of that same message, which stops the flood from circling forever. The first copy a node keeps is the one the demo reports, along with the path it took.

A node can also hold a flood level. At or above its threshold, and only while the node is up, it floods a short warning. Under the threshold, it stores the reading and stays quiet. A node that is down stores a reading and does not transmit. Other nodes keep working, and a message can still arrive somewhere if another chain of links remains.

The included demo uses six nodes. A text walks from one end to the other. A high reading at the far node warns the rest. Then one relay goes down, and a new text still reaches the far node by the other path.

## What it leaves out

Real LoRa has small frames, airtime limits, collisions, noise, and terrain. This program models none of that. There is no packet loss, no map of a real place, and no byte limit. Two nodes either hear each other perfectly or they do not. Treat the result as a check of the flooding rules, not as a prediction of a radio network.

## Run the demo

From this directory:

```bash
python3 -m mesh_sim
```

You need Python 3.9 or newer. The simulation uses the standard library only.

## Run the tests

From this directory, with pytest installed:

```bash
python3 -m pytest
```

Pytest is the test runner. It is not imported by the simulation itself.
