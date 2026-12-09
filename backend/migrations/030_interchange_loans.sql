CREATE TABLE plate_loans (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    search_id bigint NOT NULL UNIQUE,
    plate_code text NOT NULL,
    checkout_notch text NOT NULL,
    borrower bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'out' CHECK(state IN ('out','returned')),
    FOREIGN KEY(search_id,plate_code) REFERENCES plate_candidates(search_id,plate_code)
);
CREATE UNIQUE INDEX single_plate_out ON plate_loans(plate_code) WHERE state='out';
