import sys
import io
import unittest

def solve():
    try:
        lines = []
        while True:
            line = input()
            if not line.strip():
                break
            lines.append(int(line))
        if lines:
            print("1", max(lines))
            print("1", min(lines))
    except EOFError:
        pass

class TestCases(unittest.TestCase):
    def test_1(self):
        sys.stdin = io.StringIO("45\n30\n87\n98\n63\n\n\n")
        sys.stdout = io.StringIO()
        try:
            solve()
        except EOFError:
            pass
        self.assertEqual(sys.stdout.getvalue().strip(), "1 98\n1 30".strip())

if __name__ == "__main__":
    unittest.main()
