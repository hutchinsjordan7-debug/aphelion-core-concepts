# Shelterkin Pi 5 node

Shelterkin is a humanitarian initiative. Its tagline is "The human race is a family."

The first hardware idea is one affordable box that a person or a small group could keep, and that still helps when the phone network and the internet are down. It is a single combo unit, built on a Raspberry Pi 5, with a solar panel and a battery.

Four jobs share that one unit.

LoRa mesh texting. Short text goes from box to box by radio, with no cell service and no internet.

An offline helper for first aid and survival questions. It runs on the box.

Weather, flood, and water-quality sensors. When a reading crosses a warning line, the box sends that warning over the mesh.

An offline library and school server. Reading and lessons stored on the box stay available while the power is on.

Each box works alone. One unit can keep its library, its helper, and its own sensor readings with no other box nearby. When another box is in radio range, the two can pass text and warnings. More boxes make the mesh stronger, because a message can hop from neighbor to neighbor. There is no central tower everyone must reach. A box that is off, broken, or too far away drops out, and the others keep going.

The design goals are affordability, reliability, and no single point of failure. The parts should be ones a small group can obtain and repair. The box should keep doing its local work through a hard week. The mesh should keep going when any one box, any one link, or any outside network is gone.

This page is that idea and those goals. A small software simulation of the mesh is in this repository. It is an early prototype of the networking idea, and it has not been tried on radio hardware.
