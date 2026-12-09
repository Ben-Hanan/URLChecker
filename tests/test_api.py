"""Tests for the HTTP layer: the FastAPI app and its Lambda adapter."""

from dataclasses import dataclass
from typing import Any

from fastapi.testclient import TestClient
from mangum.types import LambdaCognitoIdentity, LambdaMobileClientContext

from urlchecker.api import app, handler


@dataclass
class FakeLambdaContext:
    """Complete test double for the Lambda context, satisfying mangum's `LambdaContext` protocol."""

    function_name: str = "urlchecker-test-api"
    function_version: str = "$LATEST"
    invoked_function_arn: str = (
        "arn:aws:lambda:ap-southeast-1:123456789012:function:urlchecker-test-api"
    )
    memory_limit_in_mb: int = 512
    aws_request_id: str = "test-request-id"
    log_group_name: str = "/aws/lambda/urlchecker-test-api"
    log_stream_name: str = "2026/12/09/[$LATEST]test"
    identity: LambdaCognitoIdentity | None = None
    client_context: LambdaMobileClientContext | None = None

    def get_remaining_time_in_millis(self) -> int:
        return 30_000


def test_healthz_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_route_returns_404() -> None:
    client = TestClient(app)

    response = client.get("/does-not-exist")

    assert response.status_code == 404


def _rest_api_event(method: str, path: str) -> dict[str, Any]:
    """Minimal API Gateway REST API (v1 payload) proxy event, as Lambda receives it."""
    return {
        "resource": path,
        "path": path,
        "httpMethod": method,
        "headers": {"Host": "abc123.execute-api.ap-southeast-1.amazonaws.com"},
        "multiValueHeaders": {"Host": ["abc123.execute-api.ap-southeast-1.amazonaws.com"]},
        "queryStringParameters": None,
        "multiValueQueryStringParameters": None,
        "pathParameters": None,
        "stageVariables": None,
        "requestContext": {
            "resourcePath": path,
            "httpMethod": method,
            "path": f"/test{path}",
            "stage": "test",
            "requestId": "test-request-id",
            "identity": {"sourceIp": "203.0.113.10"},
        },
        "body": None,
        "isBase64Encoded": False,
    }


def test_lambda_handler_serves_healthz_from_api_gateway_event() -> None:
    response = handler(_rest_api_event("GET", "/healthz"), FakeLambdaContext())

    assert response["statusCode"] == 200
    assert response["body"] == '{"status":"ok"}'
