"""Build syllabus.json from the official UPSC ESE 2027 notification PDF.

Source: https://upsc.gov.in/uploads/2026/09/Notif-ESEP-2027-Engl-160926.pdf
(official URL also published as
 https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2027-Engl-160926.pdf)

The Mechanical Engineering syllabus (pages 45-46 of the PDF) states that the
contents are common for Stage-I (Prelims, objective Paper-II) and for Stage-II
(Mains, conventional Paper-I and Paper-II).  Stable IDs are hierarchical:
P1-S01-T01-ST01 etc.  Official subject names are preserved verbatim; every
subtopic whose exact phrase was not in the official text is marked "added".
"""
import json
import re
from pathlib import Path
import pymupdf

PDF = Path("ESE_ME_Papers/Notif-ESEP-2027-Engl-160926.pdf")
OUT = Path("question_bank/syllabus.json")
SRC_URL = "https://upsc.gov.in/uploads/2026/09/Notif-ESEP-2027-Engl-160926.pdf"

# Official subject names and official topic phrases, transcribed from pages 45-46
# of the notification PDF (see also question_bank/syllabus_raw.txt).
# Each entry: (official subject name, [ (official topic phrase, [added subtopics]) ])
SYLLABUS = {
    "Paper I": [
        ("Fluid Mechanics", [
            ("Basic Concepts and Properties of Fluids", ["Density, specific weight and specific gravity", "Viscosity and Newtonian/non-Newtonian fluids", "Surface tension and capillarity", "Bulk modulus and compressibility"]),
            ("Manometry", ["Simple manometer", "Differential manometer", "Inclined and inverted differential manometer"]),
            ("Fluid Statics", ["Hydrostatic pressure", "Pressure on submerged plane surfaces", "Pressure on curved surfaces"]),
            ("Buoyancy", ["Archimedes principle", "Stability of floating bodies", "Metacentric height"]),
            ("Equations of Motion", ["Euler equation of motion", "Newton's second law for fluid elements"]),
            ("Bernoulli's equation and applications", ["Venturi meter", "Orifice meter", "Pitot tube", "Flow measurement applications"]),
            ("Viscous flow of incompressible fluids", ["Couette flow", "Poiseuille flow", "Shear stress distribution"]),
            ("Laminar and Turbulent flows", ["Reynolds number", "Boundary layer concepts", "Velocity distribution"]),
            ("Flow through pipes and head losses in pipes", ["Darcy-Weisbach equation", "Friction factor and Moody chart", "Minor losses", "Pipe networks"]),
        ]),
        ("Thermodynamics and Heat transfer", [
            ("Thermodynamic systems and processes", ["Closed, open and isolated systems", "Reversible and irreversible processes", "Quasi-static processes"]),
            ("properties of pure substance", ["Phase change and steam tables", "P-v and T-s diagrams", "Quality and dryness fraction"]),
            ("Zeroth, First and Second Laws of Thermodynamics", ["Zeroth law and temperature", "First law for closed and open systems", "Second law, Kelvin-Planck and Clausius statements", "Carnot cycle and Carnot theorems"]),
            ("Entropy, Irreversibility and availability", ["Entropy change and inequality", "Availability and exergy", "Lost work"]),
            ("analysis of thermodynamic cycles related to energy conversion: Rankine, Otto, Diesel and Dual Cycles", ["Rankine cycle", "Otto cycle", "Diesel cycle", "Dual cycle", "Air-standard assumptions"]),
            ("ideal and real gases", ["Ideal gas equation", "Real gas equations of state", "Compressibility factor"]),
            ("compressibility factor", ["Generalized compressibility chart", "Reduced properties"]),
            ("Gas mixtures", ["Dalton's law and partial pressures", "Amagat's law", "Gas mixture properties"]),
            ("Modes of heat transfer", ["Conduction", "Convection", "Radiation"]),
            ("Steady and unsteady heat conduction", ["Fourier's law", "Plane wall and composite wall", "Cylinder and sphere conduction", "Transient conduction, lumped capacitance"]),
            ("Thermal resistance", ["Series and parallel thermal resistance", "Overall heat transfer coefficient"]),
            ("Fins", ["Fin efficiency", "Fin effectiveness", "Straight and annular fins"]),
            ("Free and forced convection", ["Natural convection", "Forced convection", "Boundary layer in convection"]),
            ("Correlations for convective heat transfer", ["Nusselt, Prandtl and Grashof numbers", "Dittus-Boelter and Sieder-Tate correlations"]),
            ("Radiative heat transfer – Radiation heat transfer co-efficient", ["Stefan-Boltzmann law", "Emissivity and absorptivity", "View factor", "Radiation heat transfer coefficient"]),
            ("boiling and condensation", ["Boiling curve and regimes", "Film and drop-wise condensation"]),
            ("Heat exchanger performance analysis", ["Parallel and counter flow", "LMTD method", "Effectiveness-NTU method"]),
        ]),
        ("IC Engines, Refrigeration and Air conditioning", [
            ("SI and CI Engines", ["Four-stroke and two-stroke engines", "Spark ignition and compression ignition", "Engine cycles"]),
            ("Engine Systems and Components", ["Fuel injection system", "Ignition system", "Cooling and lubrication systems", "Valve timing"]),
            ("Performance characteristics and testing of IC Engines", ["Indicated and brake power", "Thermal efficiency", "Mean effective pressure", "Performance curves", "Morse test"]),
            ("Fuels", ["Petrol and diesel properties", "Octane and cetane number", "Alternative fuels"]),
            ("Emissions and Emission Control", ["Exhaust gas emissions", "Catalytic converters", "EGR"]),
            ("Vapour compression refrigeration", ["Vapour compression cycle", "COP and performance", "p-h and T-s diagrams"]),
            ("Refrigerants and Working cycles", ["Refrigerant properties", "Refrigerant selection", "CFC/HCFC/HFC alternatives"]),
            ("Compressors, Condensers, Evaporators and Expansion devices", ["Reciprocating and rotary compressors", "Air-cooled and water-cooled condensers", "Evaporator types", "Capillary tube and TXV"]),
            ("Other types of refrigeration systems like Vapour Absorption, Vapour jet, thermo electric and Vortex tube refrigeration", ["Vapour absorption refrigeration", "Vapour jet refrigeration", "Thermoelectric refrigeration", "Vortex tube refrigeration"]),
            ("Psychrometric properties and processes", ["Dry bulb and wet bulb temperature", "Relative humidity", "Psychrometric chart", "Sensible and latent cooling", "Adiabatic saturation"]),
            ("Comfort chart", ["Comfort zone", "Thermal comfort parameters"]),
            ("Comfort and industrial air conditioning", ["Comfort air conditioning", "Industrial air conditioning"]),
            ("Load calculations and Heat pumps", ["Cooling load estimation", "Heat pump COP", "Heating load"]),
        ]),
        ("Turbo Machinery", [
            ("Reciprocating and Rotary pumps", ["Reciprocating pump performance", "Centrifugal pump", "Rotary positive displacement pumps", "Pump head and efficiency", "Cavitation and NPSH", "Specific speed"]),
            ("Pelton wheel", ["Pelton turbine velocity triangles", "Bucket geometry and efficiency", "Jet ratio"]),
            ("Kaplan and Francis Turbines", ["Francis runner and draft tube", "Kaplan blade and hub", "Hydraulic efficiency"]),
            ("velocity diagrams", ["Inlet and outlet velocity triangles", "Euler turbomachinery equation", "Degree of reaction"]),
            ("Impulse and Reaction principles", ["Impulse turbine", "Reaction turbine"]),
            ("Steam and Gas Turbines", ["Steam turbine staging and compounding", "Gas turbine cycles", "Reheat and intercooling", "Nozzle and blade thermodynamics"]),
            ("Theory of Jet Propulsion – Pulse jet and Ram Jet Engines", ["Pulse jet engine", "Ram jet engine", "Thrust and propulsive efficiency"]),
            ("Reciprocating and Rotary Compressors – Theory and Applications", ["Reciprocating compressor work and efficiency", "Rotary vane and screw compressors", "Intercooling", "Compressor surge and choking"]),
        ]),
        ("Power Plant Engineering", [
            ("Rankine and Brayton cycles with regeneration and reheat", ["Regenerative Rankine cycle", "Reheat Rankine cycle", "Brayton cycle with regeneration", "Brayton cycle with intercooling and reheat"]),
            ("Fuels and their properties", ["Solid, liquid and gaseous fuels", "Calorific value", "Proximate and ultimate analysis"]),
            ("Flue gas analysis", ["Orsat apparatus", "Excess air", "Combustion equations"]),
            ("Boilers", ["Fire tube and water tube boilers", "Boiler efficiency", "Boiler mountings and accessories", "Steam generation and circulation"]),
            ("steam turbines and other power plant components like condensers, air ejectors, electrostatic precipitators and cooling towers – their theory and design, types and applications", ["Steam turbines", "Condensers and vacuum systems", "Air ejectors", "Electrostatic precipitators", "Cooling towers"]),
        ]),
        ("Renewable Sources of Energy", [
            ("Solar Radiation", ["Solar constant", "Solar spectrum", "Incident radiation on surfaces"]),
            ("Solar Thermal Energy collection - Flat Plate and focusing collectors their materials and performance", ["Flat plate collector", "Focusing/ concentrating collectors", "Collector efficiency"]),
            ("Solar Thermal Energy Storage", ["Sensible heat storage", "Latent heat storage", "Thermochemical storage"]),
            ("Applications – heating, cooling and Power Generation", ["Solar water heating", "Solar cooling", "Solar thermal power generation"]),
            ("Solar Photovoltaic Conversion", ["Solar cell working principle", "PV module and array", "PV efficiency"]),
            ("Harnessing of Wind Energy, Bio-mass and Tidal Energy – Methods and Applications", ["Wind energy conversion and turbines", "Biomass energy conversion", "Tidal energy"]),
            ("Working principles of Fuel Cells", ["PEM fuel cell", "Fuel cell efficiency and applications"]),
        ]),
    ],
    "Paper II": [
        ("Engineering Mechanics", [
            ("Analysis of System of Forces", ["Resultant of coplanar force systems", "Equilibrium of forces", "Moments and couples"]),
            ("Friction", ["Limiting friction and coefficient of friction", "Inclined plane", "Wedge and ladder friction", "Belt and rope friction"]),
            ("Centroid and Centre of Gravity", ["Centroid of areas and lines", "Centre of gravity of solids", "Pappus theorems"]),
            ("Dynamics", ["Kinematics and kinetics of particles", "Newton's laws of motion", "Work-energy and impulse-momentum", "D'Alembert's principle"]),
            ("Stresses and Strains-Compound Stresses and Strains", ["Axial stress and strain", "Principal stresses and principal planes", "Maximum shear stress", "Mohr's circle", "Poisson's ratio and volumetric strain"]),
            ("Bending Moment and Shear Force Diagrams", ["Simply supported and cantilever beams", "Point loads and UDL", "Point of contraflexure"]),
            ("Theory of Bending Stresses- Slope and deflection-Torsion", ["Bending stress formula and section modulus", "Slope and deflection of beams", "Torsion of circular shafts", "Combined bending and torsion"]),
            ("Thin and thick Cylinders, Spheres", ["Thin cylindrical pressure vessels", "Thin spherical shells", "Thick cylinders, Lame's equation", "Compound cylinders"]),
        ]),
        ("Engineering Materials", [
            ("Basic Crystallography", ["Crystal systems and lattices", "Miller indices", "Crystal defects", "Atomic packing factor"]),
            ("Alloys and Phase diagrams", ["Binary phase diagrams", "Iron-carbon diagram", "Lever rule", "Microconstituents"]),
            ("Heat Treatment", ["Annealing and normalizing", "Quenching and tempering", "Case hardening", "TTT/CCT diagrams"]),
            ("Ferrous and Non Ferrous Metals", ["Steel and cast iron", " Aluminium alloys", "Copper and copper alloys", "Titanium and magnesium alloys"]),
            ("Non metallic materials", ["Ceramics", "Polymers", "Composites", "Glass and refractories"]),
            ("Basics of Nano-materials", ["Nanoparticles and synthesis", "Properties of nanomaterials"]),
            ("Mechanical Properties and Testing", ["Tensile and compression tests", "Hardness testing", "Impact testing", "Fatigue and creep testing"]),
            ("Corrosion prevention and control", ["Electrochemical corrosion", "Pitting and stress corrosion", "Protective coatings and cathodic protection"]),
        ]),
        ("Mechanisms and Machines", [
            ("Types of Kinematics Pair", ["Lower and higher pairs", "Revolute, prismatic, cam and gear pairs"]),
            ("Mobility", ["Kutzbach criterion", "Gruebler condition", "Overconstrained mechanisms"]),
            ("Inversions", ["Four-bar linkage inversions", "Slider-crank inversions", "Quick return mechanisms"]),
            ("Kinematic Analysis", ["Degree of freedom", "Assur groups", "Graphical and analytical methods"]),
            ("Velocity and Acceleration Analysis of Planar Mechanisms", ["Relative velocity method", "Instantaneous centre method", "Coriolis acceleration"]),
            ("CAMs with uniform acceleration and retardation, cycloidal motion, oscillating followers", ["Cam profiles and displacement diagrams", "Uniform acceleration and retardation", "Cycloidal motion", "Oscillating and translating followers", "Pressure angle and undercutting"]),
            ("Vibrations –Free and forced vibration of undamped and damped SDOF systems, Transmissibility Ratio, Vibration Isolation, Critical Speed of Shafts", ["Free undamped vibration", "Free damped vibration", "Forced vibration and resonance", "Transmissibility ratio", "Vibration isolation", "Critical speed of shafts and whirling"]),
            ("Gears – Geometry of tooth profiles, Law of gearing, Involute profile, Interference, Helical, Spiral and Worm Gears, Gear Trains- Simple, compound and Epicyclic", ["Law of gearing", "Involute tooth profile", "Interference and minimum teeth", "Helical, spiral and worm gears", "Simple and compound gear trains", "Epicyclic gear trains"]),
            ("Dynamic Analysis – Slider –crank mechanisms, turning moment computations, balancing of Revolving & Reciprocating masses", ["Slider-crank dynamics and inertia forces", "Turning moment diagram and flywheel", "Balancing of revolving masses", "Balancing of reciprocating masses", "Primary and secondary balancing"]),
            ("Gyroscopes –Effect of Gyroscopic couple on automobiles, ships and aircrafts", ["Gyroscopic couple", "Effect on automobiles", "Effect on ships", "Effect on aircrafts"]),
            ("Governors", ["Centrifugal governors", "Porter and Proell governors", "Hartnell and Hartung governors", "Stability and sensitiveness"]),
        ]),
        ("Design of Machine Elements", [
            ("Design for static and dynamic loading", ["Static load design", "Dynamic and shock loading", "Stress concentration", "Factor of safety"]),
            ("failure theories", ["Maximum principal stress theory", "Maximum shear stress theory", "Maximum distortion energy (von Mises) theory", "Rankine, Guest and Haigh diagrams"]),
            ("fatigue strength and the S-N diagram", ["S-N curve and endurance limit", "Fatigue stress concentration", "Gerber, Goodman and Soderberg criteria", "Fatigue under fluctuating stresses"]),
            ("principles of the design of machine elements such as riveted, welded and bolted joints", ["Riveted joints", "Welded joints", "Bolted joints and threaded fasteners"]),
            ("Shafts", ["Solid and hollow shafts", "ASME shaft design code", "Combined shock and fatigue factors", "Keys and splines"]),
            ("Spur gears", ["Gear tooth strength, Lewis equation", "Dynamic load on gears", "AGMA gear design"]),
            ("rolling and sliding contact bearings", ["Ball and roller bearings", "Bearing life and reliability (L10 life)", "Journal bearings and hydrodynamic lubrication"]),
            ("Brakes and Clutches", ["Block and band brakes", "Disc brakes", "Friction clutches", "Torque and heat dissipation"]),
            ("flywheels", ["Flywheel energy storage", "Coefficient of fluctuation of speed", "Flywheel rim design"]),
        ]),
        ("Manufacturing, Industrial and Maintenance Engineering", [
            ("Metal casting", ["Casting processes", "Moulding and cores", "Gating and risering", "Casting defects"]),
            ("Metal forming", ["Rolling", "Forging", "Extrusion and drawing", "Sheet metal forming and deep drawing"]),
            ("Metal Joining", ["Arc, gas and resistance welding", "Brazing and soldering", "Weldability and weld defects"]),
            ("Machining and machine tool operations", ["Turning, milling, drilling and grinding", "Tool geometry and cutting forces", "Machinability and tool life", "Taylor's tool life equation"]),
            ("Limits, fits and tolerances", ["ISO system of limits and fits", "Types of fits", "Tolerance stack-up"]),
            ("Metrology and inspection", ["Measurement standards and errors", "Vernier, micrometer and gauges", "Comparators", "Surface finish measurement"]),
            ("computer Integrated manufacturing", ["CAD/CAM", "CNC programming and interpolation", "Group technology", "CIM architecture"]),
            ("FMS", ["Flexible manufacturing system components", "Material handling and AGVs"]),
            ("Production planning and Control", ["Routing and scheduling", "Shop floor control", "Make or buy", "Bill of materials"]),
            ("Inventory control and operations research - CPM-PERT", ["EOQ and inventory models", "ABC analysis and safety stock", "Linear programming", "CPM and PERT network analysis", "Queuing theory"]),
            ("Failure concepts and characteristics-Reliability, Failure analysis, Machine Vibration, Data acquisition, Fault Detection, Vibration Monitoring, Field Balancing of Rotors, Noise Monitoring, Wear and Debris Analysis, Signature Analysis, NDT Techniques in Condition Monitoring", ["Reliability and failure rate", "Failure analysis", "Machine vibration and data acquisition", "Fault detection and vibration monitoring", "Field balancing of rotors", "Noise monitoring", "Wear and debris analysis", "Signature analysis", "NDT techniques in condition monitoring"]),
        ]),
        ("Mechatronics and Robotics", [
            ("Microprocessors and Microcontrollers: Architecture, programming, I/O, Computer interfacing, Programmable logic controller", ["Microprocessor architecture", "Microcontroller architecture and programming", "I/O interfacing", "Programmable logic controller (PLC) and ladder logic"]),
            ("Sensors and actuators, Piezoelectric accelerometer, Hall effect sensor, Optical Encoder, Resolver, Inductosyn, Pneumatic and Hydraulic actuators, stepper motor", ["Piezoelectric accelerometer", "Hall effect sensor", "Optical encoder", "Resolver and Inductosyn", "Pneumatic and hydraulic actuators", "Stepper motor and servo motor"]),
            ("Control Systems- Mathematical modeling of Physical systems, control signals, controllability and observability", ["Mathematical modelling of physical systems", "Transfer functions and block diagrams", "Control signals", "Controllability and observability", "Stability and feedback control"]),
            ("Robotics, Robot Classification, Robot Specification, notation; Direct and Inverse Kinematics; Homogeneous Coordinates and Arm Equation of four Axis SCARA Robot", ["Robot classification and specification", "Robot notation and degrees of freedom", "Direct kinematics", "Inverse kinematics", "Homogeneous coordinate transformation", "Four-axis SCARA robot arm equation"]),
        ]),
    ],
}


