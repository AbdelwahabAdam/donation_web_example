"""Authentication and authorization."""

from pyramid.authentication import AuthTktAuthenticationPolicy
from pyramid.authorization import (
    ACLAuthorizationPolicy,
    ALL_PERMISSIONS,
    Allow,
    Authenticated,
    Deny,
    Everyone,
)


ROLES = ("admin", "manager", "viewer")

ROLE_PERMISSIONS = {
    "admin": [
        "view_donations",
        "manage_donations",
        "view_reports",
        "export_data",
        "manage_users",
        "view_audit_logs",
    ],
    "manager": [
        "view_donations",
        "manage_donations",
        "view_reports",
        "export_data",
    ],
    "viewer": [
        "view_donations",
        "view_reports",
    ],
}


class RootFactory:
    __acl__ = [
        (Allow, Everyone, "view_login"),
        (Allow, Authenticated, "view_home"),
        (Allow, Authenticated, "manage_profile"),
        (Allow, "role:admin", "manage_users"),
        (Allow, "role:admin", "view_audit_logs"),
        (Allow, "role:admin", "manage_donations"),
        (Allow, "role:admin", "view_donations"),
        (Allow, "role:admin", "view_reports"),
        (Allow, "role:admin", "export_data"),
        (Allow, "role:admin", "manage_donors"),
        (Allow, "role:admin", "view_donors"),
        (Allow, "role:admin", "manage_report_emails"),
        (Allow, "role:manager", "manage_donations"),
        (Allow, "role:manager", "view_donations"),
        (Allow, "role:manager", "view_reports"),
        (Allow, "role:manager", "export_data"),
        (Allow, "role:manager", "manage_donors"),
        (Allow, "role:manager", "view_donors"),
        (Allow, "role:viewer", "view_donations"),
        (Allow, "role:viewer", "view_reports"),
        (Allow, "role:viewer", "view_donors"),
        (Deny, Everyone, ALL_PERMISSIONS),
    ]

    def __init__(self, request):
        self.request = request


def AuthenticationPolicy(secret, **kwargs):
    return AuthTktAuthenticationPolicy(secret, hashalg="sha512", **kwargs)


def AuthorizationPolicy(**kwargs):
    return ACLAuthorizationPolicy()


def groupfinder(userid, request):
    session = request.dbsession
    from donation_system.models import User

    user = session.query(User).filter_by(username=userid, is_active=True).first()
    if user is None:
        return []
    return [f"role:{user.role}"]
