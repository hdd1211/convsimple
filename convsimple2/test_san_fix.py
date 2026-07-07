import sys, json
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

# Test strip_markdown_wrapper
from bigcodebench.sanitize import strip_markdown_wrapper, code_extract, sanitize

test1 = "```python\n\nimport random\nimport statistics\n\ndef task_func(LETTERS):\n    return {}\n```"
r1 = strip_markdown_wrapper(test1)
print("strip_markdown_wrapper:")
print(repr(r1[:120]))
print()

r2 = code_extract(test1)
print("code_extract:")
print(repr(r2[:200]))
print()

r3 = sanitize(test1, entrypoint='task_func')
print("sanitize:")
print(repr(r3[:200]))
print()

# Another test case
test2 = "import random\nimport statistics\n\ndef task_func(LETTERS):\n    return {}\n"
r4 = sanitize(test2, entrypoint='task_func')
print("sanitize (no markdown):")
print(repr(r4[:200]))
