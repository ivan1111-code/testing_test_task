import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx
import pytest
import pytest_asyncio

API_HOST = "127.0.0.1"
API_PORT = 8000
API_URL = f"http://{API_HOST}:{API_PORT}/api"
APP_MODULE = "app:app"          # app.py в корне, переменная app = FastAPI()
PROJECT_ROOT = Path(__file__).parent
SERVER_START_TIMEOUT = 15.0
TIMEOUT = 10.0


def _wait_for_port(host: str, port: int, timeout: float) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex((host, port)) == 0:
                return
        time.sleep(0.2)
    raise RuntimeError(f"Server on {host}:{port} did not start in {timeout}s")


@pytest.fixture(scope="session", autouse=True)
def api_server():
    """Поднимает uvicorn на время тестовой сессии и гасит после."""
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            APP_MODULE,
            "--host", API_HOST,
            "--port", str(API_PORT),
            "--log-level", "warning",
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        _wait_for_port(API_HOST, API_PORT, SERVER_START_TIMEOUT)
        yield proc
    except RuntimeError:
        try:
            out, _ = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, _ = proc.communicate()
        print("\n=== uvicorn output ===\n" + out + "\n======================")
        raise
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


@pytest_asyncio.fixture
async def client():
    async with httpx.AsyncClient(base_url=API_URL, timeout=TIMEOUT) as c:
        yield c


@pytest.fixture
def user_payload():
    suffix = uuid.uuid4().hex[:8]
    return {
        "username": f"testuser_{suffix}",
        "password": "testpass",
        "email": f"testuser_{suffix}@example.com",
        "name": "Test User",
    }


@pytest_asyncio.fixture
async def registered_user(client, user_payload):
    res = await client.post("/register", json=user_payload)
    assert res.status_code == 201, f"register failed: {res.status_code} {res.text}"
    body = res.json()
    assert "access_token" in body

    yield {**user_payload, "access_token": body["access_token"]}

    try:
        await client.delete(
            "/profile",
            headers={"Authorization": f"Bearer {body['access_token']}"},
        )
    except Exception:
        pass


@pytest_asyncio.fixture
async def auth_headers(registered_user):
    return {"Authorization": f"Bearer {registered_user['access_token']}"}