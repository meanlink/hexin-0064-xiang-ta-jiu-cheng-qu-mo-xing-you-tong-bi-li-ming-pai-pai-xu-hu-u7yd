CREATE TABLE scale_postboxes (
    code text PRIMARY KEY,
    street text NOT NULL,
    period_year integer NOT NULL CHECK(period_year BETWEEN 1860 AND 2020),
    mount_mm integer NOT NULL CHECK(mount_mm BETWEEN 20 AND 180),
    round_base boolean NOT NULL
);
CREATE TABLE scale_plates (
    code text PRIMARY KEY,
    inscription text NOT NULL,
    reference_year integer NOT NULL,
    width_mm integer NOT NULL CHECK(width_mm BETWEEN 15 AND 180),
    round_pins boolean NOT NULL,
    is_local boolean NOT NULL,
    archive_notch text NOT NULL UNIQUE
);
