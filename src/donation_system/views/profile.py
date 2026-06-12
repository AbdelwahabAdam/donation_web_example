"""User profile and password management."""

from pyramid.httpexceptions import HTTPFound
from pyramid.view import view_config

from donation_system.models import User
from donation_system.services.audit import log_action
from donation_system.services.passwords import hash_password, verify_password


def _current_user(request):
    return (
        request.dbsession.query(User)
        .filter_by(username=request.authenticated_userid)
        .first()
    )


@view_config(route_name="profile", renderer="profile.html", permission="manage_profile")
def profile(request):
    user = _current_user(request)
    error = None
    success = None
    form = {"full_name": user.full_name}

    if request.method == "POST":
        action = request.params.get("action", "update_profile")

        if action == "update_profile":
            full_name = request.params.get("full_name", "").strip()
            if not full_name:
                error = "Full name is required."
            else:
                user.full_name = full_name
                form["full_name"] = full_name
                log_action(request, "Update Profile", record_type="user", record_id=user.id)
                success = "Profile updated."

        elif action == "change_password":
            current = request.params.get("current_password", "")
            new_password = request.params.get("new_password", "")
            confirm = request.params.get("confirm_password", "")

            if not verify_password(current, user.password_hash):
                error = "Current password is incorrect."
            elif len(new_password) < 8:
                error = "New password must be at least 8 characters."
            elif new_password != confirm:
                error = "New passwords do not match."
            else:
                user.password_hash = hash_password(new_password)
                log_action(
                    request,
                    "Change Password",
                    record_type="user",
                    record_id=user.id,
                )
                success = "Password changed successfully."

    return {"form": form, "error": error, "success": success, "user": user}
