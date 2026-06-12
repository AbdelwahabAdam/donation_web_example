"""Authentication views."""

from pyramid.httpexceptions import HTTPFound, HTTPUnauthorized
from pyramid.security import forget, remember
from pyramid.view import view_config

from donation_system.models import User
from donation_system.services.audit import log_action
from donation_system.services.passwords import verify_password


@view_config(route_name="home", renderer="home.html", permission="view_home")
def home(request):
    return {}


@view_config(route_name="login", renderer="login.html", permission="view_login")
def login(request):
    if request.authenticated_userid:
        return HTTPFound(location=request.route_url("home"))

    error = None
    if request.method == "POST":
        username = request.params.get("username", "").strip()
        password = request.params.get("password", "")
        user = request.dbsession.query(User).filter_by(username=username).first()

        if user and user.is_active and verify_password(password, user.password_hash):
            headers = remember(request, username)
            log_action(request, "Login", details=f"User {username} logged in")
            return HTTPFound(location=request.route_url("home"), headers=headers)

        error = "Invalid username or password."

    return {"error": error}


@view_config(route_name="logout")
def logout(request):
    if request.authenticated_userid:
        log_action(request, "Logout", details=f"User {request.authenticated_userid} logged out")
    headers = forget(request)
    return HTTPFound(location=request.route_url("login"), headers=headers)


def login_required(request):
    if not request.authenticated_userid:
        raise HTTPUnauthorized()
