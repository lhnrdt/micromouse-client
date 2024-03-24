import numpy as np


class Mouse:

    MAX_SENSOR_DISTANCE_MM = 150

    # Transformation matrices for the sensors
    TRANSFORM_MOUSE_SENSOR_LEFT = np.array([[0, -1, 37],
                                            [1, 0, 45],
                                            [0, 0, 1]])

    TRANSFORM_MOUSE_SENSOR_DIAG_LEFT = np.array([[np.cos(np.pi / 4), -np.sin(np.pi / 4), 55],
                                                 [np.sin(np.pi / 4), np.cos(np.pi / 4), 37],
                                                 [0, 0, 1]])

    TRANSFORM_MOUSE_SENSOR_FRONT = np.array([[1, 0, 75],
                                             [0, 1, 0],
                                             [0, 0, 1]])

    TRANSFORM_MOUSE_SENSOR_DIAG_RIGHT = np.array([[np.cos(np.pi / 4), np.sin(np.pi / 4), 55],
                                                  [-np.sin(np.pi / 4), np.cos(np.pi / 4), -37],
                                                  [0, 0, 1]])

    TRANSFORM_MOUSE_SENSOR_RIGHT = np.array([[0, 1, 37],
                                             [-1, 0, -45],
                                             [0, 0, 1]])

    # List of transformation matrices for the sensors
    TRANSFORM_MOUSE_SENSORS = [TRANSFORM_MOUSE_SENSOR_LEFT, TRANSFORM_MOUSE_SENSOR_DIAG_LEFT, TRANSFORM_MOUSE_SENSOR_FRONT, TRANSFORM_MOUSE_SENSOR_DIAG_RIGHT, TRANSFORM_MOUSE_SENSOR_RIGHT]
