"""Survey: collect named measurements into a table."""


def collect(name, values):
    """Return one survey row: the name and its values as a list."""
    return {"name": name, "values": list(values)}
