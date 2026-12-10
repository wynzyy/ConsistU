from database.db import get_connection

POINTS_PER_COMPLETION = 10
POINTS_PER_LEVEL = 100

def award_for_log(conn, user_id, log_id, points=POINTS_PER_COMPLETION):
    conn.execute(
        "INSERT OR IGNORE INTO user_points "
        "(user_id, points, source_type, log_id, description) "
        "VALUES (?, ?, 'habit', ?, 'Menyelesaikan kebiasaan')",
        (user_id, points, log_id),
    )

def get_total_points(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(points), 0) AS total FROM user_points WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return row["total"]

def level_from_points(total):
    return total // POINTS_PER_LEVEL + 1

def get_level_info(user_id):
    total = get_total_points(user_id)
    into_level = total % POINTS_PER_LEVEL
    return {
        "total": total,
        "level": level_from_points(total),
        "into_level": into_level,                    # poin yang sudah terkumpul di level ini
        "per_level": POINTS_PER_LEVEL,
        "to_next": POINTS_PER_LEVEL - into_level,    # sisa poin menuju level berikutnya
    }

def get_points_history(user_id, limit=20):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT p.points, p.source_type, p.description, p.created_at, "
            "       h.name AS habit_name, l.log_date "
            "FROM user_points p "
            "LEFT JOIN habit_logs l ON l.id = p.log_id "
            "LEFT JOIN habits h ON h.id = l.habit_id "
            "WHERE p.user_id = ? ORDER BY p.id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]