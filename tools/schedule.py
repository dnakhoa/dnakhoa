"""Solve the charging schedule drawn in the hero image.

Ten parked EVs, one day in half-hour steps, noon to noon. Minimise the sum of
squared net demand, subject to charger limits, battery limits, each car's trips,
a minimum charge at departure, and every car ending the day with the charge it
started with.

The load curve is illustrative (a two-peak residential day), not measured data.
The schedule is a real solution for that curve.
"""
import json
import sys

import cvxpy as cp
import numpy as np

N, H = 48, 0.5                    # half-hour steps, hours per step
CAP, PMAX = 42.0, 7.0             # kWh usable, kW per charger
LO, HI = 0.12 * CAP, 0.97 * CAP   # battery limits
READY = 0.85 * CAP                # charge each car must have when it leaves
FLEET = 10

# (leave, return) in hours after noon, and kWh used. Morning commute out,
# afternoon commute back; the noon-to-noon day therefore starts with cars away.
TRIPS = [
    (19.0, 5.0, 11), (19.5, 5.5, 9), (20.0, 4.5, 14), (18.5, 5.5, 8),
    (22.0, 23.5, 5), (19.5, 6.0, 12), (20.5, 4.0, 10), (19.0, 6.5, 13),
    (21.5, 23.0, 4), (20.0, 5.0, 9),
]


def base_load():
    t = np.arange(N) * H
    clock = (t + 12) % 24

    def bump(mu, s, a):
        d = np.minimum(abs(clock - mu), 24 - abs(clock - mu))
        return a * np.exp(-(d / s) ** 2 / 2)

    return 52 + bump(18.7, 1.9, 52) + bump(7.8, 1.6, 24) + bump(13, 3.5, 10) - bump(3, 3.0, 20)


def solve():
    base = base_load()
    home = np.ones((FLEET, N))
    use = np.zeros((FLEET, N))
    for i, (out, back, kwh) in enumerate(TRIPS):
        steps = np.arange(int(out / H), int(back / H) + (N if back < out else 0)) % N
        home[i, steps] = 0
        use[i, steps] = kwh / len(steps)

    p = cp.Variable((FLEET, N))            # kW into the battery; negative = to grid
    soc = cp.Variable((FLEET, N + 1))
    cons = [
        soc[:, 1:] == soc[:, :-1] + H * p - use,
        soc[:, 0] == soc[:, N],
        soc >= LO, soc <= HI,
        cp.abs(p) <= PMAX * home,
    ]
    cons += [soc[i, int(out / H)] >= READY for i, (out, _, _) in enumerate(TRIPS)]
    net = base + cp.sum(p, axis=0)
    # Battery wear, weighted differently per car so the fleet does not move as one.
    wear = np.linspace(0.02, 0.4, FLEET)[np.array([3, 8, 0, 6, 1, 9, 4, 7, 2, 5])]
    cost = cp.sum_squares(net) + cp.sum(cp.multiply(wear[:, None], cp.square(p)))
    prob = cp.Problem(cp.Minimize(cost), cons)
    prob.solve(solver=cp.CLARABEL)
    assert prob.status == "optimal", prob.status

    P, S = p.value, soc.value
    net = base + P.sum(0)
    # The claims the picture makes, checked rather than assumed.
    assert np.allclose(S[:, 0], S[:, -1], atol=1e-4), "a car ends the day with a different charge"
    assert abs(P.sum() * H - use.sum()) < 1e-3, "energy is not conserved"
    assert (S >= LO - 1e-4).all() and (S <= HI + 1e-4).all(), "battery limits broken"
    assert np.abs(P * (1 - home)).max() < 1e-4, "a car charges while it is away"
    assert all(S[i, int(o / H)] >= READY - 1e-4 for i, (o, _, _) in enumerate(TRIPS)), "a car leaves undercharged"
    assert net.max() < base.max(), "the peak was not reduced"
    return dict(base=base.tolist(), net=net.tolist(), p=P.tolist(),
                soc=(S / CAP).tolist(), home=home.tolist())


if __name__ == "__main__":
    out = solve()
    b, n = np.array(out["base"]), np.array(out["net"])
    print(f"peak {b.max():.1f} -> {n.max():.1f} kW ({100 * (1 - n.max() / b.max()):.0f}% lower)", file=sys.stderr)
    print(f"valley {b.min():.1f} -> {n.min():.1f} kW", file=sys.stderr)
    json.dump(out, sys.stdout)
