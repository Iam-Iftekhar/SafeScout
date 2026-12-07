
# ============================================================
# SAFESCOUT
# Stationary Environmental Monitoring System
# ESP32-S3-WROOM-1 N16R8
# MicroPython
#
# Firmware: Sensor Acquisition v1.0
# ============================================================

from machine import Pin, ADC, time_pulse_us
import machine
import time
import onewire
import ds18x20

# ============================================================
# 1. GPIO CONFIGURATION
# ============================================================

# PIR Motion Sensor
pir = Pin(4, Pin.IN)

# MQ-2 Analog Output
mq2_adc = ADC(Pin(1))
mq2_adc.atten(ADC.ATTN_11DB)

# MQ-2 Digital Output
mq2_digital = Pin(8, Pin.IN)

# HC-SR04 Ultrasonic Sensor
trig = Pin(5, Pin.OUT)
echo = Pin(6, Pin.IN)

trig.value(0)

# DS18B20 Temperature Sensor
ow = onewire.OneWire(Pin(7))
ds = ds18x20.DS18X20(ow)

# Buzzer Driver
buzzer = Pin(2, Pin.OUT)
buzzer.value(0)


# ============================================================
# 2. CONFIGURATION
# ============================================================

SAMPLE_INTERVAL = 1000       # milliseconds

MQ2_ADC_REFERENCE = 3.3      # approximate ADC reference
ADC_MAX = 4095

# MQ-2 voltage divider:
# 10k upper + 20k lower
DIVIDER_RATIO = 3.0 / 1.0

# DS18B20 conversion time
TEMP_CONVERSION_TIME = 750

# Ultrasonic timeout
ULTRASONIC_TIMEOUT = 30000   # microseconds


# ============================================================
# 3. BUZZER STARTUP TEST
# ============================================================

def buzzer_test():

    print("Testing buzzer...")

    buzzer.value(1)
    time.sleep_ms(150)

    buzzer.value(0)

    print("Buzzer test complete.")


# ============================================================
# 4. PIR MOTION DETECTION
# ============================================================

def read_motion():

    return pir.value()


# ============================================================
# 5. MQ-2 GAS SENSOR
# ============================================================

def read_mq2():

    raw = mq2_adc.read()

    # Approximate voltage at ESP32 ADC pin
    adc_voltage = (raw / ADC_MAX) * MQ2_ADC_REFERENCE

    # Estimate voltage before voltage divider
    sensor_voltage = adc_voltage * DIVIDER_RATIO

    digital_state = mq2_digital.value()

    return {
        "raw": raw,
        "adc_voltage": adc_voltage,
        "sensor_voltage": sensor_voltage,
        "digital": digital_state
    }


# ============================================================
# 6. HC-SR04 DISTANCE SENSOR
# ============================================================

def read_distance():

    trig.value(0)
    time.sleep_us(2)

    trig.value(1)
    time.sleep_us(10)

    trig.value(0)

    try:

        duration = time_pulse_us(
            echo,
            1,
            ULTRASONIC_TIMEOUT
        )

        if duration < 0:
            return None

        distance = (duration * 0.0343) / 2

        return round(distance, 2)

    except OSError:

        return None


# ============================================================
# 7. DS18B20 TEMPERATURE SENSOR
# ============================================================

def discover_temperature_sensor():

    try:

        devices = ds.scan()

        if len(devices) == 0:

            print("WARNING: DS18B20 not detected!")

            return None

        print("DS18B20 detected:", len(devices))

        return devices[0]

    except Exception as error:

        print("Temperature sensor error:", error)

        return None


def read_temperature(rom):

    if rom is None:
        return None

    try:

        temperature = ds.read_temp(rom)

        if temperature == 85.0:
            return None

        if temperature < -55 or temperature > 125:
            return None

        return round(temperature, 2)

    except Exception:

        return None


# ============================================================
# 8. INITIALIZATION
# ============================================================

