CREATE TABLE rubbing_proofs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    loan_id bigint NOT NULL REFERENCES plate_loans(id),
    inspector bigint NOT NULL REFERENCES users(id),
    notch_read text NOT NULL,
    legibility double precision NOT NULL CHECK(legibility BETWEEN 0 AND 1),
    mirrored boolean NOT NULL,
    accepted boolean NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now()
);
