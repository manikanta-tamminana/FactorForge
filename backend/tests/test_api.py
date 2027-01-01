from __future__ import annotations

import io

import numpy as np
import pandas as pd
import pytest
from factorforge.api import main as api
from factorforge.storage.sqlite import RunStore
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    (data_dir / "imports").mkdir(parents=True)
    monkeypatch.setattr(api, "DATA_DIR", data_dir)
    monkeypatch.setattr(api, "store", RunStore(tmp_path / "runs.sqlite3"))
    with TestClient(api.app) as test_client:
        yield test_client


def csv_bytes(n: int = 620) -> bytes:
    dates = pd.bdate_range("2022-01-03", periods=n)
    close = 100 + np.arange(n) * 0.1 + 2 * np.sin(np.arange(n) / 12)
    df = pd.DataFrame(
        {
            "symbol": "DEMO",
            "date": dates.strftime("%Y-%m-%d"),
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": 1000,
        }
    )
    return df.to_csv(index=False).encode()


def test_health_and_strategy_contract(client: TestClient) -> None:
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/api/v1/openapi.json").status_code == 200
    response = client.get("/api/v1/strategies")
    assert len(response.json()["factor_names"]) == 5
    assert response.headers["x-content-type-options"] == "nosniff"


def test_import_backtest_status_and_exports(client: TestClient) -> None:
    upload = {"file": ("bars.csv", io.BytesIO(csv_bytes()), "text/csv")}
    imported = client.post(
        "/api/v1/datasets",
        files=upload,
        data={
            "source": "explicitly synthetic test fixture",
            "adjustment_basis": "synthetic",
            "require_two_years": "true",
        },
    )
    assert imported.status_code == 201, imported.text
    dataset_id = imported.json()["dataset_id"]
    assert client.get("/api/v1/datasets").json()["datasets"]
    assert client.get(f"/api/v1/datasets/{dataset_id}").status_code == 200
    run = client.post(
        "/api/v1/backtests",
        json={
            "dataset_id": dataset_id,
            "strategy": {
                "short_window": 5,
                "long_window": 15,
                "momentum_window": 5,
                "volatility_window": 5,
                "volume_window": 5,
                "efficiency_window": 5,
            },
        },
    )
    assert run.status_code == 202, run.text
    run_id = run.json()["run_id"]
    result = client.get(f"/api/v1/backtests/{run_id}").json()
    assert result["status"] == "completed"
    assert result["result"]["manifest"]["evaluated_bars"] == 496
    assert result["result"]["evaluation"].startswith("development only")
    assert result["result"]["data_manifest"]["source"] == "explicitly synthetic test fixture"
    assert len(result["result"]["cost_sensitivity"]) == 4
    assert len(result["result"]["lookback_sensitivity"]) == 3
    assert len(result["result"]["weight_sensitivity"]) == 2
    assert set(result["result"]["development_metrics"]) == {"train", "validation"}
    assert client.get(f"/api/v1/backtests/{run_id}/export/json").status_code == 200
    assert "date,nav" in client.get(f"/api/v1/backtests/{run_id}/export/csv").text
    assert "date,side,quantity" in client.get(f"/api/v1/backtests/{run_id}/export/trades").text
    assert (
        "FactorForge historical simulation"
        in client.get(f"/api/v1/backtests/{run_id}/export/markdown").text
    )
    final = client.post(
        "/api/v1/final-evaluations",
        json={
            "dataset_id": dataset_id,
            "strategy": {
                "short_window": 5,
                "long_window": 15,
                "momentum_window": 5,
                "volatility_window": 5,
                "volume_window": 5,
                "efficiency_window": 5,
            },
        },
    )
    assert final.status_code == 202, final.text
    final_result = client.get(f"/api/v1/backtests/{final.json()['run_id']}").json()
    assert final_result["result"]["manifest"]["evaluated_bars"] == 124
    assert final_result["result"]["evaluation"].startswith("one-shot final")
    repeat = client.post(
        "/api/v1/final-evaluations",
        json={"dataset_id": dataset_id, "strategy": {}},
    )
    assert repeat.status_code == 409
    assert client.get(f"/api/v1/final-evaluations/{dataset_id}").json()["status"] == "completed"
    assert client.get("/api/v1/backtests?limit=1").json()["runs"]


def test_invalid_dataset_and_unknown_run(client: TestClient) -> None:
    upload = {"file": ("bad.csv", io.BytesIO(b"bad\n1\n"), "text/csv")}
    response = client.post(
        "/api/v1/datasets",
        files=upload,
        data={"source": "test", "adjustment_basis": "test", "require_two_years": "false"},
    )
    assert response.status_code == 422
    assert client.get("/api/v1/backtests/does-not-exist").status_code == 404
