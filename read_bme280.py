#!/usr/bin/env python3

import board
import adafruit_bme280.basic as adafruit_bme280

def main():
    # Initialize I2C
    i2c = board.I2C()

    # Create BME280 sensor object
    bme = adafruit_bme280.Adafruit_BME280_I2C(i2c, address=0x77)

    # Read values
    temp_c = bme.temperature
    humidity = bme.humidity
    pressure = bme.pressure

    # Canversions
    temp_f = (9/5)*temp_c + 32

    # Print results
    print(f"Temperature (C): {temp_c:.1f}")
    print(f"Temperature (F): {temp_f:.1f}")
    print(f"Humidity (%):    {humidity:.1f}")
    print(f"Pressure (hPa):  {pressure:.1f}")

if __name__ == "__main__":
    main()
