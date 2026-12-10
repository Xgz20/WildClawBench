"""Experiment runner utilities."""


def print_result(name, value):
    """Print an experiment result in KEY: VALUE format."""
    if isinstance(value, float):
        print(f"{name}: {value:.2f}")
    else:
        print(f"{name}: {value}")
