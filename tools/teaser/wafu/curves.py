"""なめらかな線と、多角形の三角形への分割です。"""
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

def catmull(p, n=8, closed=True):
    """点を通る、なめらかな線の点の列です。"""
    p = np.asarray(p, float); N = len(p); out = []
    g = (lambda i: p[i % N]) if closed else (lambda i: p[min(max(i, 0), N - 1)])
    for i in range(N if closed else N - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n): t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: out.append(p[-1])
    return [tuple(x) for x in out]

def tri2d(p): return p, [tuple(t) for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in p]])]
