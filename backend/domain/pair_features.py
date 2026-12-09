FIELDS=("year_gap","width_gap","pins_match","local_match")


def placement(box,plaque):
    return [abs(box["period_year"]-plaque["reference_year"])/10,
            abs(box["mount_mm"]-plaque["width_mm"])/10,
            float(box["round_base"]==plaque["round_pins"]),float(plaque["is_local"])]


def constraint(box,plaque):
    if plaque["width_mm"] > box["mount_mm"]:
        return "mount_span_too_small"
    if plaque["round_pins"] != box["round_base"]:
        return "pin_shape_differs"
    return None
