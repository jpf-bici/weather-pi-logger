#!/usr/bin/env python3

import os
import pymysql

import time
from datetime import datetime, timezone
from pathlib import Path

import board
import adafruit_bme280.basic as adafruit_bme280

INTERVAL_SECONDS = 10 * 60  # 10 minutes
I2C_ADDRESS = 0x77
OUTFILE = Path.home() / "weather_readings_utc_10min.csv"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_iso_z(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def c_to_f(c: float) -> float:
    return (c * 9.0 / 5.0) + 32.0


def seconds_until_next_boundary(interval_seconds: int) -> float:
    now_epoch = utc_now().timestamp()
    next_epoch = ((int(now_epoch) // interval_seconds) + 1) * interval_seconds
    return max(0.0, next_epoch - now_epoch)

def insert_reading_mysql(ts_utc_dt, temp_f, humidity_pct, pressure_hpa) -> None:
    """
    Insert one row into MariaDB/MySQL.
    Reads connection settings from environment variables set by systemd.
    """
    host = os.environ.get("WEATHER_DB_HOST")
    user = os.environ.get("WEATHER_DB_USER")
    password = os.environ.get("WEATHER_DB_PASS")
    db = os.environ.get("WEATHER_DB_NAME", "weather")
    port = int(os.environ.get("WEATHER_DB_PORT", "3306"))

    # If DB isn't configured, do nothing (CSV logging can still work).
    if not host or not user or not password:
        return

    conn = pymysql.connect(
        host=host,
        user=user,
        password=password,
        database=db,
        port=port,
        autocommit=True,
        connect_timeout=5,
        read_timeout=5,
        write_timeout=5,
        # No SSL requested (LAN-only). Do NOT pass ssl=...
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO readings (ts_utc, temp_f, humidity_pct, pressure_hpa)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    ts_utc_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    float(temp_f),
                    float(humidity_pct),
                    float(pressure_hpa),
                ),
            )
    finally:
        conn.close()


def main() -> None:
    i2c = board.I2C()
    bme = adafruit_bme280.Adafruit_BME280_I2C(i2c, address=I2C_ADDRESS)

    if not OUTFILE.exists():
        OUTFILE.write_text("ts_utc,temp_f,humidity_pct,pressure_hpa\n", encoding="utf-8")

    print(f"Logging to {OUTFILE}")
    print("Aligned to UTC 10-minute boundaries (00,10,20,30,40,50).")

    # Align to the next boundary
    time.sleep(seconds_until_next_boundary(INTERVAL_SECONDS))

    while True:
        ts_dt = utc_now()
        ts = utc_iso_z(ts_dt)

        temp_f = c_to_f(bme.temperature)
        humidity = bme.humidity
        pressure = bme.pressure

        # write to db in NUC
        insert_reading_mysql(ts_dt, temp_f, humidity, pressure)

        line = f"{ts},{temp_f:.2f},{humidity:.2f},{pressure:.2f}\n"
        with OUTFILE.open("a", encoding="utf-8") as f:
            f.write(line)
            f.flush()

        print(f"{ts}  T={temp_f:.2f}F  H={humidity:.2f}%  P={pressure:.2f}hPa")

        # Sleep until the next boundary (prevents drift)
        time.sleep(seconds_until_next_boundary(INTERVAL_SECONDS))


if __name__ == "__main__":
    main()
