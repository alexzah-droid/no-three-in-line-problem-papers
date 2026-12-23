"""Common old endpoint lemma. Each printed row is excluded in the proof."""
for t in range(1, 13):
    budget = 5*t - (2 if t <= 11 else 4)
    for m in range(t, budget//2 + 1):
        s = m - t
        for x in range(min(s, m) + 1):
            for y in range(m - x + 1):
                z = m - x - y
                if 2*x + 3*y + 4*z > budget or 7*x + 3*y > 7*s:
                    continue
                R = 14*s - 5*x - 4*y - 3*z
                L = 2*(20*x + 13*y + 7*z - 35*s)
                for r in range(R//2 + 1):
                    q = R - 2*r
                    for a in range(min(q, 5*x) + 1):
                        e = 5*x - a
                        p = z - e + x*(x - 1)//2
                        if p < 0:
                            continue
                        for b in range(min(q - a, 4*y) + 1):
                            c = q - a - b
                            for f in range(min(4*y - b, 3*z - e - c) + 1):
                                g = 3*z - e - c - f
                                if (4*y - b - f) % 2 or g % 2:
                                    continue
                                if 2*x + 3*y > s*r + 3*(b + c) + min(f,g,(f+g)//3):
                                    continue
                                if 2*x + 6*y > 6*r + 3*b + 2*c + 2*f - max(0,f-3*p):
                                    continue
                                W = 20*x + 18*y - 8*a - 9*b - 4*c - f + 4*e
                                if 9*L <= W + 6*((5*g + 2*f)//9):
                                    print(t,s,x,y,z,e,f,a,b,c,r)
