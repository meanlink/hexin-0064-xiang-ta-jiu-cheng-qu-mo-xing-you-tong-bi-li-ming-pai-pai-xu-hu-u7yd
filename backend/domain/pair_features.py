FIELDS=("year_gap","width_gap","pins_match","local_match")


def year_gap(box, plaque):
    # Era difference is measured in decades (the historical comparison standard).
    return abs(box["period_year"] - plaque["reference_year"]) / 10


def width_gap(box, plaque):
    # Relative base/span gap: a uniform reproduction scale (both model and
    # plaque enlarged by the same factor) leaves this value exactly unchanged.
    span = max(box["mount_mm"], plaque["width_mm"])
    if span == 0:
        return 0.0
    return abs(box["mount_mm"] - plaque["width_mm"]) / span


def placement(box, plaque):
    return [year_gap(box, plaque),
            width_gap(box, plaque),
            float(box["round_base"] == plaque["round_pins"]),
            float(plaque["is_local"])]


def constraint(box, plaque):
    if plaque["width_mm"] > box["mount_mm"]:
        return "mount_span_too_small"
    if plaque["round_pins"] != box["round_base"]:
        return "pin_shape_differs"
    return None
