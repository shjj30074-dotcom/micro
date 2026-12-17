# Position reference gap report

The authoritative PCB source contains 56 footprint references. The latest position export contains 54 references. The exact PCB references missing from the position file are: JP1, JP2.

PCB inspection shows both JP1 and JP2 have the footprint attribute `exclude_from_pos_files exclude_from_bom`. Therefore the 56 versus 54 difference is an intentional export exclusion, not an unlocated physical footprint. JP1 is PCB-only and JP2 is present in the schematic but excluded from BOM and position output.
