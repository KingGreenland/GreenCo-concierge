# Dynamic Field Resonance Apparatus — Final Hybrid Design Recommendation

> Recovered from ChatGPT Library source file ID `file_000000002e8c8212b47118cc68f300eb`, version 1. Preserved as a separate project-domain record; this extraction does not validate the scientific hypothesis or constitute legal advice. Verify source citations and current law before external use.

# DRA — Final Hybrid Design Recommendation (Preliminary)

**Handling label:** CONFIDENTIAL — USER-RESTRICTED ENGINEERING MATERIAL  
**Status:** Selected concept for schematic development; NOT a validated or released engineering design.  
**Purpose:** Establish the configuration to render and analyze next while preserving the original Test 1 baseline.

## 1. Selected configuration

**Hybrid Test 1:** Original four-unit permanent-magnet architecture, with two separately identifiable additions integrated into each lifting unit:

1. **Ferromagnetic flux guide** — a shaped, high-permeability magnetic return/guide element intended to redirect flux and manage leakage. Its alloy, geometry, thickness, joints, and B-H curve remain to be selected and analyzed. The design must avoid unacceptable saturation.
2. **Adjustable electromagnetic field-shaping coils** — coils positioned around/near the magnetic assembly to provide controllable field adjustment. Turns, conductor, current waveform, resistance, duty cycle, insulation, cooling, and drive topology remain open engineering inputs.

The flux guide and coils are selected as the primary hybrid candidate because they offer complementary passive flux management and active field control. Their interaction may also introduce saturation, extra losses, heating, added mass, and forces on internal supports; these must be quantified.

## 2. Preserved Test 1 baseline geometry

- Four lifting units.
- Eight annular magnets per unit; 32 total.
- Each ring: 16 in outside diameter, 6 in inside diameter, 1 in axial thickness.
- User-stated magnet material: N52 NdFeB.
- User-stated radial magnetization: inner circumference one pole; outer circumference opposite pole.

The magnetization orientation between adjacent rings is unresolved in the source record. The schematic must show two explicit alternatives rather than silently choose one:

- **Orientation Case A:** all eight rings use the same specified material-frame radial magnetization convention.
- **Orientation Case B:** adjacent rings mechanically counter-rotate. The drawing must distinguish mechanical rotation direction from magnetization-vector orientation. Rotation about the symmetry axis of an ideally azimuthally symmetric radial magnet does not, by itself, guarantee a time-varying external field.

Do not add an RPM or infer a rotation pattern. No RPM is authorized by the current design record.

## 3. Components deliberately excluded from the primary hybrid

- **Copper sleeve:** retained as a separate optional research variant, not part of the selected primary design. It requires transient moving-conductor analysis and may create eddy-current heating and braking torque.
- **Atlas Globe / spherical vortex-flux concept:** remains Test 2, separate from Test 1. It is not dimensioned and must not be merged into this hybrid or assigned Test 1 dimensions.

## 4. Schematic requirements

Prepare a clean engineering schematic with:

- one overall view showing four lifting units and their arrangement;
- one enlarged cutaway of a single unit showing the eight-ring stack;
- separate, clearly labelled flux-guide and coil components;
- explicit inner/outer radial pole labels and magnetization arrows;
- coil leads and a conceptual current-control connection, without invented electrical ratings;
- a separate inset for Orientation Case A and Orientation Case B;
- a legend distinguishing baseline parts from added hybrid parts;
- dimensions only where confirmed (16 in OD, 6 in ID, 1 in per ring); mark all other geometry **TBD**;
- a note that the drawing is conceptual and not suitable for fabrication or spin testing.

Do not draw a copper sleeve or Atlas Globe as part of the primary assembly. They may appear only in a separate comparison panel clearly marked “not included in selected hybrid”.

## 5. Performance evaluation plan

Compare, under identical boundary conditions and with identical magnet data:

1. unchanged baseline;
2. baseline + flux guide;
3. baseline + coils;
4. selected hybrid: baseline + flux guide + coils.

Report:
- 3-D field map and leakage field;
- flux-guide peak flux density and saturation volume;
- force and torque on each component;
- net force on the complete apparatus, including all internal components;
- coil electrical input power, copper loss, inductance/back-EMF and duty cycle;
- thermal rise and magnet demagnetization margin;
- total assembly mass and force-to-total-mass ratio;
- sensitivity to air gaps, orientation cases, mesh refinement and outer-domain size.

Use Maxwell-stress integration or virtual-work/energy derivative and cross-check the force result independently. Any apparent net force must be traced to an external interaction and controlled for. Internal magnetic forces alone do not provide sustained center-of-mass thrust for a closed system. No gravity cancellation or modification is established by this design.

## 6. Required inputs before a faithful FEA model or fabrication drawing

- confirmed ring orientation and magnetization vectors;
- supplier-specific N52 B-H/J-H demagnetization curves over operating temperature;
- exact air gaps and all mechanical plate/support/shaft/bearing geometry;
- flux-guide alloy and nonlinear B-H curve;
- coil geometry, turns, conductor, current waveform, resistance, insulation, cooling and drive limits;
- motor/drive and power-system details, if rotation is part of the test;
- external boundary conditions and measurement arrangement.

No RPM, coil current, coil turns, guide alloy, guide dimensions, lift rating, operating temperature limit, or fabrication tolerance is assigned in this recommendation.

## 7. Decision

**Selected for the next schematic:** Test 1 hybrid = baseline + ferromagnetic flux guide + adjustable field-shaping coils.

**Reason for selection:** strongest qualitative combination of passive flux management and active controllability among the currently dimensioned Test 1 family. This is a design-priority decision, not an experimentally or numerically demonstrated performance ranking.
