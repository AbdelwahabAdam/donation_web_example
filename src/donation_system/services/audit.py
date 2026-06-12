"""Audit logging service."""

from donation_system.models import AuditLog


def log_action(request, action, record_type=None, record_id=None, details=None):
    user = request.authenticated_userid
    username = user or "anonymous"
    user_id = None

    if user:
        from donation_system.models import User

        db_user = request.dbsession.query(User).filter_by(username=user).first()
        if db_user:
            user_id = db_user.id
            username = db_user.full_name or db_user.username

    entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action,
        record_type=record_type,
        record_id=record_id,
        details=details,
    )
    request.dbsession.add(entry)
