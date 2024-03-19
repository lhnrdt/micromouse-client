import serial
import struct

# Serial port configuration
SERIAL_PORT = 'COM12'
BAUD_RATE = 9600

# Frame structure
START_OF_FRAME = 0x03
FRAME_SIZE = 8  # Including start and end bytes
DATA_FORMAT = '>Hf'  # Little-endian unsigned short and float
DATA_SIZE = struct.calcsize(DATA_FORMAT)

# Open serial port
ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)


def read_frame(ser: serial.Serial):
    # Attempt to synchronize and read a valid frame
    while True:
        # Read the start of frame byte
        start_byte = ser.read(1)
        if not start_byte:
            return None  # Timeout or other error

        if start_byte[0] == START_OF_FRAME:
            # Attempt to read the rest of the frame
            frame = ser.read(FRAME_SIZE - 1)
            if len(frame) != FRAME_SIZE - 1:
                continue  # Not enough bytes for a full frame, try to resynchronize

            data = frame[:-1]  # Extract data bytes
            end_byte = frame[-1]

            # Validate end byte (one's complement of start byte)
            if end_byte == (~START_OF_FRAME & 0xFF):
                try:
                    return struct.unpack(DATA_FORMAT, data)
                except struct.error:
                    continue  # Failed to unpack, try to resynchronize
            else:
                # End byte does not match, discard this frame and resynchronize
                continue
        else:
            # Not the start byte, continue looking
            continue


while True:
    frame_data = read_frame(ser)
    if frame_data:
        integer, float_val = frame_data
        print(f"Integer: {integer}, Float: {float_val}")
    else:
        print("Failed to read a frame")
        # Handle timeout or error as needed
