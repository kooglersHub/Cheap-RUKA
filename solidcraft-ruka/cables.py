"""Cable lengths in the reopened RUKA frame. Angles in flexion degrees."""

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

from mechanism import REFERENCE, joint_names
from routing import POSES, paths

NAMES = joint_names()
JOINTS = {NAMES[j["id"]]: j for j in REFERENCE["joints"]}
# Independent study windows, not the URDF hard stops.
LIMITS = {"MCP": 45, "PIP": 60, "DIP": 40, "CMC": 15, "IP": 30}
LEVELS = 10
# Inside the open palm and wrist the flexible tubes are absent from STEP.
# Initial search sections through the measured opening.
VIA = [
    (-25, -5, -31, -6),
    (-14, -9, -14, -8),
    (-22, -12, -23, -10),
    (-19, 0, -18, -3),
    (11, -10, 11, -7),
    (4, 0, 5, -2),
    (0, -9, 0, -8),
    (8, -4, 12, -3),
    (-3, -4, 9, -4),
    (1, 1, 13, -1),
    (13, 0, 14, -4),
]


def norm(v):
    return np.linalg.norm(v)


def unit(v):
    return v / norm(v)


def spool(p):
    r = p.core + p.diameter / 2
    exit_point = p.top - [0, 0, 5]
    v = exit_point - p.center
    v -= p.axis * (p.axis @ v)
    u = unit(v)
    # Positive rotation moves material from the exit towards the reel.
    radial = u * (r / norm(v)) + np.cross(p.axis, u) * np.sqrt(1 - (r / norm(v)) ** 2)
    return p.center, p.axis, r, p.center + r * radial, exit_point


def wrap(p):
    center, axis, r, tangent, _ = spool(p)
    a = unit(np.cross(axis, np.cross(p.bore - center, axis)))
    b = (tangent - center) / r
    angle = np.arctan2(np.cross(b, a) @ axis, b @ a) % (2 * np.pi)
    return np.vstack(
        [
            p.bore,
            center
            + r
            * Rotation.from_rotvec(
                np.linspace(angle, 0, max(5, int(angle * 7)))[:, None] * axis
            ).apply(b),
        ]
    )


def fixed(p, via=None):
    *_, t, e = spool(p)
    if via is None:
        x, y, u, v = VIA[p.number - 1]
        ctrl = np.array([[x, y, 191], [u, v, min(210, p.palm[0, 2] - 5)]])
        nodes = np.vstack([p.wrist[-1], ctrl, p.palm[0]])
        via = CubicSpline(nodes[:, 2], nodes, bc_type="natural")(
            np.linspace(nodes[0, 2], nodes[-1, 2], 14)
        )[1:-1]
    return np.vstack([t, e, p.top, p.wrist, via, p.palm, p.end])


def chain(p):
    names = ("CMC", "MCP", "IP") if p.number > 8 else ("MCP", "PIP", "DIP")
    return [p.route["finger"] + " " + s for s in names[: len(p.moving)]]


def sign(name):
    return -1 if name.endswith("CMC") or JOINTS[name]["axis_step"][0] < -0.8 else 1


def hinge(name):
    j = JOINTS[name]
    return np.array(j["origin_step_mm"]), unit(np.array(j["axis_step"])) * sign(name)


def around(start, finish, origin, axis, forward, r):
    # Unroll the cylindrical contact patch. If the taut chord clears the
    # palmar side, contact disappears. Axial offset is spread along the path.
    normal = unit(np.cross(axis, forward))
    along = np.cross(normal, axis)
    a, b = np.array([start, finish]) - origin

    x, y = np.array([a, b]) @ normal, np.array([a, b]) @ along
    d = np.hypot(x, y)
    if min(d) <= r:
        raise ValueError((d, r))
    phi = np.arctan2(y, x)
    phi[0] = phi[0] - 2 * np.pi if phi[0] > np.pi / 2 else phi[0]
    phi[1] = phi[1] + 2 * np.pi if phi[1] < -np.pi / 2 else phi[1]
    left, right = phi + [1, -1] * np.arccos(r / d)
    if right <= left:
        return norm(finish - start), np.empty((0, 3))
    legs = np.sqrt(d**2 - r**2)
    total = legs.sum() + r * (right - left)
    angles = np.linspace(left, right, max(3, int((right - left) * 18) + 2))
    z = a @ axis + (legs[0] + r * (angles - left)) / total * ((b - a) @ axis)
    arc = (
        origin
        + np.outer(z, axis)
        + r * (np.outer(np.cos(angles), normal) + np.outer(np.sin(angles), along))
    )
    return np.hypot(total, (b - a) @ axis), arc


def bridge(p, i, angle):
    name = chain(p)[i]
    origin, axis = hinge(name)
    start = p.moving[i - 1][1][-1] if i else p.end[-1]
    end = p.moving[i][1][0]
    rotated = origin + Rotation.from_rotvec(np.deg2rad(angle) * axis).apply(
        end - origin
    )
    if name.endswith("CMC"):
        return norm(rotated - start), np.empty((0, 3))
    forward = -POSES[p.moving[i][0]][0, :3]
    if not i and len(p.moving) > 1:
        axis = -axis  # dorsal at MCP, PIP/DIP strand
    if p.number > 8 and i == 1 and p.number == 11:
        axis = -axis
    radius = (2.15 if name.endswith(" IP") else 3.08) + p.diameter / 2
    return around(start, rotated, origin, axis, forward, radius)


def length(points):
    return np.linalg.norm(np.diff(points, axis=0), axis=1).sum()


def stroke(p, angles):
    return sum(
        bridge(p, i, 0)[0] - bridge(p, i, angles[name])[0]
        for i, name in enumerate(chain(p))
        if name in angles
    )


def limit(name):
    if name == "Daumen MCP":
        return 25
    return LIMITS[name.split()[-1]]


def envelope(p):
    # Exact separation by rigid link: all upstream transformations cancel in
    # each span. Independent extrema can therefore be combined without a ratio.
    low = high = 0.0
    arms = {}
    for i, name in enumerate(chain(p)):
        q = np.linspace(0, limit(name), int(limit(name) * 4 + 1))
        lengths = np.array([bridge(p, i, angle)[0] for angle in q])
        s = lengths[0] - lengths
        low += s.min()
        high += s.max()
        arm = np.gradient(s, np.deg2rad(q))
        arms[name] = [arm.min(), arm[0], arm.max(), s.min(), s.max()]
    return low, high, arms


def study(kind, selected=None):
    frames = []
    for k in range(2 * LEVELS + 1):
        u = 1 - abs(1 - k / LEVELS)
        q = {}
        for name in JOINTS:
            if selected and name not in selected:
                continue
            f = u
            if name.endswith("DIP"):
                f = u**2 if kind == "Griff" else np.sqrt(u)
            if name.endswith("PIP") and kind != "Griff":
                f = u**2
            q[name] = limit(name) * f
        frames.append(q)
    return frames


if __name__ == "__main__":
    for p in paths():
        a, b, arms = envelope(p)
        print(
            p.label,
            round(a, 2),
            round(b, 2),
            {k: np.round(v, 2).tolist() for k, v in arms.items()},
            np.round(wrap(p)[-1], 2),
        )
