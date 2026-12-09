"""HTTP layer: the FastAPI app, and the AWS Lambda handler that adapts it."""

from fastapi import FastAPI
from mangum import Mangum

from urlchecker import __version__
from urlchecker.models import HealthResponse

app = FastAPI(title="URLChecker", version=__version__)


@app.get("/healthz")
def healthz() -> HealthResponse:
    """Liveness check. Does no I/O, so it stays cheap and cannot fail on a dependency."""
    return HealthResponse(status="ok")


# Lambda entry point. The app has no startup/shutdown work, so lifespan events are off.
handler = Mangum(app, lifespan="off")
