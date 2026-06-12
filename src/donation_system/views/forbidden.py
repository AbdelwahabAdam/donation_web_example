"""Handle unauthorized access by redirecting to login."""

from pyramid.httpexceptions import HTTPForbidden, HTTPFound
from pyramid.response import Response
from pyramid.view import forbidden_view_config


@forbidden_view_config()
def forbidden(request):
    if not request.authenticated_userid:
        login_url = request.route_url("login")
        if request.url != login_url:
            return HTTPFound(location=login_url)
    return Response("Forbidden", status=403)
