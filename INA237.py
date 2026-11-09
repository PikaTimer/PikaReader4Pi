import smbus2
import time

# --- CONFIGURATION ---
I2C_BUS = 1
DEVICE_ADDR = 0x40  # Replace with your specific INA237 I2C address
R_SHUNT = 0.015  # 0.015 Ohms (15 mOhms)

# --- INA237 REGISTER MAP ---
REG_CONFIG = 0x00
REG_ADC_CONFIG = 0x01
REG_VSHUNT = 0x04
REG_VBUS = 0x05
REG_DIAG_ALERT = 0x0B


def read_word_ina237(bus, addr, reg):
    """Reads a 16-bit register from INA237 and fixes MSB/LSB ordering."""
    # INA237 sends MSB first, but standard SMBus read_word_data expects LSB first.
    raw = bus.read_word_data(addr, reg)
    swapped = ((raw & 0xFF) << 8) | ((raw >> 8) & 0xFF)
    return swapped


def twos_complement(val, bits=16):
    """Converts raw unsigned binary to signed integer."""
    if (val & (1 << (bits - 1))) != 0:
        val = val - (1 << bits)
    return val


def init_ina237(bus, addr):
    """Initializes the INA237 with default continuous measurements."""
    # Set ADCRANGE = 0 (±163.84 mV full scale) for a 5uV LSB step size.
    # Default config is typically sufficient, but writing ensures clean state.
    # 0x0000 clears reset loops and fixes standard operating ranges.
    bus.write_word_data(addr, REG_CONFIG, 0x0000)
    time.sleep(0.01)


def main():
    bus = smbus2.SMBus(I2C_BUS)
    init_ina237(bus, DEVICE_ADDR)

    print("Reading INA237 data... Press Ctrl+C to stop.\n")

    try:
        while True:
            # 1. Read Bus Voltage (VBUS)
            raw_vbus = read_word_ina237(bus, DEVICE_ADDR, REG_VBUS)
            # VBUS is a signed 16-bit value (though typically positive)
            vbus_signed = twos_complement(raw_vbus, 16)
            bus_voltage = vbus_signed * 0.003125  # 3.125 mV per LSB

            # 2. Read Shunt Voltage (VSHUNT)
            raw_vshunt = read_word_ina237(bus, DEVICE_ADDR, REG_VSHUNT)
            vshunt_signed = twos_complement(raw_vshunt, 16)
            # 5 uV per LSB when ADCRANGE = 0
            shunt_voltage = vshunt_signed * 0.000005

            # 3. Calculate Current (Ohm's Law)
            # This step naturally outputs a negative value if your current flows backwards.
            current = shunt_voltage / R_SHUNT

            # 4. Calculate Power
            power = abs(current * bus_voltage)

            # Print output formatted to scale
            print(f"Bus Voltage:   {bus_voltage:8.3f} V")
            print(f"Shunt Voltage: {shunt_voltage * 1000:8.4f} mV")
            print(f"Current:       {current:8.4f} A")
            print(f"Calculated PW: {power:8.4f} W")
            print("-" * 30)

            time.sleep(1)

    except KeyboardInterrupt:
        print("\nMeasurement stopped.")
    finally:
        bus.close()


if __name__ == "__main__":
    main()