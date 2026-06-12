"""User management views."""

from pyramid.httpexceptions import HTTPFound, HTTPNotFound
from pyramid.view import view_config

from donation_system.models import User
from donation_system.security import ROLES
from donation_system.services.audit import log_action
from donation_system.services.passwords import hash_password


@view_config(route_name="user_list", renderer="users/list.html", permission="manage_users")
def user_list(request):
    users = request.dbsession.query(User).order_by(User.username).all()
    return {"users": users}


@view_config(route_name="user_new", renderer="users/form.html", permission="manage_users")
def user_new(request):
    error = None
    form = {"username": "", "full_name": "", "role": "viewer", "password": ""}

    if request.method == "POST":
        form, error = _parse_user_form(request, is_new=True)
        if not error:
            existing = (
                request.dbsession.query(User).filter_by(username=form["username"]).first()
            )
            if existing:
                error = "Username already exists."
            else:
                user = User(
                    username=form["username"],
                    full_name=form["full_name"],
                    role=form["role"],
                    password_hash=hash_password(form["password"]),
                )
                request.dbsession.add(user)
                request.dbsession.flush()
                log_action(
                    request,
                    "Create User",
                    record_type="user",
                    record_id=user.id,
                    details=f"Created user {user.username}",
                )
                return HTTPFound(location=request.route_url("user_list"))

    return {"form": form, "error": error, "roles": ROLES, "action": "Create"}


@view_config(route_name="user_edit", renderer="users/form.html", permission="manage_users")
def user_edit(request):
    user = request.dbsession.get(User, int(request.matchdict["id"]))
    if not user:
        raise HTTPNotFound()

    error = None
    form = {
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "password": "",
    }

    if request.method == "POST":
        form, error = _parse_user_form(request, is_new=False)
        if not error:
            user.full_name = form["full_name"]
            user.role = form["role"]
            if form["password"]:
                user.password_hash = hash_password(form["password"])
            log_action(
                request,
                "Update User",
                record_type="user",
                record_id=user.id,
                details=f"Updated user {user.username}",
            )
            return HTTPFound(location=request.route_url("user_list"))

    return {"form": form, "error": error, "roles": ROLES, "action": "Edit", "user": user}


@view_config(route_name="user_deactivate", permission="manage_users")
def user_deactivate(request):
    if request.method != "POST":
        raise HTTPNotFound()

    user = request.dbsession.get(User, int(request.matchdict["id"]))
    if not user:
        raise HTTPNotFound()

    if user.username == request.authenticated_userid:
        return HTTPFound(location=request.route_url("user_list"))

    user.is_active = False
    log_action(
        request,
        "Deactivate User",
        record_type="user",
        record_id=user.id,
        details=f"Deactivated user {user.username}",
    )
    return HTTPFound(location=request.route_url("user_list"))


def _parse_user_form(request, is_new):
    form = {
        "username": request.params.get("username", "").strip(),
        "full_name": request.params.get("full_name", "").strip(),
        "role": request.params.get("role", "viewer").strip(),
        "password": request.params.get("password", ""),
    }

    if not form["username"]:
        return form, "Username is required."
    if not form["full_name"]:
        return form, "Full name is required."
    if form["role"] not in ROLES:
        return form, "Invalid role."
    if is_new and len(form["password"]) < 8:
        return form, "Password must be at least 8 characters."
    if not is_new and form["password"] and len(form["password"]) < 8:
        return form, "Password must be at least 8 characters."

    return form, None
