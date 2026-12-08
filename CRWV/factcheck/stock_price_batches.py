"""Paths and input manifests for the NBIS/CRWV backtest."""

import csv
import datetime as dt
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path


FACTCHECK = Path(__file__).resolve().parent
MARKET_CACHE = FACTCHECK / 'cache' / 'market-data' / 'polygon'
SNAPSHOTS = FACTCHECK / 'data' / 'backtests' / 'nbis-crwv'
TRIAL_RESULT = FACTCHECK / 'cache' / 'backtests' / 'nbis-crwv' / 'result.json'
TICKERS = ('NBIS', 'CRWV', 'QQQ')
CSV_FIELDS = ('t_ms', 'open', 'high', 'low', 'close', 'volume', 'vwap', 'n_trades')


def write_manifest(directory, metadata):
    files = {}
    for ticker in TICKERS:
        raw = (directory / f'{ticker.lower()}.csv').read_bytes()
        csv_rows = csv.DictReader(StringIO(raw.decode('utf-8')))
        if csv_rows.fieldnames != list(CSV_FIELDS):
            raise ValueError(f'{ticker}：行情 CSV 列与预期不符')
        timestamps = []
        for row in csv_rows:
            stamp, close = int(row['t_ms']), float(row['close'])
            if stamp <= 0 or (timestamps and stamp <= timestamps[-1]):
                raise ValueError(f'{ticker}：行情时间戳必须为正数并严格升序')
            if not math.isfinite(close) or close <= 0:
                raise ValueError(f'{ticker}：收盘价须为有限正数')
            timestamps.append(stamp)
        if not timestamps:
            raise ValueError(f'{ticker}：行情 CSV 无数据')
        first = dt.datetime.fromtimestamp(timestamps[0] / 1000, dt.timezone.utc)
        last = dt.datetime.fromtimestamp(timestamps[-1] / 1000, dt.timezone.utc)
        files[ticker] = {
            'rows': len(timestamps),
            'first_utc_date': first.date().isoformat(),
            'last_utc_date': last.date().isoformat(),
            'sha256': sha256(raw).hexdigest(),
        }
    manifest = {**metadata, 'files': files}
    (directory / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    return manifest


def read_daily_batch(directory):
    manifest = json.loads((directory / 'manifest.json').read_bytes())
    if manifest['frequency'] != '1d' or set(manifest['files']) != set(TICKERS):
        raise ValueError('行情清单须列出完整的 NBIS、CRWV 与 QQQ 日线批次')
    data = {}
    for ticker in TICKERS:
        raw = (directory / f'{ticker.lower()}.csv').read_bytes()
        if sha256(raw).hexdigest() != manifest['files'][ticker]['sha256']:
            raise ValueError(f'{ticker}：行情哈希与清单不符，请检查是否混用了不同批次')
        data[ticker] = raw
    return manifest, data
