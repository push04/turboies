import sys, inspect
sys.path.insert(0,'src')
import extract_paper as ep
print(ep.__file__)
print(inspect.getsource(ep.order_lines))
