import serial
import time
import random
import struct
from serial_frame import SerialFrame
import math as Math
import lorem

SEND_INTERVAL_MS = 40

ERROR_RATE = 0.01

MAX_TURN_RATE_DEG_PER_SEC = 2 * Math.pi
ESTIMATED_ANGLE_VARIANCE = 0.1

MAX_SENSOR_DISTANCE_MM = 255
MIN_SENSOR_DISTANCE_MM = 20
SENSOR_VARIANCE_MM = 5
MAX_SENSOR_CHANGE_MM_PER_SEC = 50

SPEED = 200  # mm/s

POS_X_MAX = 1080
POS_Y_MAX = 1080

position_x = 0
position_y = 0
angle_theta = 0

sensor_left = 0
sensor_diag_left = 0
sensor_front = 0
sensor_diag_right = 0
sensor_right = 0

# send frame every 40ms to BLE port using pyserial


def send_frame():
    ser = serial.Serial('COM11', 9600)
    try:
        while True and ser.is_open:
            frame = generate_packet()
            # with a low chance only send a partial frame
            error = random.random() < ERROR_RATE
            frame_to_send = frame[random.randint(0, 3):random.randint(0, 3)] if error else frame
            ser.write(frame_to_send)
            print("TX: ", frame_to_send.hex(sep=' ', bytes_per_sep=1))
            time.sleep(SEND_INTERVAL_MS / 1000.0)

            # with a very low chance send 5 rows of lorem ipsum
            if random.random() < 0.01:
                frame = generate_ascii_packet()
                ser.write(frame)
                print("TX: ", frame)
    except KeyboardInterrupt:
        ser.close()


def generate_packet():

    # create a frame with random values according to the specification
    global position_x, position_y, angle_theta, sensor_left, sensor_diag_left, sensor_front, sensor_diag_right, sensor_right
    angle_theta += random.uniform(-MAX_TURN_RATE_DEG_PER_SEC, MAX_TURN_RATE_DEG_PER_SEC) * (SEND_INTERVAL_MS / 1000.0)

    position_x += SPEED * Math.cos(angle_theta) * (SEND_INTERVAL_MS / 1000.0)
    position_y += SPEED * Math.sin(angle_theta) * (SEND_INTERVAL_MS / 1000.0)

    position_x = position_x % POS_X_MAX
    position_y = position_y % POS_Y_MAX

    sensor_left += random.uniform(-MAX_SENSOR_CHANGE_MM_PER_SEC, MAX_SENSOR_CHANGE_MM_PER_SEC) * (SEND_INTERVAL_MS / 1000.0) + random.uniform(-SENSOR_VARIANCE_MM, SENSOR_VARIANCE_MM)
    sensor_diag_left += random.uniform(-MAX_SENSOR_CHANGE_MM_PER_SEC, MAX_SENSOR_CHANGE_MM_PER_SEC) * (SEND_INTERVAL_MS / 1000.0) + random.uniform(-SENSOR_VARIANCE_MM, SENSOR_VARIANCE_MM)
    sensor_front += random.uniform(-MAX_SENSOR_CHANGE_MM_PER_SEC, MAX_SENSOR_CHANGE_MM_PER_SEC) * (SEND_INTERVAL_MS / 1000.0) + random.uniform(-SENSOR_VARIANCE_MM, SENSOR_VARIANCE_MM)
    sensor_diag_right += random.uniform(-MAX_SENSOR_CHANGE_MM_PER_SEC, MAX_SENSOR_CHANGE_MM_PER_SEC) * (SEND_INTERVAL_MS / 1000.0) + random.uniform(-SENSOR_VARIANCE_MM, SENSOR_VARIANCE_MM)
    sensor_right += random.uniform(-MAX_SENSOR_CHANGE_MM_PER_SEC, MAX_SENSOR_CHANGE_MM_PER_SEC) * (SEND_INTERVAL_MS / 1000.0) + random.uniform(-SENSOR_VARIANCE_MM, SENSOR_VARIANCE_MM)

    angle_theta = angle_theta % (Math.pi*2)
    direction = round(angle_theta / (Math.pi*2) * 4)
    estimated_angle = angle_theta + random.uniform(-ESTIMATED_ANGLE_VARIANCE, ESTIMATED_ANGLE_VARIANCE)

    sensor_left = max(MIN_SENSOR_DISTANCE_MM, min(MAX_SENSOR_DISTANCE_MM, sensor_left))
    sensor_diag_left = max(MIN_SENSOR_DISTANCE_MM, min(MAX_SENSOR_DISTANCE_MM, sensor_diag_left))
    sensor_front = max(MIN_SENSOR_DISTANCE_MM, min(MAX_SENSOR_DISTANCE_MM, sensor_front))
    sensor_diag_right = max(MIN_SENSOR_DISTANCE_MM, min(MAX_SENSOR_DISTANCE_MM, sensor_diag_right))
    sensor_right = max(MIN_SENSOR_DISTANCE_MM, min(MAX_SENSOR_DISTANCE_MM, sensor_right))

    frame = struct.pack(
        SerialFrame.FRAME_STRUCTURE,
        position_x,
        position_y,
        angle_theta,
        int(sensor_left),
        int(sensor_diag_left),
        int(sensor_front),
        int(sensor_diag_right),
        int(sensor_right),
        int(direction),
        estimated_angle
    )

    # construct: start byte, type byte, frame, end byte
    return bytes([SerialFrame.FRAME_MARKER, SerialFrame.VIS_FRAME_MARKER]) + frame + bytes([~SerialFrame.FRAME_MARKER & 0xFF])


def generate_ascii_packet():
    # create a frame that contains a string with 7 rows of lorem ipsum
    string = ""
    for i in range(7):
        string += lorem.sentence()
        string += "\n"

    frame = string.encode('ascii')
    frame = struct.pack('<H', len(frame)) + frame
    return bytes([SerialFrame.FRAME_MARKER, SerialFrame.ASCII_FRAME_MARKER]) + frame + bytes([~SerialFrame.FRAME_MARKER & 0xFF])


if __name__ == "__main__":
    send_frame()
