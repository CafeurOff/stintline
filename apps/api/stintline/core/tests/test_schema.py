import pytest
from django.urls import reverse
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView


@pytest.mark.django_db
def test_openapi_schema_lists_versioned_endpoints() -> None:
    response = APIClient().get(reverse("schema"), {"format": "json"})

    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "StintLine API"
    assert all(path.startswith("/api/v1/") for path in schema["paths"])
    assert "/api/v1/health" in schema["paths"]


def test_docs_page_loads_a_fixed_version_of_swagger_ui() -> None:
    page = APIClient().get(reverse("docs")).content.decode()

    assert "swagger-ui-dist@" in page
    assert "@latest" not in page


def test_rate_limits_ignore_an_address_the_client_made_up() -> None:
    def client_of(forwarded: str) -> str | None:
        request = APIRequestFactory().post("/", HTTP_X_FORWARDED_FOR=forwarded)
        return ScopedRateThrottle().get_ident(APIView().initialize_request(request))

    assert client_of("198.51.100.1, 203.0.113.9") == "203.0.113.9"
    assert client_of("198.51.100.2, 203.0.113.9") == "203.0.113.9"
