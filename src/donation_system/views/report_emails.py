"""Report email recipient management."""

from pyramid.httpexceptions import HTTPFound, HTTPNotFound
from pyramid.view import view_config

from donation_system.models import ReportEmail
from donation_system.services.audit import log_action
from donation_system.services.email import is_configured, smtp_config, validate_email


def _list_context(request):
    cfg = smtp_config()
    return {
        "smtp_configured": is_configured(),
        "smtp_host": cfg["host"] or "Not set",
        "smtp_from": cfg["from_addr"] or "Not set",
        "recipients": request.dbsession.query(ReportEmail).order_by(
            ReportEmail.is_admin.desc(), ReportEmail.email
        ).all(),
        "error": request.params.get("error"),
        "success": request.params.get("success"),
    }


@view_config(route_name="report_email_list", renderer="report_emails/list.html", permission="manage_report_emails")
def report_email_list(request):
    return _list_context(request)


@view_config(route_name="report_email_add", permission="manage_report_emails")
def report_email_add(request):
    if request.method != "POST":
        raise HTTPNotFound()

    email = request.params.get("email", "").strip().lower()
    name = request.params.get("name", "").strip() or None
    as_admin = request.params.get("as_admin") == "on"

    if not validate_email(email):
        return HTTPFound(
            location=request.route_url("report_email_list", _query={"error": "Invalid email address."})
        )

    existing = request.dbsession.query(ReportEmail).filter_by(email=email).first()
    if existing:
        return HTTPFound(
            location=request.route_url("report_email_list", _query={"error": "Email already exists."})
        )

    if as_admin:
        request.dbsession.query(ReportEmail).update(
            {ReportEmail.is_admin: False}, synchronize_session=False
        )

    recipient = ReportEmail(email=email, name=name, is_admin=as_admin)
    request.dbsession.add(recipient)
    request.dbsession.flush()

    if not request.dbsession.query(ReportEmail).filter(ReportEmail.is_admin.is_(True)).count():
        recipient.is_admin = True

    log_action(request, "Add Report Email", record_type="report_email", record_id=recipient.id)
    return HTTPFound(
        location=request.route_url("report_email_list", _query={"success": "Email added."})
    )


@view_config(route_name="report_email_edit", renderer="report_emails/form.html", permission="manage_report_emails")
def report_email_edit(request):
    recipient = request.dbsession.get(ReportEmail, int(request.matchdict["id"]))
    if not recipient:
        raise HTTPNotFound()

    error = None
    form = {"email": recipient.email, "name": recipient.name or "", "as_admin": recipient.is_admin}

    if request.method == "POST":
        email = request.params.get("email", "").strip().lower()
        name = request.params.get("name", "").strip() or None
        as_admin = request.params.get("as_admin") == "on"

        if not validate_email(email):
            error = "Invalid email address."
        else:
            duplicate = (
                request.dbsession.query(ReportEmail)
                .filter(ReportEmail.email == email, ReportEmail.id != recipient.id)
                .first()
            )
            if duplicate:
                error = "Another recipient already uses this email."
            else:
                if as_admin:
                    request.dbsession.query(ReportEmail).filter(
                        ReportEmail.id != recipient.id
                    ).update({ReportEmail.is_admin: False}, synchronize_session=False)

                recipient.email = email
                recipient.name = name
                recipient.is_admin = as_admin
                request.dbsession.flush()

                if not request.dbsession.query(ReportEmail).filter(
                    ReportEmail.is_admin.is_(True)
                ).count():
                    recipient.is_admin = True

                log_action(
                    request,
                    "Update Report Email",
                    record_type="report_email",
                    record_id=recipient.id,
                )
                return HTTPFound(
                    location=request.route_url(
                        "report_email_list", _query={"success": "Email updated."}
                    )
                )

        form = {"email": email, "name": name or "", "as_admin": as_admin}

    return {
        "form": form,
        "error": error,
        "recipient": recipient,
        "smtp_configured": is_configured(),
    }


@view_config(route_name="report_email_set_admin", permission="manage_report_emails")
def report_email_set_admin(request):
    if request.method != "POST":
        raise HTTPNotFound()

    recipient = request.dbsession.get(ReportEmail, int(request.matchdict["id"]))
    if not recipient:
        raise HTTPNotFound()

    request.dbsession.query(ReportEmail).update(
        {ReportEmail.is_admin: False}, synchronize_session=False
    )
    recipient.is_admin = True
    log_action(
        request,
        "Set Report Admin Email",
        record_type="report_email",
        record_id=recipient.id,
    )
    return HTTPFound(
        location=request.route_url("report_email_list", _query={"success": "Admin recipient updated."})
    )


@view_config(route_name="report_email_delete", permission="manage_report_emails")
def report_email_delete(request):
    if request.method != "POST":
        raise HTTPNotFound()

    recipient = request.dbsession.get(ReportEmail, int(request.matchdict["id"]))
    if not recipient:
        raise HTTPNotFound()

    was_admin = recipient.is_admin
    record_id = recipient.id
    request.dbsession.delete(recipient)
    request.dbsession.flush()

    if was_admin:
        next_admin = request.dbsession.query(ReportEmail).order_by(ReportEmail.email).first()
        if next_admin:
            next_admin.is_admin = True

    log_action(request, "Delete Report Email", record_type="report_email", record_id=record_id)
    return HTTPFound(
        location=request.route_url("report_email_list", _query={"success": "Email removed."})
    )
