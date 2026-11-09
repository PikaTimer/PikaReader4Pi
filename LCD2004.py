#!/usr/bin/env python3

# Copyright ???
#
# This code is from the LCD module vendor
# Retrieved in 2026 from http://wiki.sunfounder.cc/index.php?title=I2C_LCD2004
#
# The create_char() method was added by John Garner
# based on reading the datasheet and inspired by / borrowed from the adafruit character lcd module
# at https://docs.circuitpython.org/projects/charlcd/en/latest/_modules/adafruit_character_lcd/character_lcd.html#Character_LCD.create_char
#
# Speed-ups (batched I2C writes, no per-nibble sleeps), set_cursor(), write_chars(),
# write_runs() and resync() were added by John Garner.
#
# How the timing works: the LCD's HD44780 controller sits behind a PCF8574 I2C
# port expander, and each 4-bit nibble takes two expander writes (enable high,
# then enable low). The HD44780 only needs a >= 450 ns enable pulse and ~37 us
# to execute most commands. At the Pi's default 100 kHz I2C clock, each byte
# already takes ~90 us on the wire, so no extra sleeps are needed. The exceptions
# are clear and home, which take ~1.5 ms.
#
# Only one thread may use this module at a time (see Display.py).

import time
import smbus2 as smbus

BUS = smbus.SMBus(1)
LCD_ADDR = 0x27
BLEN = 1

COLS = 20
ROWS = 4
ROW_OFFSETS = [0x00, 0x40, 0x14, 0x54]

# PCF8574 pins on the backpack: P0 = RS, P1 = RW, P2 = EN, P3 = backlight, P4-P7 = D4-D7
_RS = 0x01
_EN = 0x04
_BL = 0x08

# Extra idle bytes sent after each character. Leave at 0 for the default 100 kHz
# I2C clock. If i2c_arm_baudrate has been raised to 400 kHz, set this to 1 so the
# controller still gets > 37 us between characters.
PAD_BYTES = 0

CLEAR_DELAY = 0.002  # clear (0x01) and home (0x02) need ~1.52 ms


def _backlight():
    return _BL if BLEN == 1 else 0


def _nibble(bits, rs):
    """The two expander bytes that clock one nibble (in the upper 4 bits) into the controller."""
    buf = (bits & 0xF0) | rs | _backlight()
    return [buf | _EN, buf]


def _byte(value, rs):
    stream = _nibble(value, rs) + _nibble(value << 4, rs)
    if rs and PAD_BYTES:
        stream += [stream[-1]] * PAD_BYTES
    return stream


def _char_code(ch):
    code = ord(ch)
    return code if code <= 0xFF else 0x3F  # '?' for anything the LCD can't show


def _clamp(x, y):
    return min(max(x, 0), COLS - 1), min(max(y, 0), ROWS - 1)


def _cursor_bytes(x, y):
    x, y = _clamp(x, y)
    return _byte(0x80 + ROW_OFFSETS[y] + x, 0)


def _text_bytes(text):
    stream = []
    for ch in text:
        stream += _byte(_char_code(ch), _RS)
    return stream


def _send(stream):
    if stream:
        BUS.i2c_rdwr(smbus.i2c_msg.write(LCD_ADDR, stream))


def send_command(comm):
    _send(_byte(comm, 0))
    if comm & 0xFC == 0:  # clear / home
        time.sleep(CLEAR_DELAY)


def send_data(data):
    _send(_byte(data, _RS))


def resync():
    """Put the controller back into 4-bit mode from any state, without clearing the screen.

    This recovers from a nibble getting lost or duplicated (for example from
    electrical noise), which would otherwise garble everything sent afterwards.
    """
    for bits, delay in ((0x30, 0.005), (0x30, 0.001), (0x30, 0.001), (0x20, 0.001)):
        _send(_nibble(bits, 0))
        time.sleep(delay)
    send_command(0x28)  # 4-bit interface, 2 lines, 5x8 font
    send_command(0x0C)  # display on, cursor off, blink off
    send_command(0x06)  # entry mode: move right, no display shift


def init(addr, bl):
    """Initialise the LCD. Returns False if it did not respond."""
    global LCD_ADDR
    global BLEN
    LCD_ADDR = addr
    BLEN = bl
    try:
        resync()
        send_command(0x01)
        BUS.write_byte(LCD_ADDR, _backlight())
    except OSError:
        return False
    return True


def clear():
    send_command(0x01)


def set_cursor(x, y):
    _send(_cursor_bytes(x, y))


def write_chars(text):
    """Write text at the current cursor position."""
    _send(_text_bytes(text))


def write(x, y, text):
    """Write text at column x, row y in one I2C transaction. Text past column 19 is dropped."""
    x, y = _clamp(x, y)
    _send(_cursor_bytes(x, y) + _text_bytes(str(text)[:COLS - x]))


def write_runs(runs):
    """Write several (x, y, text) runs in one I2C transaction."""
    stream = []
    for x, y, text in runs:
        x, y = _clamp(x, y)
        stream += _cursor_bytes(x, y) + _text_bytes(str(text)[:COLS - x])
    _send(stream)


def create_char(location: int, pattern):
    location &= 0x7
    stream = _byte(0x40 | (location << 3), 0)
    for i in range(8):
        stream += _byte(pattern[i], _RS)
    _send(stream)


if __name__ == '__main__':
    init(0x27, 1)
    write(0, 0, "Hello, World!")
    write(0, 1, "I2C 2004 LCD")
    write(0, 2, "Line 3")
    write(0, 3, "Line 4")
