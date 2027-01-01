from channels.routing import ProtocolTypeRouter
from django.conf import settings


def test_asgi_application_routes_http_and_websocket() -> None:
    from config.asgi import application

    assert isinstance(application, ProtocolTypeRouter)
    assert set(application.application_mapping) == {"http", "websocket"}


def test_database_connections_are_not_kept_between_requests() -> None:
    # A request thread is never reused under ASGI, so a kept connection is not either.
    assert settings.DATABASES["default"]["CONN_MAX_AGE"] == 0
