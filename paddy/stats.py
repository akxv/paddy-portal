"""The few statistics the portal needs, in plain Python."""
import math


def mean(v):
    return sum(v) / len(v)


def median(v):
    return q(v, .5)


def q(v, p):
    s = sorted(v)
    if not s:
        return None
    i = p * (len(s) - 1)
    a = int(i)
    return s[a] if a + 1 >= len(s) else s[a] + (s[a + 1] - s[a]) * (i - a)


def solve(A, b):
    n = len(b)
    M = [list(r) + [b[i]] for i, r in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        if abs(M[p][i]) < 1e-12:
            raise ValueError("not enough variation")
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                for c in range(i, n + 1):
                    M[r][c] -= f * M[i][c]
    return [M[i][n] / M[i][i] for i in range(n)]


def ols(X, y):
    """Least squares with a constant. Returns coefficients (constant first), R2 and residual sd."""
    Z = [[1.0] + list(r) for r in X]
    k = len(Z[0])
    A = [[sum(r[i] * r[j] for r in Z) for j in range(k)] for i in range(k)]
    c = [sum(r[i] * v for r, v in zip(Z, y)) for i in range(k)]
    b = solve(A, c)
    e = [v - dot(b, r) for r, v in zip(X, y)]
    my = mean(y)
    tot = sum((v - my) ** 2 for v in y)
    sse = sum(x * x for x in e)
    return b, (1 - sse / tot if tot else 0), math.sqrt(sse / max(1, len(y) - k)), e


def dot(b, r):
    return b[0] + sum(x * z for x, z in zip(b[1:], r))
