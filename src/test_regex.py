import re
pat = r"^\s*[\(\[]?[0-9a-dA-D][\)\]\.]?\s*$"
for s in ["1.","2.","(a)","Whatis the centroidon the line of symmetry"]:
    print(repr(s), bool(re.match(pat,s)))
