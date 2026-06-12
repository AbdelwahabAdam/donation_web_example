"""Report views."""

from datetime import date

from pyramid.view import view_config

from donation_system.services.export import chart_to_data_uri, report_to_pdf
from donation_system.services.reports import daily_report, monthly_report, weekly_report


def _report_context(request, report, report_type):
    return {
        "report": report,
        "can_export": request.has_permission("export_data"),
        "chart_uri": chart_to_data_uri(
            report.get("chart_data", {}),
            report["title"],
            report.get("chart_xlabel"),
        ),
        "report_type": report_type,
    }


@view_config(route_name="report_daily", renderer="reports/daily.html", permission="view_reports")
def report_daily_view(request):
    report_date = request.params.get("date")
    parsed = date.fromisoformat(report_date) if report_date else None
    report = daily_report(request.dbsession, parsed)
    return _report_context(request, report, "daily")


@view_config(route_name="report_weekly", renderer="reports/weekly.html", permission="view_reports")
def report_weekly_view(request):
    end_date = request.params.get("end_date")
    parsed = date.fromisoformat(end_date) if end_date else None
    report = weekly_report(request.dbsession, parsed)
    return _report_context(request, report, "weekly")


@view_config(route_name="report_monthly", renderer="reports/monthly.html", permission="view_reports")
def report_monthly_view(request):
    year = request.params.get("year")
    month = request.params.get("month")
    report = monthly_report(
        request.dbsession,
        int(year) if year else None,
        int(month) if month else None,
    )
    return _report_context(request, report, "monthly")


@view_config(route_name="report_pdf", permission="export_data")
def report_pdf_view(request):
    report_type = request.matchdict["report_type"]
    if report_type == "daily":
        report_date = request.params.get("date")
        parsed = date.fromisoformat(report_date) if report_date else None
        report = daily_report(request.dbsession, parsed)
    elif report_type == "weekly":
        end_date = request.params.get("end_date")
        parsed = date.fromisoformat(end_date) if end_date else None
        report = weekly_report(request.dbsession, parsed)
    elif report_type == "monthly":
        year = request.params.get("year")
        month = request.params.get("month")
        report = monthly_report(
            request.dbsession,
            int(year) if year else None,
            int(month) if month else None,
        )
    else:
        from pyramid.httpexceptions import HTTPNotFound

        raise HTTPNotFound()

    pdf_bytes = report_to_pdf(report, report_type)
    filename = f"{report_type}_report.pdf"
    response = request.response
    response.content_type = "application/pdf"
    response.content_disposition = f'attachment; filename="{filename}"'
    response.body = pdf_bytes
    return response
