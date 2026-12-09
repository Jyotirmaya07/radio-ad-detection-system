from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

def test_health():
    response = client.get("/health")
    print("GET /health Status Code:", response.status_code)
    print("GET /health Body:", response.json())
    assert response.status_code == 200
    assert response.json() == {"status": "running"}
    print("VERIFICATION SUCCESS: Backend health route returning {'status': 'running'}")

if __name__ == "__main__":
    test_health()
