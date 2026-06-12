"""Donation search and filtering."""

from datetime import date
from decimal import Decimal

from sqlalchemy import and_, func

from donation_system.models import Donation, User


def search_donations(session, params):
    query = session.query(Donation).join(User, Donation.created_by_id == User.id)

    donor_name = params.get("donor_name", "").strip()
    if donor_name:
        query = query.filter(Donation.donor_name.ilike(f"%{donor_name}%"))

    min_amount = params.get("min_amount")
    if min_amount:
        query = query.filter(Donation.amount >= Decimal(min_amount))

    max_amount = params.get("max_amount")
    if max_amount:
        query = query.filter(Donation.amount <= Decimal(max_amount))

    currency = params.get("currency", "").strip()
    if currency:
        query = query.filter(Donation.currency == currency.upper())

    date_from = params.get("date_from")
    if date_from:
        query = query.filter(Donation.donation_date >= date.fromisoformat(date_from))

    date_to = params.get("date_to")
    if date_to:
        query = query.filter(Donation.donation_date <= date.fromisoformat(date_to))

    payment_method = params.get("payment_method", "").strip()
    if payment_method:
        query = query.filter(Donation.payment_method.ilike(f"%{payment_method}%"))

    created_by = params.get("created_by", "").strip()
    if created_by:
        query = query.filter(
            func.lower(User.username).contains(created_by.lower())
            | func.lower(User.full_name).contains(created_by.lower())
        )

    sort = params.get("sort", "date_desc")
    if sort == "date_asc":
        query = query.order_by(Donation.donation_date.asc(), Donation.id.asc())
    elif sort == "amount_desc":
        query = query.order_by(Donation.amount.desc())
    elif sort == "amount_asc":
        query = query.order_by(Donation.amount.asc())
    else:
        query = query.order_by(Donation.donation_date.desc(), Donation.id.desc())

    return query
