import hashlib
import hmac
import re
import secrets
import sqlite3

from database.db import get_connection

HASH_NAME = "sha256"      
ITERATIONS = 600_000      
SALT_BYTES = 16          

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")
MIN_PASSWORD_LENGTH = 8


class AuthError(Exception):
    pass


def _hash_password(password, salt, iterations):
    return hashlib.pbkdf2_hmac(
        HASH_NAME, password.encode("utf-8"), salt, iterations
    )


def _validate_username(username):
    if not USERNAME_PATTERN.match(username):
        raise AuthError(
            "Username harus 3-20 karakter: huruf, angka, atau underscore (_)."
        )


def _validate_password(password):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AuthError(f"Kata sandi minimal {MIN_PASSWORD_LENGTH} karakter.")


def register_user(username, password):
    username = username.strip()
    _validate_username(username)
    _validate_password(password)

    salt = secrets.token_bytes(SALT_BYTES)           
    password_hash = _hash_password(password, salt, ITERATIONS)

    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash, salt, iterations) "
                "VALUES (?, ?, ?, ?)",
                (username, password_hash.hex(), salt.hex(), ITERATIONS),
            )
            user_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO user_profile (user_id, display_name) VALUES (?, ?)",
                (user_id, username),
            )
            conn.execute(
                "INSERT INTO user_settings (user_id) VALUES (?)", (user_id,)
            )
        return user_id
    except sqlite3.IntegrityError as error:
        if "users.username" in str(error):
            raise AuthError("Username sudah digunakan.")
        raise
    finally:
        conn.close()


def login_user(username, password):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, username, password_hash, salt, iterations "
            "FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
    finally:
        conn.close()

    pesan_gagal = "Username atau kata sandi salah."
    if row is None:
        raise AuthError(pesan_gagal)

    hash_baru = _hash_password(
        password, bytes.fromhex(row["salt"]), row["iterations"]
    )
    hash_tersimpan = bytes.fromhex(row["password_hash"])

    if not hmac.compare_digest(hash_baru, hash_tersimpan):
        raise AuthError(pesan_gagal)

    return {"id": row["id"], "username": row["username"]}


def change_password(user_id, old_password, new_password):
    _validate_password(new_password)

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT password_hash, salt, iterations FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            raise AuthError("Akun tidak ditemukan.")

        hash_lama = _hash_password(
            old_password, bytes.fromhex(row["salt"]), row["iterations"]
        )
        if not hmac.compare_digest(hash_lama, bytes.fromhex(row["password_hash"])):
            raise AuthError("Kata sandi lama salah.")

        salt_baru = secrets.token_bytes(SALT_BYTES)   # salt baru juga
        hash_baru = _hash_password(new_password, salt_baru, ITERATIONS)
        with conn:
            conn.execute(
                "UPDATE users SET password_hash = ?, salt = ?, iterations = ? "
                "WHERE id = ?",
                (hash_baru.hex(), salt_baru.hex(), ITERATIONS, user_id),
            )
    finally:
        conn.close()

def delete_account(user_id, password):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT password_hash, salt, iterations FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            raise AuthError("Akun tidak ditemukan.")

        hash_input = _hash_password(
            password, bytes.fromhex(row["salt"]), row["iterations"]
        )
        if not hmac.compare_digest(hash_input, bytes.fromhex(row["password_hash"])):
            raise AuthError("Kata sandi salah.")

        with conn:   # transaksi: hapus semuanya atau tidak sama sekali
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    finally:
        conn.close()