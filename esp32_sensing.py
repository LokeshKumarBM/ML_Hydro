"""ESP32 MicroPython ADC demonstration; raw readings only, no safety control.

Target: original ESP32 with ADC1 pins GPIO32, GPIO33 and GPIO34. Pin support
varies by board. These are examples, not a wiring plan for any sensor.
Configure suitable sensors and signal conditioning before applying voltage.
"""
from machine import ADC, Pin
import time

# Example ADC1 inputs. Check the pinout and voltage limits of your exact board.
GAS_PIN = 32
TEMPERATURE_PIN = 33
PRESSURE_PIN = 34
SAMPLE_INTERVAL_SECONDS = 2


def make_input(pin_number):
    sensor = ADC(Pin(pin_number))
    # ATTEN_11DB and read_u16 are available in current ESP32 MicroPython builds.
    # Attenuation does NOT make an input 5 V tolerant. Consult your board docs.
    sensor.atten(ADC.ATTN_11DB)
    return sensor


gas_sensor = make_input(GAS_PIN)
temperature_sensor = make_input(TEMPERATURE_PIN)
pressure_sensor = make_input(PRESSURE_PIN)

print('Raw ADC demonstration: uncalibrated; no engineering units or alarms')
print('gas_raw,temperature_raw,pressure_raw')
while True:
    try:
        # read_u16 scales the ADC result to 0–65535; it is not a sensor unit.
        print('{},{},{}'.format(gas_sensor.read_u16(),
                                temperature_sensor.read_u16(),
                                pressure_sensor.read_u16()))
    except OSError as error:
        # A failed read is reported, not replaced with a fake safe value.
        print('READ ERROR:', error)
    time.sleep(SAMPLE_INTERVAL_SECONDS)
