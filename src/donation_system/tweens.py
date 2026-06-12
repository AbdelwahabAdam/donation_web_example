"""Database session lifecycle tween."""

from pyramid.response import Response


def includeme(config):
    config.add_tween("donation_system.tweens.dbsession_tween_factory")


def dbsession_tween_factory(handler, registry):
    def dbsession_tween(request):
        try:
            response = handler(request)
            session = request.dbsession
            if isinstance(response, Response) and response.status_int < 400:
                session.commit()
            else:
                session.rollback()
            return response
        except Exception:
            request.dbsession.rollback()
            raise
        finally:
            request.dbsession.close()

    return dbsession_tween
