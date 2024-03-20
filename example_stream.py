import serial
import time
import random
import struct

START_OF_FRAME = 0x03
END_OF_FRAME = ~START_OF_FRAME & 0xFF

ERROR_RATE = 0.01

integer = 0
float_val = 0
integer2 = 0
# send frame every 40ms to BLE port using pyserial


def send_frame():
    ser = serial.Serial('COM7', 9600)
    try:
        while True and ser.is_open:
            frame = generate_packet()
            # with a low chance only send a partial frame
            error = random.random() < ERROR_RATE
            frame_to_send = frame[random.randint(0, 3):random.randint(0, 3)] if error else frame
            ser.write(frame_to_send)
            print("TX: ", frame_to_send)
            time.sleep(0.04)
    except KeyboardInterrupt:
        ser.close()


def generate_packet():

    global integer, float_val, integer2

    integer += random.randint(-3, 3)
    if integer < 0:
        integer = 0
    float_val += random.uniform(-0.3, 0.3)
    integer2 += random.randint(-3, 3)

    # build the packet with start of frame, integer, float and end of frame
    return bytearray([
        START_OF_FRAME,
        *integer.to_bytes(2, 'big'),
        *bytearray(struct.pack('>f', float_val)),
        *integer2.to_bytes(2, 'big', signed=True),
        END_OF_FRAME
    ])


if __name__ == "__main__":
    send_frame()
