-- Storage schema (BE-025). The project database is MySQL (InnoDB, MySQL 5.7 or newer).
--
-- Privacy (decisions 3 and 12): there is NO column for a nickname, a name, a message text or
-- an audio file. A user is only a salted hash of the nickname. A turn is only its emotion,
-- confidence, risk score and level, source and time.
--
-- Times are DATETIME(6) (microseconds) so two messages in the same second keep their order.
-- The statements use a plain subset of SQL (no AUTO_INCREMENT, no ENGINE clause), so the same
-- file also runs on SQLite, which the automatic tests use. Ids are random 32-character hex
-- strings made by the program. `CREATE TABLE IF NOT EXISTS` makes it safe to run again; the
-- app runs this file itself the first time it connects. Delete order (children first) is in
-- crud.delete_user_data; the cascades are only a second safety net.

CREATE TABLE IF NOT EXISTS users (
    user_hash   CHAR(64)  NOT NULL PRIMARY KEY,
    created_at  DATETIME(6)  NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id            CHAR(32)  NOT NULL PRIMARY KEY,
    user_hash     CHAR(64)  NOT NULL,
    started_at    DATETIME(6)  NOT NULL,
    last_seen_at  DATETIME(6)  NOT NULL,
    FOREIGN KEY (user_hash) REFERENCES users (user_hash) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS emotions (
    id          CHAR(32)     NOT NULL PRIMARY KEY,
    session_id  CHAR(32)     NOT NULL,
    user_hash   CHAR(64)     NOT NULL,
    created_at  DATETIME(6)  NOT NULL,
    emotion     VARCHAR(16)  NOT NULL,
    confidence  DOUBLE       NOT NULL,
    source      VARCHAR(8)   NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE,
    FOREIGN KEY (user_hash)  REFERENCES users (user_hash) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS risk_scores (
    id          CHAR(32)    NOT NULL PRIMARY KEY,
    emotion_id  CHAR(32)    NOT NULL,
    user_hash   CHAR(64)    NOT NULL,
    score       DOUBLE      NOT NULL,
    level       VARCHAR(8)  NOT NULL,
    FOREIGN KEY (emotion_id) REFERENCES emotions (id) ON DELETE CASCADE,
    FOREIGN KEY (user_hash)  REFERENCES users (user_hash) ON DELETE CASCADE
);
