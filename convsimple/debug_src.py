import sys, importlib
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

# Check what exec call is in eval/__init__.py
from bigcodebench.eval import __init__ as evmod
import inspect
src = inspect.getsource(evmod.unsafe_execute)
print('=== unsafe_execute source ===')
print(src)
print()
print('=== Has compile? ===')
print('compile' in src)
