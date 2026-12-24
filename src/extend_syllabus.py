"""Adds finer, GATE-aligned subtopics to question_bank/syllabus.json and to Supabase syllabus_nodes (idempotent).
python -I src/extend_syllabus.py [--db]"""
import json, sys
from pathlib import Path
X = {
'P1-S01-T01': ['Surface tension and capillarity', 'Compressibility and bulk modulus', 'Newtonian and non-Newtonian fluids'],
'P1-S01-T02': ['Differential and inclined manometers', 'Pressure measurement devices'],
'P1-S01-T03': ['Force on plane surfaces and centre of pressure', 'Force on curved surfaces', 'Fluid in rigid-body acceleration and rotation'],
'P1-S01-T04': ['Stability of floating bodies and metacentre', 'Archimedes principle problems'],
'P1-S01-T05': ['Continuity equation and flow kinematics', 'Streamline, stream function and potential function', 'Rotation, vorticity and circulation'],
'P1-S01-T06': ['Venturimeter, orifice meter and pitot tube', 'Orifices, mouthpieces and notches', 'Momentum equation and force on bends', 'Free and forced vortex'],
'P1-S01-T07': ['Couette and Poiseuille flow', 'Flow between parallel plates', 'Dimensional analysis and similitude', 'Dimensionless numbers and model laws'],
'P1-S01-T08': ['Boundary layer thickness and separation', 'Drag and lift on bodies', 'Reynolds number and transition', 'Flow over flat plate'],
'P1-S01-T09': ['Major and minor losses', 'Pipes in series, parallel and networks', 'Water hammer', 'Compressible flow and Mach number', 'Normal shock and nozzle flow', 'Open channel flow'],
'P1-S02-T01': ['Work, heat and path functions', 'Quasi-static processes', 'Control volume and flow work'],
'P1-S02-T02': ['Steam tables and quality of steam', 'T-s, h-s and P-v diagrams', 'Throttling and Joule-Thomson effect'],
'P1-S02-T03': ['Steady flow energy equation', 'Kelvin-Planck and Clausius statements', 'Heat engines, refrigerators and heat pumps', 'Carnot theorem'],
'P1-S02-T04': ['Clausius inequality', 'Availability and exergy', 'Entropy generation in processes', 'Helmholtz and Gibbs functions, Maxwell relations'],
'P1-S02-T05': ['Otto cycle', 'Diesel and Dual cycles', 'Brayton cycle with reheat, intercooling and regeneration', 'Rankine cycle with reheat and regeneration', 'Vapour compression cycle', 'Stirling and Ericsson cycles'],
'P1-S02-T06': ['Equations of state and van der Waals', 'Specific heats and gas constant', 'Polytropic and adiabatic processes'],
'P1-S02-T07': ['Law of corresponding states', 'Generalised compressibility chart'],
'P1-S02-T08': ['Dalton and Amagat laws', 'Mixture properties and molecular mass', 'Psychrometry of mixtures of air and vapour'],
'P1-S02-T09': ['Fourier law and thermal conductivity', 'Newton cooling and convection coefficient', 'Stefan-Boltzmann law'],
'P1-S02-T10': ['Heat generation in solids', 'Lumped capacitance and Biot number', 'Transient heating and Heisler charts', 'Conduction in cylinders and spheres'],
'P1-S02-T11': ['Composite walls and contact resistance', 'Critical radius of insulation', 'Overall heat transfer coefficient'],
'P1-S02-T12': ['Fin efficiency and effectiveness', 'Fin heat transfer with tip conditions', 'Fin design problems'],
'P1-S02-T13': ['Natural convection and Grashof number', 'Forced convection over plates', 'Internal flow in tubes', 'Hydrodynamic and thermal boundary layers'],
'P1-S02-T14': ['Nusselt, Prandtl and Reynolds relations', 'Dittus-Boelter correlation', 'Analogies between momentum and heat transfer'],
'P1-S02-T15': ['Black body and Planck law', 'View factors', 'Radiation exchange between surfaces', 'Radiation shields', 'Emissivity, absorptivity and Kirchhoff law'],
'P1-S02-T16': ['Pool boiling regimes', 'Film and dropwise condensation', 'Nusselt film condensation'],
'P1-S02-T17': ['LMTD method', 'Effectiveness-NTU method', 'Parallel, counter and cross flow exchangers', 'Fouling factor'],
'P1-S03-T01': ['Four-stroke and two-stroke cycles', 'Combustion in SI engines and knocking', 'Combustion in CI engines and delay period', 'Carburetion and fuel injection'],
'P1-S03-T02': ['Ignition, cooling and lubrication systems', 'Supercharging and turbocharging', 'Valve timing and engine layout'],
'P1-S03-T03': ['Indicated and brake power', 'Mechanical, thermal and volumetric efficiency', 'Specific fuel consumption', 'Heat balance and Morse test'],
'P1-S03-T04': ['Octane and cetane numbers', 'Alternative fuels, CNG, LPG, biodiesel', 'Calorific value'],
'P1-S03-T05': ['NOx, CO and HC formation', 'Catalytic converters and EGR', 'Emission norms'],
'P1-S03-T06': ['COP and refrigeration capacity', 'Effect of superheat and subcooling', 'Multi-stage and cascade systems'],
'P1-S03-T07': ['Properties of refrigerants and ODP', 'Air refrigeration cycles'],
'P1-S03-T08': ['Expansion devices', 'Reciprocating compressor work and clearance', 'Evaporative and air-cooled condensers'],
'P1-S03-T09': ['Vapour absorption systems', 'Steam jet refrigeration', 'Thermoelectric and vortex tube refrigeration'],
'P1-S03-T10': ['Specific humidity and relative humidity', 'Dew point and wet bulb temperature', 'Psychrometric processes and bypass factor', 'Sensible heat factor and room ratio line'],
'P1-S03-T11': ['Effective temperature and comfort zones'],
'P1-S03-T12': ['Air conditioning systems and duct design', 'Fans and air distribution'],
'P1-S03-T13': ['Cooling load estimation', 'Heat gain through walls and glass'],
'P1-S04-T01': ['Centrifugal pump head and efficiency', 'NPSH and cavitation', 'Pumps in series and parallel', 'Specific speed of pumps', 'Reciprocating pump air vessels and slip'],
'P1-S04-T02': ['Pelton wheel efficiency and design', 'Jet ratio and nozzle'],
'P1-S04-T03': ['Reaction turbines and draft tube', 'Governing and specific speed of turbines', 'Unit quantities and model testing'],
'P1-S04-T04': ['Euler turbine equation', 'Velocity triangles for turbines'],
'P1-S04-T05': ['Degree of reaction', 'Compounding of steam turbines'],
'P1-S04-T06': ['Steam nozzles and critical pressure ratio', 'Blade efficiency and Parsons turbine', 'Gas turbine cycle and combustor'],
'P1-S04-T07': ['Thrust and propulsive efficiency', 'Turbojet, turbofan and ramjet', 'Rocket propulsion'],
'P1-S04-T08': ['Centrifugal compressor slip and pressure ratio', 'Axial compressor and surging', 'Multistage compression and intercooling'],
'P1-S05-T01': ['Steam power plant layout', 'Combined gas and steam cycles', 'Cogeneration'],
'P1-S05-T02': ['Coal types and analysis', 'Proximate and ultimate analysis', 'Combustion stoichiometry'],
'P1-S05-T03': ['Orsat analysis and excess air', 'Air-fuel ratio'],
'P1-S05-T04': ['Boiler efficiency and equivalent evaporation', 'Draught and chimney height', 'Boiler mountings and accessories', 'Fluidised bed and water tube boilers'],
'P1-S05-T05': ['Condensers and cooling towers', 'Feed water heaters', 'Nuclear power basics', 'Hydro and diesel power plants', 'Load curves, load factor and economics'],
'P1-S06-T01': ['Solar constant and extraterrestrial radiation', 'Beam, diffuse and global radiation', 'Solar angles and sun path'],
'P1-S06-T02': ['Flat plate collector performance', 'Concentrating collectors and concentration ratio'],
'P1-S06-T03': ['Sensible, latent and thermochemical storage'],
'P1-S06-T04': ['Solar water heating, drying and distillation', 'Solar refrigeration and power'],
'P1-S06-T05': ['Solar cell characteristics and efficiency', 'PV modules and systems'],
'P1-S06-T06': ['Wind turbine power and Betz limit', 'Biogas and biomass energy', 'Geothermal, tidal and ocean energy'],
'P1-S06-T07': ['Fuel cell types and efficiency', 'Hydrogen production and storage'],
'P2-S01-T01': ['Resultant and equilibrium of forces', 'Free body diagrams and trusses', 'Moment, couple and Varignon theorem'],
'P2-S01-T02': ['Wedge, screw and belt friction', 'Ladder and block on incline problems', 'Rolling resistance'],
'P2-S01-T03': ['Moment of inertia of sections', 'Parallel and perpendicular axis theorems', 'Pappus theorems'],
'P2-S01-T04': ['Kinematics of rectilinear and curvilinear motion', 'Projectile motion', 'Work-energy and impulse-momentum', 'Impact and coefficient of restitution', 'Rotation of rigid bodies', 'D Alembert principle'],
'P2-S01-T05': ['Mohr circle and principal stresses', 'Elastic constants and their relations', 'Thermal stresses', 'Strain energy and impact loading', 'Torsion of shafts and springs'],
'P2-S01-T06': ['SFD and BMD for beams', 'Point of contraflexure and relations of load, shear and moment'],
'P2-S01-T07': ['Flexure formula and section modulus', 'Shear stress distribution', 'Beam deflection by integration and Macaulay', 'Moment area and conjugate beam', 'Columns and Euler buckling', 'Composite beams'],
'P2-S01-T08': ['Hoop and longitudinal stress in thin shells', 'Lame equations for thick cylinders', 'Rotating discs and rings', 'Springs under axial load'],
'P2-S02-T01': ['Unit cells, BCC, FCC, HCP', 'Packing factor and coordination number', 'Miller indices', 'Crystal defects and dislocations', 'Diffusion'],
'P2-S02-T02': ['Iron-carbon diagram', 'Lever rule and phase fractions', 'Eutectic, eutectoid and peritectic reactions', 'Solid solutions and Hume-Rothery rules'],
'P2-S02-T03': ['TTT and CCT diagrams', 'Annealing, normalising, hardening and tempering', 'Case hardening', 'Hardenability and Jominy test'],
'P2-S02-T04': ['Cast irons', 'Steels and alloy steels', 'Aluminium, copper and titanium alloys'],
'P2-S02-T05': ['Polymers and plastics', 'Ceramics and glasses', 'Composites and rule of mixtures'],
'P2-S02-T06': ['Nanomaterial properties and synthesis'],
'P2-S02-T07': ['Tensile test and stress-strain curve', 'Hardness tests', 'Impact tests and ductile-brittle transition', 'Fatigue and creep behaviour', 'Fracture mechanics and toughness'],
'P2-S02-T08': ['Types of corrosion', 'Corrosion control methods'],
'P2-S03-T01': ['Lower and higher pairs, DOF', 'Grubler criterion'],
'P2-S03-T02': ['Gruebler and Kutzbach mobility equation', 'Four-bar linkage and Grashof law'],
'P2-S03-T03': ['Slider crank and double slider inversions', 'Quick return and Whitworth mechanisms', 'Straight line and steering mechanisms'],
'P2-S03-T04': ['Instantaneous centres and Kennedy theorem', 'Coriolis acceleration'],
'P2-S03-T05': ['Relative velocity method', 'Klein construction for slider crank'],
'P2-S03-T06': ['Cam follower motion types', 'Cam profile and pressure angle'],
'P2-S03-T07': ['Single degree of freedom free vibration', 'Damped vibration and logarithmic decrement', 'Forced vibration and transmissibility', 'Critical speed of shafts', 'Torsional vibration', 'Two degree of freedom systems', 'Balancing of rotating and reciprocating masses'],
'P2-S03-T08': ['Law of gearing and involute profile', 'Interference and undercutting', 'Gear trains and epicyclic gears', 'Helical, bevel and worm gears'],
'P2-S03-T09': ['Turning moment diagram and flywheel', 'Inertia force in slider crank', 'Engine force analysis'],
'P2-S03-T10': ['Gyroscopic couple on ships, aeroplanes and vehicles'],
'P2-S03-T11': ['Watt, Porter and Proell governors', 'Sensitiveness, hunting and isochronism'],
'P2-S04-T01': ['Factor of safety and stress concentration', 'Soderberg and Goodman diagrams', 'Cotter and knuckle joints'],
'P2-S04-T02': ['Maximum principal stress and strain theories', 'Maximum shear and distortion energy theories'],
'P2-S04-T03': ['Endurance limit and modifying factors', 'Miner rule and cumulative damage'],
'P2-S04-T04': ['Riveted joints', 'Welded joints', 'Bolted joints and preload', 'Power screws', 'Keys and couplings'],
'P2-S04-T05': ['Shafts under combined bending and torsion', 'Shaft design by ASME code'],
'P2-S04-T06': ['Lewis equation and gear tooth strength', 'Helical, bevel and worm gear design'],
'P2-S04-T07': ['Rolling bearing life and selection', 'Journal bearing and Sommerfeld number', 'Hydrodynamic lubrication', 'Belt, rope and chain drives'],
'P2-S04-T08': ['Band, block and disc brakes', 'Clutches and torque capacity'],
'P2-S04-T09': ['Flywheel energy and size', 'Helical and leaf springs design'],
'P2-S05-T01': ['Pattern allowances and moulding sand', 'Gating design and riser design', 'Casting defects', 'Special casting processes'],
'P2-S05-T02': ['Rolling, forging and extrusion', 'Wire and tube drawing', 'Sheet metal operations and deep drawing', 'Power press and blanking force'],
'P2-S05-T03': ['Arc welding and electrode', 'Resistance, gas and solid-state welding', 'Soldering, brazing and weld defects'],
'P2-S05-T04': ['Cutting tool geometry and Merchant theory', 'Tool life and Taylor equation', 'Cutting forces and power', 'Lathe, milling and drilling operations', 'Grinding', 'Non-traditional machining, EDM, ECM, USM, LBM', 'Powder metallurgy and additive manufacturing'],
'P2-S05-T05': ['Hole basis and shaft basis systems', 'Interference, clearance and transition fits'],
'P2-S05-T06': ['Linear and angular measurement', 'Surface roughness measurement', 'Gauges and comparators', 'Limit gauge design'],
'P2-S05-T07': ['CNC part programming', 'CAD, CAM and rapid prototyping', 'Group technology'],
'P2-S05-T08': ['Flexible manufacturing system layouts'],
'P2-S05-T09': ['Forecasting methods', 'PERT and CPM', 'Line balancing and scheduling', 'Break-even analysis'],
'P2-S05-T10': ['Economic order quantity', 'ABC analysis and safety stock', 'Linear programming', 'Transportation and assignment problems', 'Queueing models', 'Work study and method study', 'Value engineering'],
'P2-S05-T11': ['Reliability and failure rate', 'Preventive and predictive maintenance', 'Total productive maintenance'],
'P2-S06-T01': ['Intel 8085 and 8086 architecture', 'Interfacing and assembly instructions', 'Number systems and logic gates'],
'P2-S06-T02': ['Strain gauge, LVDT and encoders', 'Stepper and servo motors', 'Hydraulic and pneumatic actuators', 'Op-amp signal conditioning', 'ADC and DAC'],
'P2-S06-T03': ['Transfer function and block diagram', 'Time response and steady-state error', 'Routh stability criterion', 'Root locus', 'Bode and Nyquist plots', 'PID controllers'],
'P2-S06-T04': ['Robot kinematics and DH parameters', 'Robot dynamics and trajectory planning', 'Grippers, end effectors and sensors', 'Robot work envelope and DOF'],
}
QB = Path('question_bank'); syl = json.loads((QB / 'syllabus.json').read_text(encoding='utf-8'))
nodes = []; new = 0
for p in syl['papers']:
    for sub in p['subjects']:
        for t in sub['topics']:
            have = {x['name'].lower() for x in t.get('subtopics', [])}; n = len(t.get('subtopics', []))
            for name in X.get(t['id'], []):
                if name.lower() in have: continue
                n += 1; new += 1; sid = f"{t['id']}-ST{n:02d}"
                if any(x['id'] == sid for x in t['subtopics']): sid = f"{t['id']}-ST{n + 20:02d}"
                t['subtopics'].append({'id': sid, 'name': name, 'source': 'added', 'official_text_present': False})
                nodes.append((sid, t['id'], name, p['id'][:2], 900 + n))
miss = [k for k in X if not any(k == t['id'] for p in syl['papers'] for s in p['subjects'] for t in s['topics'])]
print('new subtopics', new, 'unknown topic keys', miss)
(QB / 'syllabus.json').write_text(json.dumps(syl, ensure_ascii=False, indent=1), encoding='utf-8')
if '--db' in sys.argv:
    import psycopg
    env = dict(l.strip().split('=', 1) for l in open('.env', encoding='utf-8') if '=' in l and not l.startswith('#'))
    with psycopg.connect(env['SUPABASE_DB_URL'], autocommit=True) as c:
        for sid, par, name, paper, sort in nodes:
            c.execute("insert into syllabus_nodes(id,level,parent_id,name,paper,sort) values (%s,'subtopic',%s,%s,%s,%s) on conflict (id) do nothing", (sid, par, name, paper, sort))
        print('db nodes', c.execute("select count(*) from syllabus_nodes where level='subtopic'").fetchone()[0])
