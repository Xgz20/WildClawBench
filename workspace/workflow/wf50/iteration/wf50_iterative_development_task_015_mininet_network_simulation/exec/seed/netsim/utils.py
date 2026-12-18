"""Utility functions for network simulation."""

import math


def generate_ip(index, base="10.0"):
    """Generate an IP address from a host index."""
    subnet = index // 254
    host = (index % 254) + 1
    return f"{base}.{subnet}.{host}"


def compute_bottleneck_bw(bandwidths):
    """Compute bottleneck bandwidth along a path (minimum of link bandwidths)."""
    if not bandwidths:
        return 0.0
    return min(bandwidths)


def compute_path_delay(delays):
    """Compute one-way delay along a path (sum of link delays)."""
    return sum(delays)


def compute_path_loss_rate(loss_rates):
    """Compute end-to-end loss probability from per-link loss rates (0-1 scale)."""
    success = 1.0
    for lr in loss_rates:
        success *= (1.0 - lr)
    return 1.0 - success


def dbm_to_mw(dbm):
    """Convert dBm to milliwatts."""
    return 10.0 ** (dbm / 10.0)


def mw_to_dbm(mw):
    """Convert milliwatts to dBm."""
    if mw <= 0:
        return -float('inf')
    return 10.0 * math.log10(mw)


def distance_2d(pos1, pos2):
    """Euclidean distance between two 2D points."""
    return math.sqrt((pos1[0] - pos2[0]) ** 2 + (pos1[1] - pos2[1]) ** 2)


def jains_fairness_index(allocations):
    """Compute Jain's fairness index for a list of allocations."""
    if not allocations or all(a == 0 for a in allocations):
        return 0.0
    n = len(allocations)
    sum_x = sum(allocations)
    sum_x2 = sum(x * x for x in allocations)
    return (sum_x ** 2) / (n * sum_x2)
