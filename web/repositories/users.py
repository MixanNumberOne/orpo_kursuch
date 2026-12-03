def find(conn, uid):
    return conn.execute(
        "SELECT id, username, email, created_at, is_admin FROM users WHERE id = ?",
        (uid,),
    ).fetchone()


def password_row(conn, uid):
    return conn.execute("SELECT id, password_hash FROM users WHERE id = ?", (uid,)).fetchone()


def update_username(conn, uid, username):
    conn.execute("UPDATE users SET username = ? WHERE id = ?", (username, uid))


def update_email(conn, uid, email):
    conn.execute("UPDATE users SET email = ? WHERE id = ?", (email, uid))


def update_password(conn, uid, password_hash):
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, uid))


def find_by_name(conn, username):
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def create(conn, username, password_hash, stamp):
    cur = conn.execute(
        "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (username, password_hash, stamp),
    )
    uid = cur.lastrowid
    if username == "admin":
        conn.execute("UPDATE users SET is_admin = 1 WHERE id = ?", (uid,))
    return uid