print("\n")
print("==========================================")
print("          SAFESCOUT SYSTEM")
print("    ENVIRONMENTAL MONITORING v1.0")
print("==========================================")

print("Controller: ESP32-S3-WROOM-1 N16R8")
print("Firmware: MicroPython")

print("\nInitializing sensors...")

time.sleep_ms(2000)

buzzer_test()

temperature_rom = discover_temperature_sensor()

# Start first DS18B20 conversion
if temperature_rom is not None:

    ds.convert_temp()

temperature_ready_at = time.ticks_add(
    time.ticks_ms(),
    TEMP_CONVERSION_TIME
)

print("\nSensor initialization complete.")

print("Starting environmental monitoring...")
print("==========================================\n")

# Allow PIR startup stabilization.
# Readings are still collected, but motion events are
# not considered valid during this initial period.

pir_ready_at = time.ticks_add(
    time.ticks_ms(),
    30000
)

last_sample = time.ticks_ms()

previous_motion = None


# ============================================================
# 9. MAIN MONITORING LOOP
# ============================================================

while True:

    now = time.ticks_ms()

    if time.ticks_diff(now, last_sample) >= SAMPLE_INTERVAL:

        last_sample = now

        print("\n")
        print("------------------------------------------")
        print("SAFESCOUT ENVIRONMENT REPORT")
        print("------------------------------------------")

        # ------------------------------------
        # PIR MOTION
        # ------------------------------------

        motion = read_motion()

        if time.ticks_diff(now, pir_ready_at) < 0:

            motion_status = "WARMING UP"

        elif motion == 1:

            motion_status = "MOTION DETECTED"

        else:

            motion_status = "NO MOTION"

        print("[PIR] Motion:", motion_status)

        if previous_motion != motion:

            if motion == 1:
                print("EVENT: Motion state changed to HIGH")

            else:
                print("EVENT: Motion state changed to LOW")

            previous_motion = motion

        # ------------------------------------
        # MQ-2 GAS / SMOKE SENSOR
        # ------------------------------------

        mq = read_mq2()

        print("\n[MQ-2] Gas/Smoke Response")

        print("Analog raw:", mq["raw"])

        print(
            "ADC voltage: {:.3f} V".format(
                mq["adc_voltage"]
            )
        )

        print(
            "Estimated sensor voltage: {:.3f} V".format(
                mq["sensor_voltage"]
            )
        )

        print("Digital output:", mq["digital"])

        # ------------------------------------
        # HC-SR04 DISTANCE
        # ------------------------------------

        distance = read_distance()

        print("\n[HC-SR04] Distance")

        if distance is None:

            print("Distance: TIMEOUT / NO ECHO")

        else:

            print("Distance:", distance, "cm")

        # ------------------------------------
        # DS18B20 TEMPERATURE
        # ------------------------------------

        temperature = None

        if temperature_rom is not None:

            if time.ticks_diff(now, temperature_ready_at) >= 0:

                temperature = read_temperature(
                    temperature_rom
                )

                # Start next conversion immediately
                ds.convert_temp()

                temperature_ready_at = time.ticks_add(
                    time.ticks_ms(),
                    TEMP_CONVERSION_TIME
                )

        print("\n[DS18B20] Temperature")

        if temperature is None:

            print("Temperature: WAITING / SENSOR ERROR")

        else:

            print("Temperature:", temperature, "°C")

        # ------------------------------------
        # BUZZER STATUS
        # ------------------------------------

        print("\n[BUZZER] Driver")

        print(
            "Output:",
            "ON" if buzzer.value() else "OFF"
        )

        # ------------------------------------
        # SYSTEM STATUS
        # ------------------------------------

        print("\n[SYSTEM]")

        print("Controller: ESP32-S3")
        print("Monitoring: ACTIVE")

        print("------------------------------------------")

    # Small sleep prevents unnecessary CPU usage
    time.sleep_ms(10)
