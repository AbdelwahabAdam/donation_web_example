"""Donor management views."""

from datetime import date

from pyramid.httpexceptions import HTTPFound, HTTPNotFound
from pyramid.view import view_config

from donation_system.models import Donor
from donation_system.services.audit import log_action
from donation_system.services.donors import PAYMENT_METHODS, search_donors, sync_donor_stats


@view_config(route_name="donor_list", renderer="donors/list.html", permission="view_donors")
def donor_list(request):
    params = dict(request.params)
    donors = search_donors(request.dbsession, params).all()
    return {
        "donors": donors,
        "filters": params,
        "payment_methods": PAYMENT_METHODS,
        "can_manage": request.has_permission("manage_donors"),
    }


@view_config(route_name="donor_view", renderer="donors/view.html", permission="view_donors")
def donor_view(request):
    donor = request.dbsession.get(Donor, int(request.matchdict["id"]))
    if not donor:
        raise HTTPNotFound()
    return {
        "donor": donor,
        "can_manage": request.has_permission("manage_donors"),
    }


@view_config(route_name="donor_new", renderer="donors/form.html", permission="manage_donors")
def donor_new(request):
    error = None
    form = _default_form()

    if request.method == "POST":
        form, error = _parse_form(request)
        if not error:
            existing = request.dbsession.query(Donor).filter_by(name=form["name"]).first()
            if existing:
                error = "A donor with this name already exists."
            else:
                donor = Donor(**form)
                request.dbsession.add(donor)
                request.dbsession.flush()
                log_action(
                    request,
                    "Create Donor",
                    record_type="donor",
                    record_id=donor.id,
                    details=f"Created donor {donor.name}",
                )
                return HTTPFound(location=request.route_url("donor_list"))

    return {"form": form, "error": error, "payment_methods": PAYMENT_METHODS, "action": "Create"}


@view_config(route_name="donor_edit", renderer="donors/form.html", permission="manage_donors")
def donor_edit(request):
    donor = request.dbsession.get(Donor, int(request.matchdict["id"]))
    if not donor:
        raise HTTPNotFound()

    error = None
    form = _donor_to_form(donor)

    if request.method == "POST":
        form, error = _parse_form(request)
        if not error:
            for key, value in form.items():
                setattr(donor, key, value)
            log_action(
                request,
                "Update Donor",
                record_type="donor",
                record_id=donor.id,
                details=f"Updated donor {donor.name}",
            )
            return HTTPFound(location=request.route_url("donor_view", id=donor.id))

    return {"form": form, "error": error, "payment_methods": PAYMENT_METHODS, "action": "Edit", "donor": donor}


@view_config(route_name="donor_deactivate", permission="manage_donors")
def donor_deactivate(request):
    if request.method != "POST":
        raise HTTPNotFound()

    donor = request.dbsession.get(Donor, int(request.matchdict["id"]))
    if not donor:
        raise HTTPNotFound()

    donor.is_active = False
    log_action(
        request,
        "Deactivate Donor",
        record_type="donor",
        record_id=donor.id,
        details=f"Deactivated donor {donor.name}",
    )
    return HTTPFound(location=request.route_url("donor_list"))


def _default_form():
    return {
        "name": "",
        "phone": "",
        "email": "",
        "address": "",
        "city": "Cairo",
        "preferred_payment_method": PAYMENT_METHODS[0],
        "notes": "",
    }


def _donor_to_form(donor):
    return {
        "name": donor.name,
        "phone": donor.phone,
        "email": donor.email or "",
        "address": donor.address,
        "city": donor.city,
        "preferred_payment_method": donor.preferred_payment_method,
        "notes": donor.notes or "",
    }


def _parse_form(request):
    form = {
        "name": request.params.get("name", "").strip(),
        "phone": request.params.get("phone", "").strip(),
        "email": request.params.get("email", "").strip() or None,
        "address": request.params.get("address", "").strip(),
        "city": request.params.get("city", "Cairo").strip(),
        "preferred_payment_method": request.params.get("preferred_payment_method", "").strip(),
        "notes": request.params.get("notes", "").strip() or None,
    }

    if not form["name"]:
        return form, "Name is required."
    if not form["phone"]:
        return form, "Phone number is required."
    if not form["address"]:
        return form, "Address is required."
    if form["preferred_payment_method"] not in PAYMENT_METHODS:
        return form, "Invalid preferred payment method."

    return form, None