def slug(s):
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    return s[:40]


def normalize(s):
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'").replace("&", "and")
    s = re.sub(r"\s*\n\s*\d+\s*\n\s*", " ", s)   # drop standalone page numbers
    s = re.sub(r"\s+", " ", s).strip().lower()
    s = re.sub(r"\s*-\s*", "-", s)               # ignore spacing around hyphens
    s = re.sub(r"\s*([,;:])\s*", r"\1", s)        # ignore spacing around commas/semicolons/colons
    return s


def build():
    # Verify the official PDF is present and its Mechanical Engineering section is readable.
    text = ""
    if PDF.exists():
        doc = pymupdf.open(str(PDF))
        text = "\n".join(doc[i].get_text("text") for i in (44, 45))
        doc.close()
    assert "Mechanical Engineering" in text, "Official syllabus PDF section not found"
    text = re.sub(r"(?m)^\s*4[56]\s*$", " ", text)  # strip page numbers 45/46

    papers = []
    for pname, subjects in SYLLABUS.items():
        pcode = "P1" if pname == "Paper I" else "P2"
        pnode = {"id": pcode, "name": pname, "source": "official ESE 2027 notification", "subjects": []}
        for sidx, (sname, topics) in enumerate(subjects, 1):
            sid = f"{pcode}-S{sidx:02d}"
            snode = {
                "id": sid,
                "name": sname,
                "source": "official",
                "official_text_present": normalize(sname) in normalize(text),
                "topics": [],
            }
            for tidx, (tname, added_subs) in enumerate(topics, 1):
                tid = f"{sid}-T{tidx:02d}"
                tnode = {
                    "id": tid,
                    "name": tname,
                    "source": "official",
                    "official_text_present": normalize(tname) in normalize(text),
                    "subtopics": [],
                }
                # First subtopic mirrors the official topic so every leaf is a valid tag.
                tnode["subtopics"].append({
                    "id": f"{tid}-ST01",
                    "name": tname,
                    "source": "official",
                    "official_text_present": tnode["official_text_present"],
                })
                for k, sub in enumerate(added_subs, 2):
                    sub_norm = normalize(sub)
                    is_official = sub_norm in normalize(text)
                    tnode["subtopics"].append({
                        "id": f"{tid}-ST{k:02d}",
                        "name": sub.strip(),
                        "source": "official" if is_official else "added",
                        "official_text_present": is_official,
                    })
                snode["topics"].append(tnode)
            pnode["subjects"].append(snode)
        papers.append(pnode)

    data = {
        "meta": {
            "source_url": SRC_URL,
            "source_pdf": str(PDF).replace("\\", "/"),
            "notification": "Engineering Services Examination, 2027, Examination Notice No. 02/2027-ENGG.",
            "pages": "45-46 (Mechanical Engineering syllabus)",
            "note": (
                "Per the official notification, the contents of Paper I and Paper II "
                "together form the syllabus for Stage-I (Prelims, objective Paper-II) "
                "and separately for Stage-II (Mains, conventional Paper-I and Paper-II). "
                "Prelims Paper-II questions are tagged to either P1 or P2 leaf IDs by the "
                "concept needed to solve them."
            ),
            "id_format": "P{paper}-S{subject}-T{topic}-ST{subtopic}",
            "official_subject_names_preserved": True,
        },
        "papers": papers,
        "special": [{
            "id": "OO-S01-T01-ST01",
            "name": "Out of syllabus",
            "source": "added",
            "note": "For questions from old topics outside the current (ESE 2027) syllabus.",
        }],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    n_sub = sum(len(p["subjects"]) for p in papers)
    n_top = sum(len(s["topics"]) for p in papers for s in p["subjects"])
    n_leaf = sum(len(t["subtopics"]) for p in papers for s in p["subjects"] for t in s["topics"])
    n_added = sum(1 for p in papers for s in p["subjects"] for t in s["topics"] for st in t["subtopics"] if st["source"] == "added")
    print(f"Wrote {OUT}: {len(papers)} papers, {n_sub} subjects, {n_top} topics, {n_leaf} subtopics ({n_added} added)")
    missing = []
    for p in papers:
        for s in p["subjects"]:
            if not s["official_text_present"]:
                missing.append(s["name"])
            for t in s["topics"]:
                if not t["official_text_present"]:
                    missing.append(t["name"])
    print("Phrases not verbatim in PDF text layer (check hyphenation/line wraps):", len(missing))
    for m in missing[:40]:
        print("  -", m)


if __name__ == "__main__":
    build()
