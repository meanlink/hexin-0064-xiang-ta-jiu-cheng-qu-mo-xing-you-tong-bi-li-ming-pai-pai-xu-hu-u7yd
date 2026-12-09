-- 联展单：一张单对应两柜（主柜/副柜）各领一块合底座的牌。
CREATE TABLE interchange_orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_no text NOT NULL UNIQUE,
    main_model_code text NOT NULL REFERENCES scale_postboxes(code),
    secondary_model_code text NOT NULL REFERENCES scale_postboxes(code),
    requested_by bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'allocated' CHECK (state IN ('allocated', 'failed')),
    failure text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (main_model_code <> secondary_model_code)
);

CREATE TABLE interchange_allocations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id bigint NOT NULL REFERENCES interchange_orders(id) ON DELETE CASCADE,
    cabinet_role text NOT NULL CHECK (cabinet_role IN ('main', 'secondary')),
    model_code text NOT NULL REFERENCES scale_postboxes(code),
    search_id bigint NOT NULL UNIQUE REFERENCES model_plate_searches(id),
    plate_code text NOT NULL REFERENCES scale_plates(code),
    score double precision NOT NULL CHECK (score BETWEEN 0 AND 1),
    rank_position integer NOT NULL CHECK (rank_position >= 1),
    loan_id bigint NOT NULL UNIQUE REFERENCES plate_loans(id),
    UNIQUE (order_id, cabinet_role),
    UNIQUE (order_id, plate_code),
    FOREIGN KEY (search_id, plate_code) REFERENCES plate_candidates(search_id, plate_code)
);

ALTER TABLE plate_loans ADD COLUMN order_id bigint REFERENCES interchange_orders(id);

CREATE INDEX interchange_orders_requester_idx ON interchange_orders(requested_by);
CREATE INDEX interchange_allocations_order_idx ON interchange_allocations(order_id);
CREATE INDEX plate_loans_order_idx ON plate_loans(order_id);
