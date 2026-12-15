"""Authentication helpers for the sample app."""

import time

SESSION_MINUTES = 30


def create_session(user_id):
    """Create a login session that expires after SESSION_MINUTES."""
    return {"user": user_id, "expires": time.time() + SESSION_MINUTES * 60}


def validate_session(session):
    """Check whether a login session token is still valid."""
    return session["expires"] > time.time()


def hash_password(password, salt):
    """Hash a password with a salt for storage."""
    return salt + ":" + str(hash(password + salt))
