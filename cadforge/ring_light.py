"""Pictures of 3D shapes lit by a ring light round the camera. Needs only numpy.

The ring is a circle of small lights, each with real shadows. Paint goes from dull to glossy (GGX, the formula
Blender uses), and a little even light stands in for the room. Left out: light that bounces from one surface to
another, and see-through materials. How to use it: docs/ring-light.md.
"""

import math
from typing import NamedTuple

import numpy as np


class Ring(NamedTuple):
    """The light. Lengths are in the unit of your shapes; the defaults are inches."""

    inner: float = 4.7  # the glowing band, from its inner ...
    outer: float = 6.0  # ... to its outer radius
    up: float = 0.0  # how far the middle of the ring sits above the lens
    glow: tuple = (22.0, 22.0, 22.0)  # brightness of the band: red, green, blue
    room: tuple = (0.054, 0.057, 0.06)  # even light from everywhere
    count: int = 24  # small lights: more is smoother and slower
    skin: float = 0.1  # shadow tolerance: raise it for stripes on lit faces, lower it for shadows that start late
    reach: float = 48.0  # half angle each small light looks at, in degrees; nothing outside it throws a shadow
    dots: int = 900  # sharpness of the shadows


def lin(c):
    """Screen colour to plain light."""
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    """Plain light to screen colour."""
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def paint(gloss, dull=(0.85, 0.024), shiny=(0.22, 0.04)):
    """Roughness and mirror strength for each face. gloss: True for the shiny faces."""
    gloss = np.asarray(gloss, bool)
    return np.where(gloss, shiny[0], dull[0]), np.where(gloss, shiny[1], dull[1])


def frame(eye, look):
    """The directions back, right and up of someone at `eye` who looks at `look` (not straight up or down)."""
    back = eye - look
    back = back / np.linalg.norm(back)
    right = np.cross([0, 0, 1.0], back)
    right /= np.linalg.norm(right)
    return back, right, np.cross(back, right)


def faces(T):
    """The outward direction of each triangle, and which triangles have any size."""
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    size = np.linalg.norm(N, axis=1)
    return N / (size[:, None] + 1e-12), size > 1e-9


def _clip(ids, v, d, near):
    """Cut off the part of each triangle that is nearer than `near` or behind the eye."""
    front = d > near
    count = front.sum(1)
    out = [(ids[count == 3], v[count == 3], d[count == 3])]
    for alone in (1, 2):  # one corner in front, or one corner behind
        k = np.flatnonzero(count == alone)
        if not len(k):
            continue
        first = np.argmax(front[k] if alone == 1 else ~front[k], axis=1)  # the odd corner out
        turn = (first[:, None] + np.arange(3)) % 3
        row = k[:, None]
        (A, B, C), (a, b, c) = v[row, turn].transpose(1, 0, 2), d[row, turn].T
        near_ = np.full(len(k), float(near))
        AB = A + ((near - a) / (b - a))[:, None] * (B - A)
        AC = A + ((near - a) / (c - a))[:, None] * (C - A)
        if alone == 1:
            out.append((ids[k], np.stack([A, AB, AC], 1), np.stack([a, near_, near_], 1)))
        else:
            out.append((ids[k], np.stack([B, C, AC], 1), np.stack([b, c, near_], 1)))
            out.append((ids[k], np.stack([B, AC, AB], 1), np.stack([b, near_, near_], 1)))
    return [np.concatenate(q) for q in zip(*out)]


