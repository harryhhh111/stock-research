"""同步 Polygon 行情到 factcheck/cache/market-data/polygon/<频率>/。

从环境变量或仓库根目录 .env 读取 POLYGON_API_KEY。
三只标的都完成后发布同一批次，固定历史输入由仓库快照提供。
"""
import csv
import datetime as dt
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time

from stock_price_batches import CSV_FIELDS, FACTCHECK, MARKET_CACHE, TICKERS, write_manifest


ROOT = FACTCHECK.parents[1]
FROM_DATE = '2025-10-21'                   # 一年窗口起点
INTERVAL = 'day'                           # 免费档日线确定可用；1h 待实测
LIMIT = 50000                              # 单次请求上限（一年日线 ≈ 250 根，远够用）


def load_key():
    k = os.environ.get('POLYGON_API_KEY')
    if k and k.strip():
        return k.strip()
    env = ROOT / '.env'
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith('POLYGON_API_KEY='):
                v = line.split('=', 1)[1].strip()
                if v:
                    return v
    sys.exit('缺少 POLYGON_API_KEY：注册 https://polygon.io 免费 key 后写入根目录 .env'
             '（一行 POLYGON_API_KEY=你的key），或在环境变量中提供。')


def fetch_bars(ticker, key, to_date):
    url = (f'https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/{INTERVAL}'
           f'/{FROM_DATE}/{to_date}?adjusted=true&sort=asc&limit={LIMIT}&apiKey={key}')
    for attempt in range(3):
        try:
            # 本机网络对交易所类 API 走 TLS 拦截代理，urllib 校验失败；curl 走系统配置可用
            r = subprocess.run(['curl', '-s', '--max-time', '30', url],
                               capture_output=True, text=True, check=True)
            doc = json.loads(r.stdout)
            status = doc.get('status')
            if status in ('OK', 'DELAYED'):     # 免费档返回 DELAYED（15分钟延迟），同为成功
                return doc.get('results') or []
            if status == 'NOT_FOUND':
                return []
            raise RuntimeError(f'{ticker}: status={status} message={doc.get("error") or doc.get("message")}')
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            detail = str(exc).replace(key, '[redacted]')
            if attempt == 2:
                raise RuntimeError(f'{ticker}：{detail}') from None
            print(f'  {ticker} 第{attempt + 1}次失败（{detail}），2s 后重试')
            time.sleep(2)


def sync_batch(key):
    frequency = {'day': '1d', 'hour': '1h'}[INTERVAL]
    MARKET_CACHE.mkdir(parents=True, exist_ok=True)
    latest = MARKET_CACHE / frequency
    previous = MARKET_CACHE / f'.{frequency}-previous'
    staging = MARKET_CACHE / f'.{frequency}-staging'
    with (MARKET_CACHE / f'.{frequency}.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Once the prepared directory is promoted, the whole batch is visible together.
        if previous.exists():
            if latest.exists():
                shutil.rmtree(previous)
            else:
                previous.rename(latest)
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir()
        try:
            to_date = dt.date.today().isoformat()
            for index, ticker in enumerate(TICKERS):
                if index:
                    time.sleep(13)
                rows = fetch_bars(ticker, key, to_date)
                if not rows:
                    raise ValueError(f'{ticker}：未获取行情，整批取消发布')
                with (staging / f'{ticker.lower()}.csv').open('w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerow(CSV_FIELDS)
                    for bar in rows:
                        writer.writerow([bar['t'], bar['o'], bar['h'], bar['l'], bar['c'], bar['v'],
                                         bar.get('vw', ''), bar.get('n', '')])
            manifest = write_manifest(staging, {
                'provider': 'Polygon.io',
                'frequency': frequency,
                'adjusted': True,
                'requested_from': FROM_DATE,
                'requested_to': to_date,
                'batch_id': dt.datetime.now(dt.timezone.utc).isoformat(),
            })
            if latest.exists():
                latest.rename(previous)
            try:
                staging.rename(latest)
            except BaseException:
                if previous.exists() and not latest.exists():
                    previous.rename(latest)
                raise
            if previous.exists():
                shutil.rmtree(previous)
        finally:
            if staging.exists():
                shutil.rmtree(staging)

    for ticker, info in manifest['files'].items():
        print(f"{ticker}: {info['rows']} bars, {info['first_utc_date']} ~ {info['last_utc_date']} UTC")
    print('已发布完整批次', latest)


def main():
    try:
        sync_batch(load_key())
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        sys.exit(f'行情同步失败：{exc}')


if __name__ == '__main__':
    main()
