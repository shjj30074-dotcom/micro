# RN1, RN2, RN3 topology analysis

The schematic uses `Device:R_Pack04_Split`. The symbol library defines four independent resistor elements, not a common bus:

- Element 1: pins 1 and 8
- Element 2: pins 2 and 7
- Element 3: pins 3 and 6
- Element 4: pins 4 and 5

The PCB footprint is `Resistor_SMD:R_Array_Convex_4x0603`, with pads numbered 1 through 8. Its library description references the ROHM MNR14-style 4x0603 array. The footprint and symbol agree on eight isolated terminals, but the project does not specify tolerance, power per element, voltage rating, or an exact manufacturer part number.

**Status for RN1, RN2, RN3: CONFIRMATION REQUIRED.** Do not substitute a bussed network.
