"""Donation Management System - Pyramid application."""

import importlib.resources
import os

from donation_system.services.env import load_env

load_env()

from pyramid.config import Configurator
from pyramid.session import SignedCookieSessionFactory
from sqlalchemy import engine_from_config
from sqlalchemy.orm import sessionmaker

from donation_system.models import Base
from donation_system.security import AuthenticationPolicy, AuthorizationPolicy, groupfinder
from donation_system.services.schema import ensure_donor_schema


def main(global_config, **settings):
    settings = dict(settings)
    secret = os.environ.get("SECRET")
    if secret:
        settings["secret"] = secret
    session_secret = os.environ.get("SESSION_SECRET") or secret
    if session_secret:
        settings["session_secret"] = session_secret

    engine = engine_from_config(settings, "sqlalchemy.")
    session_factory = sessionmaker(bind=engine)
    ensure_donor_schema(engine)

    session_secret = settings.get("session_secret", settings["secret"])
    session_factory_pyramid = SignedCookieSessionFactory(session_secret)

    config = Configurator(settings=settings, session_factory=session_factory_pyramid)
    config.set_root_factory("donation_system.security.RootFactory")
    config.set_authentication_policy(
        AuthenticationPolicy(settings["secret"], callback=groupfinder)
    )
    config.set_authorization_policy(AuthorizationPolicy())

    config.include("pyramid_jinja2")
    config.add_jinja2_renderer(".html")
    templates_path = str(importlib.resources.files("donation_system") / "templates")
    config.add_jinja2_search_path(templates_path, name=".html")
    config.add_static_view("static", "donation_system:static", cache_max_age=3600)

    config.include("pyramid_tm")
    config.include(".tweens")
    config.include(".routes")

    config.add_request_method(
        lambda request: session_factory(),
        "dbsession",
        reify=True,
    )

    from donation_system.services.email import is_configured

    config.add_request_method(lambda request: is_configured(), "smtp_configured", reify=True)

    config.scan("donation_system.views")
    return config.make_wsgi_app()
