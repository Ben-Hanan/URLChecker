"""Pydantic models for the HTTP API (request and response bodies)."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Body of `GET /healthz`."""

    status: Literal["ok"]
