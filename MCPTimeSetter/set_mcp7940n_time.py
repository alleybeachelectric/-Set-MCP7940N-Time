#!/usr/bin/env python3

# I am using an arduino with this library - https://github.com/Zanduino/MCP7940/tree/master

import datetime
import time
import serial  # pip install pyserial

# === CONFIGURE THIS ===
SERIAL_PORT = "/dev/tty.usbmodem2101"  # <-- change this to your Arduino's port - "ls /dev | grep usb"
BAUD_RATE = 9600
USE_12_HOUR_MODE = False  # False = 24-hour (ab = "00"), True = 12-hour (ab = "1x")


def get_rtc_time():
    """Request one RTC reading from the Arduino and return it as a string."""
    with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
        time.sleep(2)
        ser.reset_input_buffer()
        ser.reset_output_buffer()

        # Send the request
        ser.write(b"R\n")

        # Arduino prints exactly one line after 'R'
        line = ser.read_until(b"\n").decode(errors="ignore").strip()
        return line


def mcp_weekday(dt: datetime.datetime) -> int:
    """
    MCP7940N weekday: 1 = Sunday ... 7 = Saturday
    Python isoweekday(): 1 = Monday ... 7 = Sunday
    """
    iso = dt.isoweekday()  # Mon=1..Sun=7
    return (iso % 7) + 1   # Sun->1, Mon->2, ... Sat->7


def build_time_command(dt: datetime.datetime, use_12h: bool = False) -> str:
    """
    Build the string in the exact format expected by Arduino:
      Thh:mm:ss ab mm/dd/yr w
    where:
      - 'T' is literal
      - hh, mm, ss are two-digit
      - a = 1 if 12-hr mode, 0 if 24-hr
      - b = 1 if PM in 12-hr mode, 0 otherwise
      - mm/dd/yr: month/day/year (2-digit year)
      - w = weekday 1–7 (1=Sun)
    Total length must be 23 chars.
    """
    if use_12h:
        a = 1
        hour_24 = dt.hour
        pm = 1 if hour_24 >= 12 else 0
        b = pm
        # Convert to 12-hour display for hh
        hour_12 = hour_24 % 12
        if hour_12 == 0:
            hour_12 = 12
        hh = hour_12
    else:
        a = 0
        b = 0
        hh = dt.hour

    mm = dt.minute
    ss = dt.second
    month = dt.month
    day = dt.day
    year = dt.year % 100  # two-digit year
    w = mcp_weekday(dt)

    cmd = f"T{hh:02d}:{mm:02d}:{ss:02d} {a}{b} {month:02d}/{day:02d}/{year:02d} {w}"
    # Sanity check: Arduino expects length 23
    if len(cmd) != 23:
        raise ValueError(f"Command length is {len(cmd)}, expected 23: '{cmd}'")
    return cmd


def main():
    # Get current time *after* script starts, to be as accurate as possible
    now = datetime.datetime.now()

    cmd = build_time_command(now, use_12h=USE_12_HOUR_MODE)
    print(f"Setting RTC to system time: {now}")
    print(f"Sending command to Arduino: '{cmd}'")

    # Open serial connection
    with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
        # Give Arduino time to reset after opening the port (common on Uno/Leonardo)
        time.sleep(2)

        # Flush any junk from Arduino
        ser.reset_input_buffer()
        ser.reset_output_buffer()

        # Send command with newline (Arduino uses readStringUntil('\n'))
        ser.write((cmd + "\n").encode("ascii"))

        # Optional: read back whatever the Arduino prints (echo, debug, etc.)
        time.sleep(0.5)
        while ser.in_waiting:
            line = ser.read_until(b"\n").decode(errors="ignore").rstrip()
            if line:
                print(f"[Arduino] {line}")

    print(f"RTC Time: {get_rtc_time()}")


if __name__ == "__main__":
    main()
