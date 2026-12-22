"""Small exact controls for the column-jump method. Run with python3 -B."""
from fractions import Fraction as Q
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent import chart, clock, envelope
from pathlib import Path
import sys
import unittest
kernel = None


class Controls(unittest.TestCase):
    def test_constant(self):
        # A diagonal one-cell box covers the whole square. The corner
        # (0,0) attains full projected length at every positive slope.
        for n in (1, 7, 31):
            self.assertEqual(chart([[100000]],0,0,1,n),1)

    def test_signed_steps(self):
        for rows in ([[0,7],[9,0]], [[5,1],[0,9]], [[0,0],[0,0]]):
            for x,y in [(0,0),(2,5),(5,2),(4,4)]:
                d,n = 3, 5
                q = chart(rows,x,y,d,n)
                # A lower sum using the common portion of each cell hit
                # at both slope endpoints, through a fixed box corner.
                lower = Q()
                for j in range(n):
                    value = Q()
                    for i,row in enumerate(rows):
                        for b,w in enumerate(row):
                            left,right = Q(i),Q(i+1)
                            for m in (Q(j,n),Q(j+1,n)):
                                if not m:
                                    if not b<=Q(y,d)<=b+1:
                                        right=left
                                else:
                                    left=max(left,Q(x,d)+(b-Q(y,d))/m)
                                    right=min(right,Q(x,d)+(b+1-Q(y,d))/m)
                            value += w*max(0,right-left)
                    lower += value**2
                self.assertGreaterEqual(q,lower/(n*200000**2))
                if kernel:
                    self.assertEqual(q,chart(rows,x,y,d,n,kernel))

    def test_asymmetric_input(self):
        for idx in range(3):
            fields = [[[0]*n for _ in range(n)] for n in (2,2,3)]
            fields[idx][0][1] = 1
            with self.assertRaisesRegex(ValueError, "symmetry"):
                envelope(fields, "B", 0, 0, 1, 1)

    def test_diagonal(self):
        self.assertEqual(clock([[0,40],[50,6]],1,1,2),6)


if __name__ == "__main__":
    kernel = Path(sys.argv.pop()).resolve() if len(sys.argv)>1 else None
    unittest.main()
