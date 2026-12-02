CREATE TABLE IF NOT EXISTS rooms (
    room_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT    NOT NULL CHECK(trim(name) != ''),
    status   TEXT    NOT NULL DEFAULT 'bookable'
                     CHECK(status IN ('bookable', 'retired'))
);

CREATE TABLE IF NOT EXISTS reservations (
    reservation_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id         INTEGER NOT NULL REFERENCES rooms(room_id),
    requester_id    TEXT    NOT NULL,
    reservation_date TEXT   NOT NULL,
    start_time      TEXT    NOT NULL,
    end_time        TEXT    NOT NULL,
    status          TEXT    NOT NULL DEFAULT 'active'
                            CHECK(status IN ('active', 'cancelled'))
);

-- Database-level overlap guard (belt-and-suspenders; app also uses BEGIN IMMEDIATE)
CREATE TRIGGER IF NOT EXISTS prevent_reservation_overlap
BEFORE INSERT ON reservations
BEGIN
    SELECT RAISE(ABORT, 'overlap')
    WHERE EXISTS (
        SELECT 1 FROM reservations
        WHERE room_id         = NEW.room_id
          AND reservation_date = NEW.reservation_date
          AND status           = 'active'
          AND start_time       < NEW.end_time
          AND NEW.start_time   < end_time
    );
END;
