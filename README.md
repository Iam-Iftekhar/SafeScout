import pypandoc

markdown = r"""# SafeScout

**An ESP32-S3-based indoor environmental monitoring prototype**

SafeScout is a small, stationary environmental-monitoring prototype designed to collect room-level sensor readings and provide local alerts. The current development phase focuses on sensor integration, reliable data acquisition, basic hazard indication, and safe power distribution. Mobile operation, wheels, and motor control are outside the scope of this phase.

> **Prototype disclaimer:** SafeScout is an educational/experimental project. It is not a certified smoke alarm, gas detector, medical device, or life-safety system. Do not rely on it as a replacement for certified alarms or appropriate emergency procedures.

## Project goals

- Read environmental and proximity-related sensor data.
- Detect motion and provide a basic audible alert.
- Display readings and diagnostic information during development.
- Establish a reliable ESP32-S3 hardware and software foundation.
- Keep the design modular so additional sensors and features can be added later.

## Current hardware

| Component | Purpose | Notes |
|---|---|---|
| ESP32-S3-WROOM-1 N16R8 development board | Main controller | Generic dual-USB-C development board |
| HC-SR501 PIR sensor | Motion detection | Check the output voltage of the specific module |
| MQ-2 sensor module | Smoke/combustible-gas response | Requires heater warm-up; readings are not calibrated ppm |
| HC-SR04 ultrasonic sensor | Distance measurement | ECHO is commonly a 5 V signal and must be level-shifted |
| DS18B20 temperature sensor | Temperature measurement | Confirm the exact sensor and package before wiring |
| Active buzzer | Audible indication | Use a transistor driver if its current exceeds a GPIO's safe capability |
| NPN transistor (e.g. 2N2222) | Buzzer switching | Verify the exact package pinout and current rating |
| Resistors | Pull-ups, pull-downs and voltage dividers | Values are listed below |
| Breadboard and jumper wires | Prototyping | Use secure connections and avoid loose power wiring |

## Planned GPIO assignment

These are the currently proposed assignments. Confirm that each pin is available on the exact development board and is not used by onboard circuitry before final wiring.

| Function | ESP32-S3 GPIO | Connection notes |
|---|---:|---|
| MQ-2 analog output (AO) | GPIO 1 (ADC) | Use a voltage divider if the module output can reach 5 V |
| PIR output | GPIO 4 | Verify module output voltage; level-shift if necessary |
| HC-SR04 TRIG | GPIO 5 | ESP32 output to sensor input |
| HC-SR04 ECHO | GPIO 6 | Use a voltage divider/level shifter |
| DS18B20 DATA | GPIO 7 | 4.7 kΩ pull-up to 3.3 V |
| MQ-2 digital output (DO) | GPIO 8 | Use a voltage divider if the module output can reach 5 V |
| Buzzer transistor control | GPIO 2 | Drive the transistor through a base resistor |

**Important:** ESP32-S3 GPIOs are **not 5 V tolerant**. Never connect a 5 V sensor output directly to an ESP32-S3 GPIO. Check the actual module's output level and use a suitable divider or logic-level shifter wherever required.

### Example 5 V-to-3.3 V divider

For a 5 V signal, one possible divider is:

- 10 kΩ between the sensor output and the ESP32 input node.
- 20 kΩ between the ESP32 input node and GND.

The ideal output is approximately 3.33 V when the input is 5 V:

`Vout = Vin × 20 kΩ / (10 kΩ + 20 kΩ)`

This is an example, not a substitute for checking the sensor output, input loading, and signal requirements.

## Resistors and small components

Suggested prototyping stock:

| Value / part | Suggested quantity | Typical use |
|---|---:|---|
| 1 kΩ, ¼ W | 10 | NPN transistor base resistor |
| 4.7 kΩ, ¼ W | 10 | DS18B20 data pull-up |
| 10 kΩ, ¼ W | 20 | Divider resistors and transistor base pull-down |
| 20 kΩ, ¼ W | 10 | Divider resistors |
| 220 Ω and 330 Ω, ¼ W | 10 each | LED current limiting |
| 100 nF ceramic capacitors | 10 | Local supply decoupling |
| 470 µF electrolytic capacitors | 2 | Supply bulk capacitance; observe polarity and voltage rating |
| 1N4007 diodes | 5 | General rectification / suitable inductive-load flyback use |
| 2N2222 NPN transistors | A few | Low-side switching for a suitable small load |

A flyback diode is needed for suitable inductive loads such as relay coils or magnetic loads. A typical piezoelectric buzzer may not require one; check the buzzer's construction and datasheet.

## Current bench power arrangement

The current test arrangement is:

- PC USB powers the ESP32-S3 development board.
- A rectangular 9 V battery feeds an LM7805 linear regulator.
- The LM7805 provides a nominal 5 V rail for the sensor circuit.
- The grounds of the USB-powered ESP32-S3 and the separate sensor supply are connected together.

The common ground provides a shared signal reference. **Do not connect the positive 5 V sensor rail to the ESP32 USB 5 V rail unless the power architecture has been deliberately designed to do so.**

### Power safety and limitations

- The rectangular 9 V battery and LM7805 arrangement is for temporary bench testing, not the recommended final power system.
- The MQ-2 heater can draw substantial current (often around 150–200 mA, depending on the module). A small rectangular 9 V battery is poorly suited to powering it for extended periods.
- An LM7805 dissipates excess input power as heat: `P = (Vin − Vout) × I`. At 9 V input, 5 V output and 200 mA load, this is approximately 0.8 W.
- Measure the regulator output under the actual connected load. Check regulator temperature and follow the specific regulator datasheet for required input/output capacitors and thermal limits.
- A suitably rated DC-DC buck converter is a better option for a future higher-voltage supply. Set and verify its output with a multimeter before connecting electronics.
- Keep the ESP32 powered by USB during early testing if that is the chosen arrangement. Connect grounds with power disconnected, then verify wiring before energizing the circuit.
- Never apply 9 V or 15 V directly to an ESP32 GPIO or 3.3 V rail.

## Software status and development notes

The firmware is intended to:

- Initialize each sensor and report initialization failures.
- Sample sensors at sensible intervals without blocking the main loop.
- Filter or smooth noisy readings where appropriate.
- Report raw readings and sensor status over the serial connection.
- Apply configurable thresholds for prototype alerts.
- Drive the buzzer through a transistor rather than directly from a GPIO when required by its load.
- Keep sensor faults distinguishable from valid readings.
- Optionally provide a local Wi-Fi dashboard in a later development stage.

The ESP32-S3 has previously been connected to the local Wi-Fi network during a MicroPython test. The current hardware plan and pin assignment are framework-independent, but the firmware framework and implementation should be documented in the repository once selected.

### MQ-2 measurement limitations

The MQ-2 is a broad-response gas/smoke sensor. Its raw analog value is not a calibrated concentration in ppm. Readings depend on warm-up, sensor condition, environment, supply voltage, and calibration. Do not label uncalibrated values as precise gas concentrations or use them as a certified alarm.

## Safety checklist before powering on

- [ ] Confirm the exact ESP32-S3 board pinout.
- [ ] Confirm the sensor module supply-voltage requirements.
- [ ] Measure every sensor output that will connect to an ESP32 GPIO.
- [ ] Add voltage dividers or level shifters to signals that may exceed 3.3 V.
- [ ] Confirm the DS18B20 wiring and 4.7 kΩ pull-up, if that is the sensor being used.
- [ ] Confirm the transistor's exact pinout from its datasheet.
- [ ] Check buzzer voltage and current ratings.
- [ ] Check polarity of the battery, capacitors, and regulator.
- [ ] Verify the 5 V rail with a multimeter before connecting sensors.
- [ ] Confirm common ground and keep positive rails separate.
- [ ] Inspect for shorts and loose wires before applying power.

## Repository structure

A suggested repository layout:

```text
SafeScout/
├── README.md
├── src/                 # Firmware source code
├── docs/                # Wiring diagrams, notes and test reports
├── hardware/            # Schematics, pin maps and component list
└── LICENSE
```

Update this structure to match the files actually committed to the repository.

## Roadmap

1. Verify the ESP32-S3 board and power rails.
2. Test each sensor independently.
3. Validate all GPIO voltage levels and signal connections.
4. Integrate sensor readings into one firmware application.
5. Add filtering, thresholds, diagnostics, and buzzer patterns.
6. Test stability over extended operation.
7. Add a local dashboard and improve the power design.
8. Document measured results, limitations, and future improvements.

## Contributing and project status

SafeScout is an evolving prototype. Hardware revisions, pin assignments, firmware framework, and tested features should be updated in this README as they are verified. Do not describe a feature as complete until it has been tested on the physical hardware.

## License

Add a license before accepting external contributions or defining reuse permissions. Until a license is added, the repository's reuse terms are not explicitly granted.
"""

output_path = "/mnt/data/README_SafeScout.md"
pypandoc.convert_text(markdown, "md", format="md", outputfile=output_path, extra_args=["--standalone"])
print(output_path)