def fill(T, N, good, eye, look, half, W, H, where=True, near=0.5):
    """The nearest face at the middle of every dot of a W x H picture; `half` is half the picture's width in degrees.

    where=True gives the face number (-1 for none) and the place on it, where=False only the distance.
    """
    back, right, up = frame(eye, look)
    f = W / 2 / math.tan(math.radians(half))
    ids = np.flatnonzero(good & (((eye - T[:, 0]) * N).sum(1) > 0))
    v = T[ids] - eye
    ids, v, d = _clip(ids, v, -(v @ back), near)
    X = v @ right / d * f + W / 2 - 0.5
    Y = H / 2 - v @ up / d * f - 0.5

    # the dots each triangle can touch
    x0 = np.maximum(np.ceil(X.min(1)), 0).astype(int)
    x1 = np.minimum(np.floor(X.max(1)), W - 1).astype(int)
    y0 = np.maximum(np.ceil(Y.min(1)), 0).astype(int)
    y1 = np.minimum(np.floor(Y.max(1)), H - 1).astype(int)
    ok = (x1 >= x0) & (y1 >= y0)
    ids, X, Y, d, x0, x1, y0, y1 = [q[ok] for q in (ids, X, Y, d, x0, x1, y0, y1)]
    wide = x1 - x0 + 1
    n = wide * (y1 - y0 + 1)
    area = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])

    z = np.full(H * W, np.inf)
    F = np.full(H * W, -1)
    total = np.cumsum(n)
    steps = np.arange(2e6, total[-1], 2e6) if len(n) else []  # about two million dots at a time
    cut = np.unique(np.r_[0, np.searchsorted(total, steps), len(n)]).astype(int)
    for a, b in zip(cut[:-1], cut[1:]):
        i = np.repeat(np.arange(a, b), n[a:b])
        k = np.arange(len(i)) - np.repeat(total[a:b] - n[a:b] - (total[a] - n[a]), n[a:b])
        x = x0[i] + k % wide[i]
        y = y0[i] + k // wide[i]
        s = np.where(np.abs(area[i]) < 1e-12, np.inf, area[i])
        b1 = ((x - X[i, 0]) * (Y[i, 2] - Y[i, 0]) - (X[i, 2] - X[i, 0]) * (y - Y[i, 0])) / s
        b2 = ((X[i, 1] - X[i, 0]) * (y - Y[i, 0]) - (x - X[i, 0]) * (Y[i, 1] - Y[i, 0])) / s
        inside = (b1 >= -1e-6) & (b2 >= -1e-6) & (b1 + b2 <= 1 + 1e-6) & np.isfinite(s)
        i, b1, b2 = i[inside], b1[inside], b2[inside]
        k = (y * W + x)[inside]
        far = 1 / ((1 - b1 - b2) / d[i, 0] + b1 / d[i, 1] + b2 / d[i, 2])
        closer = far < z[k]
        k, far, i = k[closer], far[closer], i[closer]
        s = np.argsort(-far)  # the nearest is written last and stays
        z[k[s]] = far[s]
        F[k[s]] = ids[i[s]]
    if not where:
        return z
    y, x = np.divmod(np.arange(H * W), W)
    far = np.where(np.isinf(z), 0, z)[:, None]
    P = eye + far * (((x + 0.5 - W / 2) / f)[:, None] * right + ((H / 2 - y - 0.5) / f)[:, None] * up - back)
    return F.reshape(H, W), P.reshape(H, W, 3)


def lamps(T, N, good, lens, look, upv, ring=Ring()):
    """The ring as small lights round the lens, each with a picture of what it can see.

    The same lamps serve every view of one moment. upv: the up side of the camera, square to where it looks.
    """
    aim = (look - lens) / np.linalg.norm(look - lens)
    side = np.cross(aim, upv)
    middle = lens + ring.up * upv
    radius = math.sqrt((ring.inner**2 + ring.outer**2) / 2)
    lights = []
    for a in 2 * math.pi * (np.arange(ring.count) + 0.5) / ring.count:
        s = middle + radius * (math.cos(a) * side + math.sin(a) * upv)
        lights.append((s, fill(T, N, good, s, look, ring.reach, ring.dots, ring.dots, False), frame(s, look)))
    return aim, ring, lights


def _smith(c, a2):
    return 2 * c / (c + np.sqrt(a2 + (1 - a2) * c * c) + 1e-9)


