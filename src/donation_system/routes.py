"""URL routing."""


def includeme(config):
    config.add_route("home", "/")
    config.add_route("login", "/login")
    config.add_route("logout", "/logout")
    config.add_route("profile", "/profile")

    config.add_route("donation_list", "/donations")
    config.add_route("donation_new", "/donations/new")
    config.add_route("donation_edit", "/donations/{id}/edit")
    config.add_route("donation_delete", "/donations/{id}/delete")

    config.add_route("donation_export_csv", "/donations/export/csv")

    config.add_route("user_list", "/users")
    config.add_route("user_new", "/users/new")
    config.add_route("user_edit", "/users/{id}/edit")
    config.add_route("user_deactivate", "/users/{id}/deactivate")

    config.add_route("report_daily", "/reports/daily")
    config.add_route("report_weekly", "/reports/weekly")
    config.add_route("report_monthly", "/reports/monthly")
    config.add_route("report_pdf", "/reports/{report_type}/pdf")

    config.add_route("audit_list", "/audit")

    config.add_route("donor_list", "/donors")
    config.add_route("donor_new", "/donors/new")
    config.add_route("donor_edit", "/donors/{id}/edit")
    config.add_route("donor_view", "/donors/{id}")
    config.add_route("donor_deactivate", "/donors/{id}/deactivate")

    config.add_route("report_email_list", "/report-emails")
    config.add_route("report_email_add", "/report-emails/add")
    config.add_route("report_email_edit", "/report-emails/{id}/edit")
    config.add_route("report_email_delete", "/report-emails/{id}/delete")
    config.add_route("report_email_set_admin", "/report-emails/{id}/set-admin")
