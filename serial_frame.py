
from enum import Enum
import struct


class SerialFrame():

    FRAME_MARKER = 0x03
    VIS_FRAME_MARKER = 0x4C
    ASCII_FRAME_MARKER = 0xF4

    DATA_FORMATS = {
        'position_x': 'f',
        'position_y': 'f',
        'angle_theta': 'f',
        'motor_left_rpm': 'f',
        'motor_right_rpm': 'f',
        'motor_left_set_rpm': 'f',
        'motor_right_set_rpm': 'f',
        'sensor_left': 'B',
        'sensor_diag_left': 'B',
        'sensor_front': 'B',
        'sensor_diag_right': 'B',
        'sensor_right': 'B',
    }

    FRAME_STRUCTURE = '<' + ''.join(DATA_FORMATS.values())
    DATA_NAMES = list(DATA_FORMATS.keys())
    DATA_NAMES_ENUM = Enum('DataNames', " ".join(DATA_NAMES))

    FRAME_SIZE = struct.calcsize(FRAME_STRUCTURE) + 2  # Including start and end bytes
