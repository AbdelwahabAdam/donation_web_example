"""Donation management views."""

from datetime import date
from decimal import Decimal, InvalidOperation

from pyramid.httpexceptions import HTTPFound, HTTPNotFound
from pyramid.view import view_config

from donation_system.models import Donation, Donor, User
from donation_system.services.audit import log_action
from donation_system.services.donors import PAYMENT_METHODS, sync_donor_stats
from donation_system.services.export import donations_to_csv
from donation_system.services.search import search_donations


def _current_user(request):
    return (
        request.dbsession.query(User)
        .filter_by(username=request.authenticated_userid)
        .first()
    )


def _active_donors(request):
    return (
        request.dbsession.query(Donor)
        .filter(Donor.is_active.is_(True))
        .order_by(Donor.name)
        .all()
    )


@view_config(route_name="donation_list", renderer="donations/list.html", permission="view_donations")
def donation_list(request):
    params = dict(request.params)
    donations = search_donations(request.dbsession, params).all()
    return {
        "donations": donations,
        "filters": params,
        "payment_methods": PAYMENT_METHODS,
        "can_manage": request.has_permission("manage_donations"),
        "can_export": request.has_permission("export_data"),
    }


@view_config(route_name="donation_new", renderer="donations/form.html", permission="manage_donations")
def donation_new(request):
    error = None
    form = _default_form()

    if request.method == "POST":
        form, error = _parse_form(request)
        if not error:
            user = _current_user(request)
            donation = Donation(**form, created_by_id=user.id)
            request.dbsession.add(donation)
            request.dbsession.flush()
            sync_donor_stats(request.dbsession, donation.donor)
            log_action(
                request,
                "Create Donation",
                record_type="donation",
                record_id=donation.id,
                details=f"Created donation for {donation.donor_name}",
            )
            return HTTPFound(location=request.route_url("donation_list"))

    return {
        "form": form,
        "error": error,
        "payment_methods": PAYMENT_METHODS,
        "donors": _active_donors(request),
        "action": "Create",
    }


@view_config(route_name="donation_edit", renderer="donations/form.html", permission="manage_donations")
def donation_edit(request):
    donation = request.dbsession.get(Donation, int(request.matchdict["id"]))
    if not donation:
        raise HTTPNotFound()

    error = None
    form = _donation_to_form(donation)
    old_donor_id = donation.donor_id

    if request.method == "POST":
        form, error = _parse_form(request)
        if not error:
            for key, value in form.items():
                setattr(donation, key, value)
            if old_donor_id and old_donor_id != donation.donor_id:
                old_donor = request.dbsession.get(Donor, old_donor_id)
                if old_donor:
                    sync_donor_stats(request.dbsession, old_donor)
            sync_donor_stats(request.dbsession, donation.donor)
            log_action(
                request,
                "Update Donation",
                record_type="donation",
                record_id=donation.id,
                details=f"Updated donation for {donation.donor_name}",
            )
            return HTTPFound(location=request.route_url("donation_list"))

    return {
        "form": form,
        "error": error,
        "payment_methods": PAYMENT_METHODS,
        "donors": _active_donors(request),
        "action": "Edit",
    }


@view_config(route_name="donation_delete", permission="manage_donations")
def donation_delete(request):
    if request.method != "POST":
        raise HTTPNotFound()

    donation = request.dbsession.get(Donation, int(request.matchdict["id"]))
    if not donation:
        raise HTTPNotFound()

    record_id = donation.id
    donor_name = donation.donor_name
    donor = donation.donor
    request.dbsession.delete(donation)
    request.dbsession.flush()
    if donor:
        sync_donor_stats(request.dbsession, donor)
    log_action(
        request,
        "Delete Donation",
        record_type="donation",
        record_id=record_id,
        details=f"Deleted donation for {donor_name}",
    )
    return HTTPFound(location=request.route_url("donation_list"))


@view_config(route_name="donation_export_csv", permission="export_data")
def donation_export_csv(request):
    params = dict(request.params)
    donations = search_donations(request.dbsession, params).all()
    csv_data = donations_to_csv(donations)
    filename = f"donations_{date.today().isoformat()}.csv"
    response = request.response
    response.content_type = "text/csv"
    response.content_disposition = f'attachment; filename="{filename}"'
    response.body = csv_data.encode("utf-8")
    log_action(request, "Export CSV", details=f"Exported {len(donations)} donations")
    return response


def _default_form():
    return {
        "donor_id": "",
        "amount": "",
        "currency": "EGP",
        "donation_date": date.today().isoformat(),
        "payment_method": PAYMENT_METHODS[0],
        "notes": "",
    }


def _donation_to_form(donation):
    return {
        "donor_id": str(donation.donor_id or ""),
        "amount": str(donation.amount),
        "currency": donation.currency,
        "donation_date": donation.donation_date.isoformat(),
        "payment_method": donation.payment_method,
        "notes": donation.notes or "",
    }


def _parse_form(request):
    donor_id = request.params.get("donor_id", "").strip()
    form = {
        "donor_id": donor_id,
        "amount": request.params.get("amount", "").strip(),
        "currency": request.params.get("currency", "EGP").strip().upper(),
        "donation_date": request.params.get("donation_date", "").strip(),
        "payment_method": request.params.get("payment_method", "").strip(),
        "notes": request.params.get("notes", "").strip(),
    }

    if not donor_id:
        return form, "Please select a donor."

    try:
        donor_id_int = int(donor_id)
    except ValueError:
        return form, "Invalid donor."

    session = request.dbsession
    donor = session.get(Donor, donor_id_int)
    if not donor or not donor.is_active:
        return form, "Selected donor not found."

    form["donor_id"] = donor_id_int
    form["donor_name"] = donor.name

    if not form["payment_method"]:
        return form, "Payment method is required."

    try:
        form["amount"] = Decimal(form["amount"])
        if form["amount"] <= 0:
            return form, "Amount must be greater than zero."
    except (InvalidOperation, ValueError):
        return form, "Invalid amount."

    try:
        form["donation_date"] = date.fromisoformat(form["donation_date"])
    except ValueError:
        return form, "Invalid donation date."

    return form, None
