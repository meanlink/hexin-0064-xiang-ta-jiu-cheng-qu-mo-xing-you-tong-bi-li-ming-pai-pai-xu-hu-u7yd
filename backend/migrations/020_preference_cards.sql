CREATE TABLE plate_comparisons (
    code text PRIMARY KEY,
    year_gap double precision NOT NULL,
    width_gap double precision NOT NULL,
    pins_match double precision NOT NULL,
    local_match double precision NOT NULL,
    accepted boolean NOT NULL
);
CREATE TABLE model_plate_searches (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    model_code text NOT NULL REFERENCES scale_postboxes(code),
    requested_by bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'queued' CHECK (state IN ('queued','ranked','loaned','closed')),
    job_id bigint REFERENCES jobs(id)
);
CREATE TABLE plate_candidates (
    search_id bigint NOT NULL REFERENCES model_plate_searches(id),
    plate_code text NOT NULL REFERENCES scale_plates(code),
    score double precision CHECK(score BETWEEN 0 AND 1),
    rejection text,
    PRIMARY KEY(search_id,plate_code),
    CHECK((score IS NULL)=(rejection IS NOT NULL))
);
