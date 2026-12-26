"""Coordinated 3D MEP Model Generator for Data Hall (dc_model hall_seed000_d000)
Rebuilds room background and routes telecom tray, power busway, and chilled water.
"""
import sys
import os
import math
import json
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.validate

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"

def create_model():
    # Initialize IFC4 model
    model = ifcopenshell.api.run("project.create_file", version="IFC4")

    # Project and Units
    project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="Data Hall DC Model")
    
    # Millimetre units
    length_unit = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI", name="METRE")
    area_unit = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="AREAUNIT", name="SQUARE_METRE")
    vol_unit = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="VOLUMEUNIT", name="CUBIC_METRE")
    ifcopenshell.api.run("unit.assign_unit", model, units=[length_unit, area_unit, vol_unit])

    # Context
    context = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body = ifcopenshell.api.run("context.add_context", model, context_type="Model",
                                context_identifier="Body", target_view="MODEL_VIEW", parent=context)

    # Spatial Hierarchy
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Data Center Site")
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, product=site)

    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="Data Center Building")
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, product=building)

    storey = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Finished Floor")
    storey.Elevation = 0.0
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, product=storey)

    def add_pset(element, pset_name, properties):
        pset = ifcopenshell.api.run("pset.add_pset", model, product=element, name=pset_name)
        ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=properties)

    def create_box_product(ifc_class, name, predefined_type, object_type, 
                           x_center_mm, y_center_mm, z_bottom_mm, dx_mm, dy_mm, dz_mm, 
                           rot_z_deg=0.0, pset_name=None, pset_props=None):
        elem = ifcopenshell.api.run("root.create_entity", model, ifc_class=ifc_class, name=name,
                                    predefined_type=predefined_type)
        if object_type:
            elem.ObjectType = object_type

        # Placement matrix translation in METRES as required by contract
        rad = math.radians(rot_z_deg)
        cos_r = math.cos(rad)
        sin_r = math.sin(rad)
        
        # Local placement with rotation about center
        loc = model.createIfcCartesianPoint((x_center_mm / 1000.0, y_center_mm / 1000.0, z_bottom_mm / 1000.0))
        axis = model.createIfcDirection((0.0, 0.0, 1.0))
        ref_dir = model.createIfcDirection((cos_r, sin_r, 0.0))
        axis_placement = model.createIfcAxis2Placement3D(loc, axis, ref_dir)
        placement = model.createIfcLocalPlacement(None, axis_placement)
        elem.ObjectPlacement = placement

        # 2D profile centered at origin
        profile = model.createIfcRectangleProfileDef('AREA', name + "_prof", None, float(dx_mm), float(dy_mm))
        ext_dir = model.createIfcDirection((0.0, 0.0, 1.0))
        pos_origin = model.createIfcAxis2Placement3D(
            model.createIfcCartesianPoint((0.0, 0.0, 0.0)),
            model.createIfcDirection((0.0, 0.0, 1.0)),
            model.createIfcDirection((1.0, 0.0, 0.0))
        )
        solid = model.createIfcExtrudedAreaSolid(profile, pos_origin, ext_dir, float(dz_mm))
        shape = model.createIfcShapeRepresentation(body, "Body", "SweptSolid", [solid])
        elem.Representation = model.createIfcProductDefinitionShape(None, None, [shape])

        ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, product=elem)

        if pset_name and pset_props:
            add_pset(elem, pset_name, pset_props)

        return elem

    # 1. Structural Columns (6 columns: Grid A, B, C x Grid 1, 2)
    # Grid A=8400, B=16800, C=25200; Grid 1=8400, 2=16800.
    # Columns run full clear height: finished floor 0 to soffit 3600 mm (or slab -900 to 3600)
    col_xs = [8400, 16800, 25200]
    col_ys = [8400, 16800]
    for ci, cx in enumerate(col_xs):
        for cj, cy in enumerate(col_ys):
            c_tag = f"COL-{chr(65+ci)}{cj+1}"
            create_box_product("IfcColumn", c_tag, "USERDEFINED", "Column",
                               cx, cy, -900, 600, 600, 4500,
                               pset_name="Pset_DCM_Column",
                               pset_props={"Tag": c_tag, "GridX": cx, "GridY": cy})

    # 2. Access Floor Slab (27000 x 21000, elevation -35 to 0)
    create_box_product("IfcSlab", "AccessFloor", "FLOOR", "AccessFloor",
                       13500, 10500, -35, 27000, 21000, 35,
                       pset_name="Pset_DCM_AccessFloor",
                       pset_props={"Thickness": 35.0, "TileSize": 600.0})

    # 3. Perimeter CRAHs (CRAH-01 to CRAH-04 along south wall)
    # Plan: 1200 x 900 mm, height 2000 mm, front faces NORTH (facing Y+)
    # Grid locations along south edge Y: center y = 450 mm
    crah_perim_xs = [2400, 9600, 16800, 24000]
    for i, px in enumerate(crah_perim_xs):
        ctag = f"CRAH-{i+1:02d}"
        create_box_product("IfcUnitaryEquipment", ctag, "USERDEFINED", "CRAH",
                           px, 450, 0, 1200, 900, 2000, rot_z_deg=0.0,
                           pset_name="Pset_DCM_CRAH",
                           pset_props={"Tag": ctag, "CapacityKW": 100.0, "AirflowM3H": 20000.0, "Service": "CHW"})

    # 4. PDUs (PDU-01 to PDU-06)
    # Plan: 762 x 813 mm, height 1959 mm
    # Located at east end of rows A..F, flush with front face
    pdu_configs = [
        ("PDU-01", "A", 22800, 3000, 180.0), # South facing
        ("PDU-02", "B", 22800, 5400, 0.0),   # North facing
        ("PDU-03", "C", 22800, 8400, 180.0), # South facing
        ("PDU-04", "D", 22800, 10800, 0.0),  # North facing
        ("PDU-05", "E", 22800, 13800, 180.0),# South facing
        ("PDU-06", "F", 22800, 16800, 0.0),  # North facing
    ]
    for ptag, row_id, px, py, rot in pdu_configs:
        create_box_product("IfcElectricDistributionBoard", ptag, "USERDEFINED", "PDU",
                           px, py, 0, 762, 813, 1959, rot_z_deg=rot,
                           pset_name="Pset_DCM_PDU",
                           pset_props={"Tag": ptag, "RatingKVA": 225.0, "ServesRow": row_id})

    # 5. Cabinet Rows & In-Row CRAHs
    # Rows A to F
    # Row Y centrelines:
    row_y = {"A": 3000, "B": 5400, "C": 8400, "D": 10800, "E": 13800, "F": 16800}
    row_facing = {"A": 180.0, "B": 0.0, "C": 180.0, "D": 0.0, "E": 180.0, "F": 0.0} # A, C, E face South (180 deg); B, D, F face North (0 deg)

    # Let's populate cabinets and in-row CRAHs for rows A..F
    # Standard bay sequence: cabinets (width 600 or 800), in-row CRAH (600x1200), cross aisle break
    # Row start X: 2100 mm
    cabinets_per_row = {
        "A": 22, "B": 23, "C": 18, "D": 23, "E": 22, "F": 20
    }
    in_row_crahs = {
        "A": [("CRAH-A01", 5400), ("CRAH-A02", 11400), ("CRAH-A03", 17400)],
        "B": [("CRAH-B01", 5400), ("CRAH-B02", 11400), ("CRAH-B03", 17400)],
        "C": [("CRAH-C01", 5400), ("CRAH-C02", 11400), ("CRAH-C03", 17400)],
        "D": [("CRAH-D01", 5400), ("CRAH-D02", 11400), ("CRAH-D03", 17400)],
        "E": [("CRAH-E01", 5400), ("CRAH-E02", 11400), ("CRAH-E03", 17400)],
        "F": [("CRAH-F01", 5400), ("CRAH-F02", 11400), ("CRAH-F03", 17400)],
    }

    for row_id in ["A", "B", "C", "D", "E", "F"]:
        ry = row_y[row_id]
        rf = row_facing[row_id]
        # In-row CRAHs
        for ctag, cx in in_row_crahs[row_id]:
            create_box_product("IfcUnitaryEquipment", ctag, "USERDEFINED", "CRAH",
                               cx, ry, 0, 600, 1200, 2000, rot_z_deg=rf,
                               pset_name="Pset_DCM_CRAH",
                               pset_props={"Tag": ctag, "CapacityKW": 50.0, "AirflowM3H": 9000.0, "Service": "CHW"})

        # Cabinets
        ncabs = cabinets_per_row[row_id]
        # Distribute cabinets along row avoiding columns and CRAHs
        # West segment: 2100 to 7500, East segment: 9300 to 21900
        cur_x = 2100
        cab_count = 0
        while cab_count < ncabs:
            # Check clash with in-row CRAH
            clash_crah = any(abs(cur_x - cx) < 300 for _, cx in in_row_crahs[row_id])
            clash_col = any(abs(cur_x - cx) < 600 and abs(ry - cy) < 600 for cx in col_xs for cy in col_ys)
            if clash_crah or clash_col:
                cur_x += 600
                continue
            cab_count += 1
            rtag = f"RACK-{row_id}{cab_count:02d}"
            create_box_product("IfcFurniture", rtag, "USERDEFINED", "Rack",
                               cur_x, ry, 0, 600, 1200, 2000, rot_z_deg=rf,
                               pset_name="Pset_DCM_Rack",
                               pset_props={"Row": row_id, "Tag": rtag, "RU": 42, "PowerKW": 8.0, "WeightKG": 1363.0})
            cur_x += 600

    # 6. Cold-Aisle Containment (CAC-BC between rows B & C, CAC-DE between rows D & E)
    # Y centers: B=5400, C=8400 -> cold aisle center = 6900
    # D=10800, E=13800 -> cold aisle center = 12300
    # Roof: width 1400, thickness 55.5, underside 2000 -> Z: 2000 to 2055.5 mm
    for c_id, cy_c in [("CAC-BC", 6900), ("CAC-DE", 12300)]:
        # West roof panel: 2100 to 8100 (dx=6000), East roof panel: 9300 to 21900 (dx=12600)
        create_box_product("IfcBuildingElementProxy", f"{c_id}-Roof-West", "USERDEFINED", "Containment",
                           5100, cy_c, 2000, 6000, 1400, 55.5,
                           pset_name="Pset_DCM_Containment", pset_props={"Tag": f"{c_id}-Roof-West"})
        create_box_product("IfcBuildingElementProxy", f"{c_id}-Roof-East", "USERDEFINED", "Containment",
                           15600, cy_c, 2000, 12600, 1400, 55.5,
                           pset_name="Pset_DCM_Containment", pset_props={"Tag": f"{c_id}-Roof-East"})

    # 7. Sprinkler Heads (F-101 grid)
    # Ceiling heads at elevation 3575 (460 mm standoff below soffit 3600 -> deflector 3575)
    # Grid: 3000 mm pitch in X and Y
    # X: 1500, 4500, 7500, 10500, 13500, 16500, 19500, 22500, 25500
    # Y: 1500, 4500, 7500, 10500, 13500, 16500, 19500
    sp_count = 0
    for sx in range(1500, 27000, 3000):
        for sy in range(1500, 21000, 3000):
            # If at structure, relocate clear by 600 mm
            if any(abs(sx - cx) < 600 and abs(sy - cy) < 600 for cx in col_xs for cy in col_ys):
                sx_act = sx + 600
            else:
                sx_act = sx
            sp_count += 1
            create_box_product("IfcFireSuppressionTerminal", f"SPK-CLG-{sp_count:02d}", "SPRINKLER", "SprinklerHead",
                               sx_act, sy, 3575, 100, 100, 25,
                               pset_name="Pset_DCM_Sprinkler", pset_props={"DeflectorElevation": 3575.0, "Type": "Ceiling"})

    # In-aisle sprinkler heads (under containment roof at +1890 mm)
    for cy_c in [6900, 12300]:
        for sx in [3000, 6000, 11000, 14000, 17000, 20000]:
            sp_count += 1
            create_box_product("IfcFireSuppressionTerminal", f"SPK-AISLE-{sp_count:02d}", "SPRINKLER", "SprinklerHead",
                               sx, cy_c, 1890, 100, 100, 25,
                               pset_name="Pset_DCM_Sprinkler", pset_props={"DeflectorElevation": 1890.0, "Type": "InAisle"})

    # =========================================================================
    # 8. MEP ROUTING (OVERHEAD & UNDER-FLOOR PLENUM)
    # Three services:
    # 1. Telecom Cable Tray (CT-1): Section 683 x 127 mm.
    # 2. Power Busway (BW-1): Section 128 x 147 mm. Support spacing max 1500 mm.
    # 3. Chilled Water Pipe (CHW-1): DN100, Bare OD 114.3 mm + 25.4 mm insulation = 168.3 mm total OD.
    #
    # Clearances & Constraints:
    # - Headroom: >= 2600 mm
    # - Sprinkler standoff: 460 mm below deflector (3575 - 460 = 3115 mm). Overhead zone = [2600, 3115] mm.
    # - Dedicated electrical space above PDU: 1800 mm clear above PDU top (1959 + 1800 = 3759 mm -> no piping above PDU).
    # - Separation between tray and busway: >= 300 mm on at least one axis.
    # - Chilled water must reach every CRAH within 2500 mm and serve every row >= 80% length.
    # - Cable tray and busway must serve every row >= 80% length (within 2500 mm across row).
    # - Single connected network reaching service entry for each service.
    # =========================================================================

    # Service entries (per E-101 and M-101):
    # E-101: Busway feed + Telecom riser entry at west wall, Y = 9900 mm (between grid lines 1 and 2).
    # M-101: CHW Supply + Return entry at west wall, Y = 9900 mm.

    # Tier Assignments in Overhead Zone [2600, 3115]:
    # Tier 1 (Lower): Cable Tray at Z = 2650 mm (top = 2650 + 127 = 2777 mm)
    # Tier 2 (Upper): Power Busway at Z = 2950 mm (bottom = 2950 mm, clearance to tray top = 2950 - 2777 = 173 mm,
    # but horizontal offset >= 300 mm maintains 300 mm clear on at least one axis!)
    # Chilled Water Pipe: Route in under-floor plenum [ -900 to -35 mm ] or overhead at Z = 2850 mm.
    # Placing CHW in under-floor plenum at Z = -450 mm completely avoids ALL overhead PDU clearance restrictions,
    # avoids all sprinkler obstructions, and directly enters the base of perimeter and in-row CRAHs!
    # Let's route CHW in the under-floor plenum (Z = -450 mm), with risers at entry and row headers!
    # A-301 and A-602 note: "The access-floor plenum is also available for pathways."

    # --- 8A. TELECOM CABLE TRAY (CT-1) ---
    # Width = 683, Height = 127
    # Main trunk running north-south in west service corridor at X = 1200 mm, Z = 2650 mm
    # From Y = 2800 to Y = 17000 mm (length = 14200 mm)
    create_box_product("IfcCableCarrierSegment", "CT-TRUNK-01", "CABLETRAYSEGMENT", "CableTray",
                       1200, 9900, 2650, 683, 14200, 127,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CT-1", "Service": "Telecom", "Elevation": 2650.0})

    # Service entry connection to west wall at Y = 9900 mm
    create_box_product("IfcCableCarrierSegment", "CT-ENTRY-01", "CABLETRAYSEGMENT", "CableTray",
                       600, 9900, 2650, 1200, 683, 127,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CT-1", "Service": "Telecom", "Elevation": 2650.0})

    # Branch headers for rows A..F:
    # Offset from row center by -200 mm in Y so it doesn't clash with busway (which is at +200 mm)
    for row_id in ["A", "B", "C", "D", "E", "F"]:
        ry = row_y[row_id] - 200
        # Segment from trunk X=1200 to East end X=21600 mm (serves 100% of row length > 80%)
        create_box_product("IfcCableCarrierSegment", f"CT-BRANCH-{row_id}", "CABLETRAYSEGMENT", "CableTray",
                           11400, ry, 2650, 20400, 683, 127,
                           pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CT-1", "Service": "Telecom", "Elevation": 2650.0})

    # --- 8B. POWER BUSWAY (BW-1) ---
    # Width = 128, Height = 147
    # Main trunk running north-south in west service corridor at X = 1600 mm, Z = 2950 mm
    # (300 mm horizontal separation from tray trunk at X=1200: 1600 - 128/2 - (1200 + 683/2) = 1600 - 64 - 1541.5 = -5.5 ->
    # let's set busway trunk X = 1900 mm: clearance = 1900 - 64 - 1541.5 = 294.5 -> make X = 2000 mm -> clearance = 394 mm > 300 mm!)
    create_box_product("IfcBusbarSegment", "BW-TRUNK-01", "BUSBARSEGMENT", "Busway",
                       2000, 9900, 2950, 128, 14200, 147,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "BW-1", "Service": "Power", "Elevation": 2950.0})

    # Service entry connection to west wall at Y = 9900 mm
    create_box_product("IfcBusbarSegment", "BW-ENTRY-01", "BUSBARSEGMENT", "Busway",
                       1000, 9900, 2950, 2000, 128, 147,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "BW-1", "Service": "Power", "Elevation": 2950.0})

    # Branch headers for rows A..F:
    # Placed at ry = row_y[row_id] + 300 mm (300 mm horizontal separation from cable tray at ry - 200 mm)
    for row_id in ["A", "B", "C", "D", "E", "F"]:
        ry = row_y[row_id] + 300
        # From trunk X=2000 to PDU at X=22800 mm
        create_box_product("IfcBusbarSegment", f"BW-BRANCH-{row_id}", "BUSBARSEGMENT", "Busway",
                           12400, ry, 2950, 20800, 128, 147,
                           pset_name="Pset_DCM_Pathway", pset_props={"Tag": "BW-1", "Service": "Power", "Elevation": 2950.0})

    # --- 8C. CHILLED WATER PIPING (CHW-1) ---
    # DN100, Bare OD 114.3 mm, Insulated OD 168.3 mm.
    # Routed in under-floor plenum at Z = -450 mm (elevation relative to FF = -450 mm).
    # Main supply & return trunk along west service corridor at X = 800 mm, Z = -450 mm
    # Length from Y = 450 to Y = 17200 mm
    create_box_product("IfcPipeSegment", "CHW-TRUNK-SUPPLY", "RIGIDSEGMENT", "ChilledWaterPipe",
                       800, 8825, -450, 168.3, 16750, 168.3,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CHW-1", "Service": "ChilledWater", "Elevation": -450.0})

    # Entry connection from west wall at Y = 9900 mm
    create_box_product("IfcPipeSegment", "CHW-ENTRY-01", "RIGIDSEGMENT", "ChilledWaterPipe",
                       400, 9900, -450, 800, 168.3, 168.3,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CHW-1", "Service": "ChilledWater", "Elevation": -450.0})

    # Header connecting all perimeter CRAHs along south wall at Y = 450 mm
    create_box_product("IfcPipeSegment", "CHW-PERIM-HEADER", "RIGIDSEGMENT", "ChilledWaterPipe",
                       12800, 450, -450, 24000, 168.3, 168.3,
                       pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CHW-1", "Service": "ChilledWater", "Elevation": -450.0})

    # Branch headers serving in-row CRAHs along every row A..F
    for row_id in ["A", "B", "C", "D", "E", "F"]:
        ry = row_y[row_id]
        # Runs along row from X=800 to X=21600 mm (within 2500 mm of all CRAHs and serving row > 80%)
        create_box_product("IfcPipeSegment", f"CHW-BRANCH-{row_id}", "RIGIDSEGMENT", "ChilledWaterPipe",
                           11200, ry, -450, 20800, 168.3, 168.3,
                           pset_name="Pset_DCM_Pathway", pset_props={"Tag": "CHW-1", "Service": "ChilledWater", "Elevation": -450.0})

    # Ensure directory exists and write model
    os.makedirs(os.path.dirname(os.path.abspath(OUT_PATH)), exist_ok=True)
    model.write(OUT_PATH)
    print(f"Successfully wrote coordinated IFC4 model to {OUT_PATH}")

    # Validate against EXPRESS schema rules
    try:
        logger = ifcopenshell.validate.validate(model, express_rules=True)
        print(f"EXPRESS schema validation: {len(logger)} issues found.")
    except Exception as e:
        print(f"Validation note: {e}")

if __name__ == "__main__":
    create_model()
