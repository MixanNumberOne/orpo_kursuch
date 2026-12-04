def list_users(conn):
    return conn.execute(
        "SELECT id, username, email, created_at, is_admin FROM users ORDER BY id"
    ).fetchall()


def list_maps(conn):
    return conn.execute(
        """
        SELECT m.id, m.name, m.is_public, m.updated_at, u.username AS owner
        FROM maps m JOIN users u ON u.id = m.owner_id
        ORDER BY m.updated_at DESC
        LIMIT 100
        """
    ).fetchall()


def list_comments(conn):
    return conn.execute(
        """
        SELECT c.id, c.map_id, c.text, c.created_at, m.name AS map_name, u.username AS author
        FROM comments c
        JOIN maps m ON m.id = c.map_id
        JOIN users u ON u.id = c.author_id
        ORDER BY c.created_at DESC
        LIMIT 100
        """
    ).fetchall()


def hide_map(conn, map_id, stamp):
    cur = conn.execute(
        "UPDATE maps SET is_public = 0, updated_at = ? WHERE id = ?",
        (stamp, map_id),
    )
    return cur.rowcount


def delete_tag(conn, tag_id):
    cur = conn.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
    return cur.rowcount


def delete_user(conn, user_id):
    cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    return cur.rowcount
