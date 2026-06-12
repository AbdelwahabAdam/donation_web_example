"""Report generation logic."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func

from donation_system.models import Donation


def _donation_query(session, start, end):
    return session.query(Donation).filter(
        Donation.donation_date >= start,
        Donation.donation_date <= end,
    )


def _aggregate(donations):
    amounts = [Decimal(str(d.amount)) for d in donations]
    count = len(amounts)
    total = sum(amounts) if amounts else Decimal("0")
    average = total / count if count else Decimal("0")
    largest = max(amounts) if amounts else Decimal("0")
    return {
        "count": count,
        "total": total,
        "average": average,
        "largest": largest,
    }


def daily_report(session, report_date=None):
    report_date = report_date or date.today()
    donations = _donation_query(session, report_date, report_date).all()
    stats = _aggregate(donations)
    return {
        "title": f"Daily Report - {report_date.isoformat()}",
        "period_start": report_date,
        "period_end": report_date,
        "stats": stats,
        "donations": donations,
        "chart_data": _hourly_totals(donations),
        "chart_xlabel": "Hour of Day",
    }


def weekly_report(session, end_date=None):
    end_date = end_date or date.today()
    start_date = end_date - timedelta(days=6)
    prev_end = start_date - timedelta(days=1)
    prev_start = prev_end - timedelta(days=6)

    donations = _donation_query(session, start_date, end_date).all()
    prev_donations = _donation_query(session, prev_start, prev_end).all()

    stats = _aggregate(donations)
    prev_total = _aggregate(prev_donations)["total"]
    growth = (
        ((stats["total"] - prev_total) / prev_total * 100)
        if prev_total
        else Decimal("0")
    )

    top_donors = _top_donors(donations)
    chart_data = _daily_totals(donations)

    return {
        "title": f"Weekly Report - {start_date.isoformat()} to {end_date.isoformat()}",
        "period_start": start_date,
        "period_end": end_date,
        "stats": stats,
        "prev_total": prev_total,
        "growth_pct": growth,
        "top_donors": top_donors,
        "donations": donations,
        "chart_data": chart_data,
    }


def monthly_report(session, year=None, month=None):
    today = date.today()
    year = year or today.year
    month = month or today.month
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)

    if month == 1:
        prev_start = date(year - 1, 12, 1)
        prev_end = date(year, 1, 1) - timedelta(days=1)
    else:
        prev_start = date(year, month - 1, 1)
        prev_end = date(year, month, 1) - timedelta(days=1)

    donations = _donation_query(session, start_date, end_date).all()
    prev_donations = _donation_query(session, prev_start, prev_end).all()

    stats = _aggregate(donations)
    prev_total = _aggregate(prev_donations)["total"]
    growth = (
        ((stats["total"] - prev_total) / prev_total * 100)
        if prev_total
        else Decimal("0")
    )

    return {
        "title": f"Monthly Report - {start_date.strftime('%B %Y')}",
        "period_start": start_date,
        "period_end": end_date,
        "stats": stats,
        "prev_total": prev_total,
        "growth_pct": growth,
        "top_donors": _top_donors(donations),
        "distribution": _payment_distribution(donations),
        "donations": donations,
        "chart_data": _daily_totals(donations),
    }


def _top_donors(donations, limit=5):
    totals = defaultdict(Decimal)
    for d in donations:
        totals[d.donor_name] += Decimal(str(d.amount))
    ranked = sorted(totals.items(), key=lambda x: x[1], reverse=True)
    return [{"donor_name": name, "total": total} for name, total in ranked[:limit]]


def _hourly_totals(donations):
    totals = {f"{hour:02d}:00": 0.0 for hour in range(24)}
    for d in donations:
        hour = d.created_at.hour if d.created_at else 12
        totals[f"{hour:02d}:00"] += float(d.amount)
    return totals


def _daily_totals(donations):
    totals = defaultdict(float)
    for d in donations:
        key = d.donation_date.isoformat()
        totals[key] += float(d.amount)
    return dict(sorted(totals.items()))


def _payment_distribution(donations):
    totals = defaultdict(Decimal)
    for d in donations:
        totals[d.payment_method] += Decimal(str(d.amount))
    return [
        {"payment_method": method, "total": total}
        for method, total in sorted(totals.items(), key=lambda x: x[1], reverse=True)
    ]