def soften(T, group=None, crease=50.0):
    """A direction for each corner, averaged over the faces that meet there, so round shapes look round.

    group: a number per triangle; only triangles of one group are averaged. Faces that differ by more than `crease`
    degrees are not mixed, so edges stay sharp.
    """
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    flat = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
    key = np.round(T.reshape(-1, 3) / (np.ptp(T) * 1e-6 + 1e-12)).astype(np.int64)
    key = np.c_[key, np.repeat(np.zeros(len(T), int) if group is None else group, 3)]
    same = np.unique(key, axis=0, return_inverse=True)[1].ravel()
    n, flat = np.repeat(n, 3, 0), np.repeat(flat, 3, 0)
    order = np.argsort(same, kind="stable")
    count = np.bincount(same)
    start = np.cumsum(count) - count
    out = flat.copy()
    for m in np.unique(count[count > 1]):  # all places where m corners meet, compared pair by pair
        spots = start[count == m]
        for part in np.array_split(spots, len(spots) * m * m // 2_000_000 + 1):
            i = order[part[:, None] + np.arange(m)]
            near = np.matmul(flat[i], flat[i].transpose(0, 2, 1)) > math.cos(math.radians(crease))
            total = np.matmul(near.astype(float), n[i])
            size = np.linalg.norm(total, axis=2, keepdims=True)
            out[i] = np.where(size > 1e-12, total / (size + 1e-300), flat[i])
    return out.reshape(-1, 3, 3)


def shade(T, col, coat, N, good, L, eye, look, half, W, H, shine=None, back=1, soft=None):
    """The picture from `eye`, as plain light values (H, W, 3). Multiply to expose, then srgb().

    col: a colour per triangle, 0 to 1. coat: from paint(). L: from lamps().
    shine: True for faces that glow by themselves. back: how bright the empty background is. soft: from soften().
    """
    aim, ring, lights = L
    glow, room, R = np.array(ring.glow), np.array(ring.room), ring.dots
    patch = math.pi * (ring.outer**2 - ring.inner**2) / ring.count
    f = R / 2 / math.tan(math.radians(ring.reach))
    F, P = fill(T, N, good, eye, look, half, W, H)
    m = F >= 0
    F, p = F[m], P[m]
    nn = N[F]
    if soft is not None:  # the direction between the three corners
        a, b, c = T[F, 0], T[F, 1], T[F, 2]
        full = np.cross(b - a, c - a)
        size = (full * full).sum(1) + 1e-18
        wb = (np.cross(p - a, c - a) * full).sum(1) / size
        wc = (np.cross(b - a, p - a) * full).sum(1) / size
        nn = (1 - wb - wc)[:, None] * soft[F, 0] + wb[:, None] * soft[F, 1] + wc[:, None] * soft[F, 2]
        nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
    colour = lin(col[F])
    rough2 = (coat[0][F] ** 2) ** 2
    mirror = coat[1][F]
    to_eye = eye - p
    to_eye /= np.linalg.norm(to_eye, axis=1)[:, None]
    ce = np.maximum((to_eye * nn).sum(1), 1e-3)
    dull = np.zeros(len(p))
    spec = np.zeros(len(p))
    for s, Z, (w, r, up) in lights:
        v = s - p
        dist = np.linalg.norm(v, axis=1)
        v /= dist[:, None]
        cs = (v * nn).sum(1)
        cl = -(v @ aim)
        on = np.flatnonzero((cs > 0) & (cl > 0))
        v, cs, cl, dist, n = v[on], cs[on], cl[on], dist[on], nn[on]
        e_, ce_, a2, f0 = to_eye[on], ce[on], rough2[on], mirror[on]

        # in shadow when the light sees something nearer in this direction
        u = p[on] + n * (0.6 * ring.skin) - s
        d = -(u @ w)
        d1 = np.where(d > 0.1, d, np.inf)
        x = np.floor(u @ r / d1 * f + R / 2).astype(int)
        y = np.floor(R / 2 - u @ up / d1 * f).astype(int)
        ok = (x >= 0) & (x < R) & (y >= 0) & (y < R) & (d > 0.1)
        lit = np.ones(len(d))
        lit[ok] = d[ok] < Z[(y * R + x)[ok]] + ring.skin + ring.skin * (1 - cs[ok])

        e = lit * cs * cl / dist**2 * patch
        dull[on] += e
        h = v + e_
        h /= np.linalg.norm(h, axis=1)[:, None]
        D = a2 / (math.pi * ((n * h).sum(1) ** 2 * (a2 - 1) + 1) ** 2)
        fresnel = f0 + (1 - f0) * (1 - (e_ * h).sum(1).clip(0, 1)) ** 5
        spec[on] += e * D * _smith(cs, a2) * _smith(ce_, a2) * fresnel / (4 * np.maximum(cs * ce_, 1e-4))
    out = colour / math.pi * dull[:, None] * glow + colour * room + spec[:, None] * glow
    if shine is not None:
        out[shine[F]] = glow
    img = np.zeros((H, W, 3))
    img[:] = room * back
    img[m] = out
    return img


def picture(T, col, lens, look, upv=(0, 0, 1), half=25.0, W=800, H=600, gloss=None, ring=Ring()):
    """All in one: what a camera with the ring round it sees, as plain light values.

    T: triangles (n, 3, 3), corners anticlockwise seen from outside. col: a colour per triangle, 0 to 1.
    """
    T, col, lens, look, upv = (np.asarray(q, float) for q in (T, col, lens, look, upv))
    aim = (look - lens) / np.linalg.norm(look - lens)
    upv = upv - (upv @ aim) * aim
    upv /= np.linalg.norm(upv)
    N, good = faces(T)
    coat = paint(np.zeros(len(T), bool) if gloss is None else gloss)
    return shade(T, col, coat, N, good, lamps(T, N, good, lens, look, upv, ring), lens, look, half, W, H)
