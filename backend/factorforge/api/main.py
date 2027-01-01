from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from factorforge.api.schemas import BacktestRequest
from factorforge.domain.backtest import run_backtest
from factorforge.domain.data import (
    DataValidationError,
    chronological_split,
    make_manifest,
    parse_csv,
    validate_bars,
)
from factorforge.domain.factors import FACTOR_NAMES
from factorforge.storage.sqlite import RunStore

DATA_DIR = Path(os.environ.get("FACTORFORGE_DATA_DIR", "./backend/data")).resolve()
MAX_BYTES = int(os.environ.get("FACTORFORGE_MAX_UPLOAD_BYTES", "10000000"))
MAX_BARS = int(os.environ.get("FACTORFORGE_MAX_BARS", "50000"))
DB_PATH = Path(os.environ.get("FACTORFORGE_DATABASE_PATH", "./factorforge.sqlite3")).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
(DATA_DIR / "imports").mkdir(exist_ok=True)
store = RunStore(DB_PATH)
app = FastAPI(
    title="FactorForge Research API",
    version="0.1.0",
    openapi_url="/api/v1/openapi.json",
    description="Historical paper simulation only. No trading execution endpoints.",
)
origins = os.environ.get("FACTORFORGE_CORS_ORIGINS", "http://127.0.0.1:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Any, call_next: Any) -> Any:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/strategies")
def strategies() -> dict[str, Any]:
    return {
        "factor_names": list(FACTOR_NAMES),
        "default": {
            "short_window": 20,
            "long_window": 50,
            "entry_threshold": 0.12,
            "exit_threshold": -0.08,
        },
        "mode": "historical paper simulation",
    }


@app.post("/api/v1/datasets", status_code=201)
async def import_dataset(
    file: UploadFile = File(...),
    source: str = Form(...),
    adjustment_basis: str = Form(...),
    require_two_years: bool = Form(default=True),
) -> dict[str, Any]:
    if file.filename is None or not file.filename.lower().endswith(".csv"):
        raise HTTPException(415, "Upload a CSV file")
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "CSV exceeds configured upload limit")
    try:
        bars, digest = parse_csv(content, min_years=2.0 if require_two_years else 0.0)
        if len(bars) > MAX_BARS:
            raise DataValidationError(f"Dataset exceeds configured limit of {MAX_BARS} bars")
        manifest = make_manifest(bars, digest, source, adjustment_basis)
    except DataValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    safe_path = (DATA_DIR / "imports" / f"{digest}.csv").resolve()
    if DATA_DIR not in safe_path.parents:
        raise HTTPException(400, "Invalid import location")
    if not safe_path.exists():
        bars.to_csv(safe_path, index=False, date_format="%Y-%m-%d")
    manifest_path = safe_path.with_suffix(".manifest.json")
    if not manifest_path.exists():
        manifest_path.write_text(json.dumps(manifest.__dict__, indent=2), encoding="utf-8")
    return {
        "dataset_id": digest,
        "manifest": manifest.__dict__,
        "coverage_years": round((bars.date.iloc[-1] - bars.date.iloc[0]).days / 365.2425, 3),
        "synthetic_data_warning": "Only use lawful, real market data for market-performance claims.",
    }


@app.get("/api/v1/datasets")
def list_datasets() -> dict[str, list[dict[str, Any]]]:
    manifests = []
    for path in (DATA_DIR / "imports").glob("*.manifest.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            manifests.append(
                {"dataset_id": path.name.removesuffix(".manifest.json"), "manifest": data}
            )
        except (OSError, json.JSONDecodeError):
            continue
    return {"datasets": manifests}


@app.get("/api/v1/datasets/{dataset_id}")
def get_dataset(dataset_id: str) -> dict[str, Any]:
    if len(dataset_id) != 64 or any(ch not in "0123456789abcdef" for ch in dataset_id):
        raise HTTPException(404, "Dataset not found")
    path = (DATA_DIR / "imports" / f"{dataset_id}.manifest.json").resolve()
    if DATA_DIR not in path.parents or not path.is_file():
        raise HTTPException(404, "Dataset not found")
    return {"dataset_id": dataset_id, "manifest": json.loads(path.read_text(encoding="utf-8"))}


