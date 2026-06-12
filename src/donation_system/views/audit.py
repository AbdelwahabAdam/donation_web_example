"""Audit log views."""

from pyramid.view import view_config

from donation_system.models import AuditLog


@view_config(route_name="audit_list", renderer="audit/list.html", permission="view_audit_logs")
def audit_list(request):
    logs = (
        request.dbsession.query(AuditLog)
        .order_by(AuditLog.timestamp.desc())
        .limit(500)
        .all()
    )
    return {"logs": logs}
