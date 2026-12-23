import itertools, requests, socket, sys
terms = """entropy enthalpy carnot rankine otto diesel brayton venturi vortex laminar pitot nozzle impeller stress strain torsion moment beam truss buckle mohr cam follower governor gyro linkage shaft bearing gasket rivet weld spline lathe mill forge cast anneal temper quench fin conduction piston crank cog gear ratchet lever pulley turbine rotor flywheel bolt spur helix valve torque pinion wedge anvil sprocket tensile yield fatigue creep shear lathe drill cutter""".split()
suffix = "rise rank apex peak crest summit climb ascend top up ladder lift forge edge path mark merit crown grade ward".split()
cands = sorted({a+b for a,b in itertools.product(terms, suffix) if 6 <= len(a+b) <= 10 and not b.startswith(a[-2:]+"zz")})
def free(n):
    d = n + ".online"
    try: socket.gethostbyname(d); return False
    except socket.gaierror: pass
    try: return requests.get(f"https://rdap.org/domain/{d}", timeout=12).status_code == 404
    except Exception: return None
ok = []
for n in cands:
    if free(n): ok.append(n)
open("question_bank/name_candidates.txt", "w").write("\n".join(ok))
print(len(cands), len(ok))
