_current_user = None

def start_session(user):
    global _current_user
    _current_user = user

def end_session():
    global _current_user
    _current_user = None

def is_logged_in():
    return _current_user is not None

def get_user_id():
    if _current_user is None:
        raise RuntimeError("Tidak ada pengguna yang sedang login.")
    return _current_user["id"]

def get_username():
    if _current_user is None:
        raise RuntimeError("Tidak ada pengguna yang sedang login.")
    return _current_user["username"]