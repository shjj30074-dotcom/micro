# Z1 and Z2 protection analysis

Both references use the actual schematic symbol `Device:Varistor` with description `Voltage dependent resistor`, simulation pins `1=A 2=B`, and the property value `5pF@1MHz`. Direct wire tracing from the schematic gives:

- Z1 pin 1: `D+`; Z1 pin 2: `USHIELD`.
- Z2 pin 1: `D-`; Z2 pin 2: `USHIELD`.

The intended schematic role is a voltage-dependent shunt from each USB data line to the USB shield net. The property `5pF@1MHz` is a capacitance-style characteristic, not enough to identify a complete varistor or TVS part. The PCB uses `Resistor_SMD:R_0603_1608Metric`, which is only a mechanical land pattern and does not prove the electrical device. No exact MPN, clamping voltage, energy rating, or compliance class is present.

**Status: CONFIRMATION REQUIRED.** No MPN is assigned.
