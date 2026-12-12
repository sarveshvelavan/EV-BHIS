import serial
import pandas as pd
import time
import os

# --- CONFIGURATION ---
arduino_port = "COM9"  # <-- Make sure this is your Arduino's correct port
baud_rate = 9600
output_filename = "battery_data.xlsx"
headers = ["Timestamp", "Voltage (V)", "Current (A)"]

# --- SETUP EXCEL FILE ---
# This creates the Excel file with the correct headers if it doesn't exist
if not os.path.exists(output_filename):
    df = pd.DataFrame(columns=headers)
    df.to_excel(output_filename, index=False)
    print(f"Created new Excel file: {output_filename}")

print("Starting data logger. Press Ctrl+C to stop.")

# --- MAIN LOOP ---
try:
    # Establish connection to the Arduino
    ser = serial.Serial(arduino_port, baud_rate, timeout=1)
    time.sleep(2)  # Wait for the connection to establish

    while True:
        if ser.in_waiting > 0:
            # 1. Read the data from Arduino
            line = ser.readline().decode('utf-8').strip()

            # Split the comma-separated string into a list of values
            readings = line.split(',')

            # Check for 2 values from Arduino (Voltage, Current)
            if len(readings) == 2:
                try:
                    # Convert readings to numbers and get timestamp
                    voltage = float(readings[0])
                    current = float(readings[1])
                    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')

                    print(f"Timestamp: {timestamp}, Voltage: {voltage} V, Current: {current} A")

                    # 2. Save data locally to Excel file
                    # Load the existing data from the file
                    df = pd.read_excel(output_filename)
                    # Append the new data row
                    new_data = pd.DataFrame([[timestamp, voltage, current]], columns=headers)
                    df = pd.concat([df, new_data], ignore_index=True)
                    # Save the updated data back to the file
                    df.to_excel(output_filename, index=False)
                    print(f"Data saved to {output_filename}")
                    print("-" * 20)

                except ValueError:
                    print(f"Warning: Could not convert data to numbers. Skipping line: '{line}'")
            else:
                if line:  # Only print warning if the line is not empty
                    print(f"Warning: Received incomplete data: '{line}'")

except serial.SerialException as e:
    print(f"Error: Could not open port {arduino_port}. Is the Arduino connected? Error: {e}")
except KeyboardInterrupt:
    print("\nProgram stopped by user.")
finally:
    # Make sure the serial port is closed when the script ends
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("Serial port closed.")