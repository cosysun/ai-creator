"""Analytical damped springs, spatial pan, camera drift, and center-first reflow."""

from __future__ import annotations

import math


def spring(t, t0=0.0, stiffness=180.0, damping=16.0, mass=1.0):
    """Return 0..1-ish settled position of a damped harmonic spring."""
    dt = float(t) - float(t0)
    if dt <= 0:
        return 0.0
    k = float(stiffness)
    c = float(damping)
    m = float(mass) if mass else 1.0
    omega0 = math.sqrt(max(k, 1e-6) / m)
    zeta = c / (2.0 * math.sqrt(max(k, 1e-6) * m))
    if zeta < 1:
        omega_d = omega0 * math.sqrt(1 - zeta * zeta)
        envelope = math.exp(-zeta * omega0 * dt)
        return 1 - envelope * (
            math.cos(omega_d * dt) + (zeta * omega0 / omega_d) * math.sin(omega_d * dt)
        )
    if abs(zeta - 1) < 1e-6:
        return 1 - math.exp(-omega0 * dt) * (1 + omega0 * dt)
    omega_d = omega0 * math.sqrt(zeta * zeta - 1)
    envelope = math.exp(-zeta * omega0 * dt)
    return 1 - envelope * (
        math.cosh(omega_d * dt) + (zeta * omega0 / omega_d) * math.sinh(omega_d * dt)
    )


def spatial_pan(t, beats, width):
    """Continuous horizontal pan across beat centers on an infinite canvas."""
    if not beats:
        return 0.0
    times = [float(b.get("t", i)) for i, b in enumerate(beats)]
    xs = [float(b.get("x", i * width)) for i, b in enumerate(beats)]
    if t <= times[0]:
        return xs[0]
    if t >= times[-1]:
        return xs[-1]
    for i in range(1, len(times)):
        if t <= times[i]:
            span = max(1e-6, times[i] - times[i - 1])
            u = (t - times[i - 1]) / span
            eased = spring(u, 0, stiffness=90, damping=18)
            return xs[i - 1] + (xs[i] - xs[i - 1]) * eased
    return xs[-1]


def micro_drift(t, amplitude=6.0, hz=0.15):
    return amplitude * math.sin(2 * math.pi * hz * float(t))


def impact_shake(t, t_impact, amplitude=10.0, stiffness=220.0, damping=14.0):
    dt = float(t) - float(t_impact)
    if dt < 0:
        return 0.0
    decay = 1 - spring(dt, 0, stiffness=stiffness, damping=damping)
    return amplitude * decay * math.sin(28 * dt)


def center_first_reflow(progress, solo_x, paired_x):
    """Keep a single element centered, then spring-slide aside when a second enters."""
    p = max(0.0, min(1.0, float(progress)))
    eased = spring(p, 0, stiffness=160, damping=18)
    return solo_x + (paired_x - solo_x) * eased