@app.post("/api/v1/backtests", status_code=202)
def create_backtest(request: BacktestRequest) -> dict[str, str]:
    dataset_path = (DATA_DIR / "imports" / f"{request.dataset_id}.csv").resolve()
    if DATA_DIR not in dataset_path.parents or not dataset_path.is_file():
        raise HTTPException(404, "Dataset not found")
    run_id = uuid.uuid4().hex
    store.create(run_id)
    try:
        import pandas as pd

        from factorforge.domain.data import validate_bars

        bars = validate_bars(pd.read_csv(dataset_path), min_years=2.0)
        splits = chronological_split(bars)
        dev_end = splits["test"][0]
        development_bars = bars.iloc[:dev_end].reset_index(drop=True)
        result = run_backtest(
            development_bars,
            request.strategy.to_config(),
            initial_cash=request.initial_cash,
            include_sensitivity=True,
        )
        train_start, train_end = splits["train"]
        validation_start, validation_end = splits["validation"]
        result["development_metrics"] = {
            "train": run_backtest(
                bars,
                request.strategy.to_config(),
                initial_cash=request.initial_cash,
                start_index=train_start,
                end_index=train_end,
                include_ablation=False,
            )["metrics"],
            "validation": run_backtest(
                bars,
                request.strategy.to_config(),
                initial_cash=request.initial_cash,
                start_index=validation_start,
                end_index=validation_end,
                include_ablation=False,
            )["metrics"],
        }
        result["run_id"] = run_id
        result["dataset_id"] = request.dataset_id
        result["data_manifest"] = json.loads(
            (DATA_DIR / "imports" / f"{request.dataset_id}.manifest.json").read_text(
                encoding="utf-8"
            )
        )
        result["evaluation"] = "development only; final 20 percent was not read by the simulator"
        result["split_dates"] = {
            name: {
                "first": bars.iloc[start].date.date().isoformat(),
                "last": bars.iloc[end - 1].date.date().isoformat(),
            }
            for name, (start, end) in splits.items()
        }
        result["manifest"]["dataset_sha256"] = request.dataset_id
        result["manifest"]["created_at_utc"] = datetime.now(UTC).isoformat()
        result["manifest"]["report_sha256"] = hashlib.sha256(
            json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        store.complete(run_id, result)
        return {"run_id": run_id, "status": "completed"}
    except Exception as exc:
        store.fail(run_id, str(exc))
        raise HTTPException(422, "Backtest failed validation or computation") from exc


@app.post("/api/v1/final-evaluations", status_code=202)
def create_final_evaluation(request: BacktestRequest) -> dict[str, str]:
    dataset_path = (DATA_DIR / "imports" / f"{request.dataset_id}.csv").resolve()
    if DATA_DIR not in dataset_path.parents or not dataset_path.is_file():
        raise HTTPException(404, "Dataset not found")
    run_id = uuid.uuid4().hex
    config = request.strategy.to_config()
    config_hash = hashlib.sha256(
        json.dumps(config.__dict__, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if not store.reserve_final(request.dataset_id, run_id, config_hash):
        raise HTTPException(
            409, "This dataset already has a final holdout attempt. It cannot be repeated."
        )
    store.create(run_id)
    try:
        import pandas as pd

        bars = validate_bars(pd.read_csv(dataset_path), min_years=2.0)
        splits = chronological_split(bars)
        start, end = splits["test"]
        result = run_backtest(
            bars, config, initial_cash=request.initial_cash, start_index=start, end_index=end
        )
        result["run_id"] = run_id
        result["dataset_id"] = request.dataset_id
        result["data_manifest"] = json.loads(
            (DATA_DIR / "imports" / f"{request.dataset_id}.manifest.json").read_text(
                encoding="utf-8"
            )
        )
        result["evaluation"] = (
            "one-shot final holdout; settings must be frozen before this evaluation"
        )
        result["split_dates"] = {
            "final_test": {
                "first": bars.iloc[start].date.date().isoformat(),
                "last": bars.iloc[end - 1].date.date().isoformat(),
            }
        }
        result["manifest"]["dataset_sha256"] = request.dataset_id
        result["manifest"]["config_sha256"] = config_hash
        result["manifest"]["created_at_utc"] = datetime.now(UTC).isoformat()
        result["manifest"]["report_sha256"] = hashlib.sha256(
            json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        store.complete(run_id, result)
        store.finish_final(request.dataset_id, "completed")
        return {"run_id": run_id, "status": "completed", "evaluation": "final holdout"}
    except Exception as exc:
        store.fail(run_id, str(exc))
        store.finish_final(request.dataset_id, "failed; retry prohibited")
        raise HTTPException(
            422, "Final evaluation failed; this one-shot attempt is recorded"
        ) from exc


@app.get("/api/v1/final-evaluations/{dataset_id}")
def get_final_evaluation(dataset_id: str) -> dict[str, Any]:
    record = store.final_for_dataset(dataset_id)
    if record is None:
        return {"dataset_id": dataset_id, "status": "not_started"}
    return record


@app.get("/api/v1/backtests/{run_id}")
def get_backtest(run_id: str) -> dict[str, Any]:
    record = store.get(run_id)
    if record is None:
        raise HTTPException(404, "Run not found")
    return record


@app.get("/api/v1/backtests")
def list_backtests(
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, list[dict[str, Any]]]:
    return {"runs": store.list(limit)}


@app.get("/api/v1/backtests/{run_id}/export/{kind}")
def export_backtest(run_id: str, kind: str) -> Response:
    record = store.get(run_id)
    if record is None or record["result"] is None:
        raise HTTPException(404, "Completed run not found")
    result = record["result"]
    if kind == "json":
        return Response(json.dumps(result, indent=2), media_type="application/json")
    if kind == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["date", "nav"])
        writer.writeheader()
        writer.writerows(result["equity"])
        return Response(output.getvalue(), media_type="text/csv")
    if kind == "trades":
        output = io.StringIO()
        fields = ["date", "side", "quantity", "price", "fee", "slippage_cost", "reason"]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result["trades"])
        return Response(output.getvalue(), media_type="text/csv")
    if kind == "markdown":
        metrics = result["metrics"]
        manifest = result.get("manifest", {})
        data = result.get("data_manifest", {})
        periods = "\n".join(
            f"| {period} | {profit:.2f} |"
            for period, profit in metrics.get("monthly_profit", {}).items()
        )
        body = (
            "# FactorForge historical simulation\n\n"
            "Historical paper simulation only. Results are not investment advice.\n\n"
            f"- Evaluation: {result.get('evaluation', 'development simulation')}\n"
            f"- Symbol: {data.get('symbol', 'unknown')}\n"
            f"- Data source: {data.get('source', 'unknown')}\n"
            f"- Adjustment basis: {data.get('adjustment_basis', 'unknown')}\n"
            f"- Data SHA-256: {result.get('dataset_id', 'unknown')}\n"
            f"- Dates: {manifest.get('first_date', 'unknown')} to {manifest.get('last_date', 'unknown')}\n"
            f"- Bars evaluated: {manifest.get('evaluated_bars', 'unknown')}\n"
            f"- Net profit: {metrics['net_profit']:.2f}\n"
            f"- Gross profit before commissions and slippage: {metrics['gross_profit_before_costs']:.2f}\n"
            f"- Largest drawdown: {metrics['largest_drawdown_fraction']:.2%}\n"
            f"- Closed trades: {metrics['closed_trades']}\n"
            f"- Win rate: {metrics['win_rate']}\n"
            f"- Largest closed-trade loss: {metrics['largest_closed_trade_loss']:.2f}\n"
            f"- Commissions: {metrics['total_fees']:.2f}\n"
            f"- Slippage: {metrics['total_slippage']:.2f}\n"
            f"- Buy-and-hold profit before costs: {metrics['buy_and_hold_profit_pre_cost']:.2f}\n"
            f"- Daily target: {metrics['daily_target_fraction']:.2%}, successes {metrics.get('daily_target_success_sessions', 0)}, misses {metrics.get('daily_target_missed_sessions', 0)}\n\n"
            "## Monthly net profit\n\n| Month | Rupees |\n|---|---:|\n"
            f"{periods or '| No periods | 0.00 |'}\n\n"
            "## Frozen strategy configuration\n\n"
            f"```json\n{json.dumps(manifest.get('strategy', {}), indent=2)}\n```\n\n"
            "Daily OHLC bars cannot resolve intraday fill ordering. Stops can be exceeded by gaps. "
            "A final holdout is one-shot per dataset. Synthetic data is software-test input only.\n"
        )
        return Response(body, media_type="text/markdown")
    raise HTTPException(400, "Export kind must be json, csv, trades, or markdown")
