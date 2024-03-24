import dearpygui.dearpygui as dpg
from serial_connection import SerialConnection
from protocol import Protocol
import struct
from collections import deque
from datetime import datetime
from connection_menu import ConnectionMenu
from terminal import Terminal

import numpy as np


class MouseClient:
    """
    This class is responsible for creating the GUI and handling the user input.
    It uses the SerialConnection class to send and receive data from the serial port.
    """

    MOUSE_NAME = "TurboRodent"
    MAX_BUFFER_SIZE = 10000
    MAX_SENSOR_DISTANCE_MM = 150

    # Transformation matrices for the sensors
    T_ROBOT_SENSOR_LEFT = np.array([[0, -1, 37],
                                    [1, 0, 45],
                                    [0, 0, 1]])

    T_ROBOT_SENSOR_DIAG_LEFT = np.array([[np.cos(np.pi / 4), -np.sin(np.pi / 4), 55],
                                        [np.sin(np.pi / 4), np.cos(np.pi / 4), 37],
                                        [0, 0, 1]])

    T_ROBOT_SENSOR_FRONT = np.array([[1, 0, 75],
                                    [0, 1, 0],
                                    [0, 0, 1]])

    T_ROBOT_SENSOR_DIAG_RIGHT = np.array([[np.cos(np.pi / 4), np.sin(np.pi / 4), 55],
                                          [-np.sin(np.pi / 4), np.cos(np.pi / 4), -37],
                                          [0, 0, 1]])

    T_ROBOT_SENSOR_RIGHT = np.array([[0, 1, 37],
                                    [-1, 0, -45],
                                    [0, 0, 1]])

    # List of transformation matrices for the sensors
    T_ROBOT_SENSORS = [T_ROBOT_SENSOR_LEFT, T_ROBOT_SENSOR_DIAG_LEFT, T_ROBOT_SENSOR_FRONT, T_ROBOT_SENSOR_DIAG_RIGHT, T_ROBOT_SENSOR_RIGHT]

    WINDOW_SPLIT_MIDDLE = 800
    WINDOW_WIDTH = 1920
    WINDOW_HEIGHT = 1040

    def __init__(self):
        """
        Initializes the MouseClient class and creates the GUI.
        """

        self.receive_buffer = self.create_receive_buffer(SerialConnection.DATA_FORMAT)  # creates a dictionary of fixed size buffers for each variable

        # Create a buffer for odometry data
        self.odometry_data = {
            "position_x": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "position_y": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_left_x": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_left_y": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_diag_left_x": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_diag_left_y": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_front_x": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_front_y": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_diag_right_x": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_diag_right_y": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_right_x": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_right_y": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
        }

        self.time_series_data = {
            "timestamps": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_left": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_diag_left": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_front": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_diag_right": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
            "sensor_right": deque(maxlen=MouseClient.MAX_BUFFER_SIZE),
        }

        dpg.create_context()
        dpg.create_viewport(title=f"{MouseClient.MOUSE_NAME} Client", width=800, height=600)
        dpg.setup_dearpygui()

        with dpg.value_registry():
            dpg.add_bool_value(tag="connected", default_value=False)

        # setup connection menu
        self.connection_menu = ConnectionMenu(dimensions=(MouseClient.WINDOW_SPLIT_MIDDLE, None))
        self.connection_menu.connection.receive_callback = self.on_receive_data  # what to do when data is received
        self.connection_menu.connection.receive_ascii_callback = self.on_receive_ascii_data  # what to do when ascii data is received

        # setup terminal
        self.terminal = Terminal(connection=self.connection_menu.connection, dimensions=(MouseClient.WINDOW_SPLIT_MIDDLE, MouseClient.WINDOW_HEIGHT - 240), pos=(0, 200))
        self.show_visualizer()

        # to keep track of the number of lines in the terminal
        self.terminal_buffer_size = 0
        self.terminal_text = "Welcome to the terminal!\n"

    def create_receive_buffer(self, data_format):
        """
        Creates a receive buffer for the given data format. The buffer is a dictionary with keys for each entry in the
        data format.
        :param data_format: The format of the data to receive.
        :return: A dictionary with buffers for each entry in the data format.
        """

        # Create an example of the data format with all values set to 0
        example_values = struct.unpack(data_format, b'\x00' * struct.calcsize(data_format))

        # Get the names of the data entries
        keys = [SerialConnection.DATA_NAMES[i] for i, value in enumerate(example_values)]

        # Create a dictionary with buffers of specified size for each key that store the last n received values
        return {key: deque(maxlen=MouseClient.MAX_BUFFER_SIZE) for key in keys}

    def show_visualizer(self):
        """
        Creates the visualizer in the GUI.
        """
        with dpg.window(label="Visualizer", width=MouseClient.WINDOW_WIDTH - MouseClient.WINDOW_SPLIT_MIDDLE, height=MouseClient.WINDOW_HEIGHT, pos=(MouseClient.WINDOW_SPLIT_MIDDLE, 0)):
            # create a theme for the plot
            with dpg.theme(tag="plot_theme"):
                with dpg.theme_component(dpg.mvScatterSeries):
                    dpg.add_theme_color(dpg.mvPlotCol_Line, (255, 255, 255, 127), category=dpg.mvThemeCat_Plots)
                    dpg.add_theme_style(dpg.mvPlotStyleVar_MarkerSize, 2, category=dpg.mvThemeCat_Plots)

            # creates odometry plot
            with dpg.plot(label="odometry", height=700, width=-1, anti_aliased=True, equal_aspects=True):
                dpg.add_plot_axis(dpg.mvXAxis, label="Position X", tag="posx_axis")
                dpg.add_plot_axis(dpg.mvYAxis, label="Position Y", tag="posy_axis")

            dpg.set_axis_limits("posx_axis", -1000, 1000)
            dpg.set_axis_limits_auto("posx_axis")

            dpg.add_separator()

            # create time series plot for the sensor data
            with dpg.plot(label="Mouse Data", height=260, width=-1, anti_aliased=True, use_local_time=True, use_24hour_clock=True, use_ISO8601=True):
                dpg.add_plot_legend()

                dpg.add_plot_axis(dpg.mvXAxis, label="Time", tag="x_axis", time=True)
                dpg.add_plot_axis(dpg.mvYAxis, label="Value", tag="y_axis")

            with dpg.group(horizontal=True, height=30):
                dpg.add_button(label="clear", callback=self.clear_visualizer)

        for key in self.receive_buffer.keys():
            if "sensor" in key:
                dpg.add_line_series([], [], label=key, parent="y_axis", tag=f"series_{key}")  # add a line series to the time series plot
                scatter_series = dpg.add_scatter_series([], [], label=key, parent="posy_axis", tag=f"odometry_series_{key}")  # add a scatter series to the odometry plot
                dpg.bind_item_theme(scatter_series, "plot_theme")  # apply the theme to the scatter series
            if "position_y" in key:
                dpg.add_line_series([], [], label=key, parent="posy_axis", tag=f"odometry_series_{key}")  # add a line series to the odometry plot

    def clear_visualizer(self):
        # reset the receive buffer
        for key in self.odometry_data.keys():
            self.odometry_data[key].clear()

        # reset the plotted data
        self.update_plot_data(None)

    def update_plot_data(self, data):
        """
        Updates the data in the visualizer.
        """

        # update the time series plot
        if data is not None:
            pos_x = data[SerialConnection.DATA_NAMES_ENUM.position_x.value - 1]  # get the x position
            pos_y = data[SerialConnection.DATA_NAMES_ENUM.position_y.value - 1]  # get the y position
            angle_theta = data[SerialConnection.DATA_NAMES_ENUM.angle_theta.value - 1]  # get the angle

            self.odometry_data["position_x"].append(pos_x)  # append the x position to the buffer
            self.odometry_data["position_y"].append(pos_y)  # append the y position to the buffer

            # create the transformation matrix for the robot
            t_world_robot = np.array([[np.cos(angle_theta), -np.sin(angle_theta), pos_x],
                                      [np.sin(angle_theta), np.cos(angle_theta), pos_y],
                                      [0, 0, 1]])

            # update the sensor data
            for i, T_ROBOT_SENSOR in enumerate(MouseClient.T_ROBOT_SENSORS):

                distance = data[i + 3]  # get the distance measured by the sensor

                # if the distance is greater than the maximum sensor distance, skip since its ambiguous
                if distance >= MouseClient.MAX_SENSOR_DISTANCE_MM:
                    continue

                # create the distance vector in the sensor frame
                distance_vector_sensor = np.array([[distance],
                                                   [0],
                                                   [1]])

                # transform the distance vector to the world frame
                distance_vector_world = t_world_robot @ T_ROBOT_SENSOR @ distance_vector_sensor

                # get the x and y position of the distance vector
                x, y, _ = distance_vector_world.flatten()

                self.odometry_data[f"{SerialConnection.DATA_NAMES[i + 3]}_x"].append(x)  # append the x position to the buffer
                self.odometry_data[f"{SerialConnection.DATA_NAMES[i + 3]}_y"].append(y)  # append the y position to the buffer

        # update the odometry plot
        dpg.set_value("odometry_series_position_y", [list(self.odometry_data["position_x"]), list(self.odometry_data["position_y"])])

        dpg.set_value("odometry_series_sensor_left", [list(self.odometry_data["sensor_left_x"]), list(self.odometry_data["sensor_left_y"])])
        dpg.set_value("odometry_series_sensor_diag_left", [list(self.odometry_data["sensor_diag_left_x"]), list(self.odometry_data["sensor_diag_left_y"])])
        dpg.set_value("odometry_series_sensor_front", [list(self.odometry_data["sensor_front_x"]), list(self.odometry_data["sensor_front_y"])])
        dpg.set_value("odometry_series_sensor_diag_right", [list(self.odometry_data["sensor_diag_right_x"]), list(self.odometry_data["sensor_diag_right_y"])])
        dpg.set_value("odometry_series_sensor_right", [list(self.odometry_data["sensor_right_x"]), list(self.odometry_data["sensor_right_y"])])

        # # update the time series plot
        # for key, data_points in self.receive_buffer.items():
        #     if "sensor" in key:
        #         timestamps = list(data_points)
        #         timestamps = [datetime.timestamp(timestamp) for timestamp, _ in timestamps]
        #         values = list(data_points)
        #         values = [value for _, value in values]
        #         dpg.set_value(f"series_{key}", [timestamps, values])

    def on_receive_data(self, data):
        """
        Callback for when data is received from the serial port.
        """

        # Add the received data to the receive buffer
        for key, value in zip(self.receive_buffer.keys(), data):
            # append the received data to the buffer along with the current time
            if "sensor" in key:
                self.receive_buffer[key].append((datetime.now(), value))

        self.update_plot_data(data)

    def on_receive_ascii_data(self, data):
        """
        Callback for when ascii data is received from the serial port.
        """

        if data == '\x7e':
            # if the received data is a DELETE clear the terminal
            self.clear_terminal()
            print("Mouse reset detected, clearing terminal")
            return

        if data == '\x7f':
            # if the received data is an ESCAPE clear the visualizer
            self.clear_visualizer()
            print("Mouse reset detected, clearing visualizer")
            return

        dpg.add_text(data, parent="terminal_output_window")  # add the received data to the terminal
        # scroll the terminal to the bottom
        dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def on_send_hex_command(self, command):
        """
        Sends the command to the serial port and displays it in the terminal.
        """
        try:
            # construct bytes from the command
            command_bytes = Protocol.interpret_hex_command(command)

            # send the bytes to the serial port
            self.connection.send_command(command_bytes)

            # echo the sent bytes to the terminal
            hex_str = " ".join([f'0x{byte.hex()}' for byte in command_bytes])
            dpg.add_text(f">> {hex_str}", color=(99, 99, 99, 255), parent="terminal_output_window")
        except ValueError as e:
            # if the command is not valid, display an error message
            dpg.add_text(f"Failed to send command: {e}", parent="terminal_output_window", color=(255, 0, 0, 255))
            print(f"Failed to send command: {e}")

        # scroll the terminal to the bottom
        dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def run(self):
        """
        Runs the GUI.
        """
        dpg.show_viewport()
        dpg.maximize_viewport()
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        dpg.destroy_context()


if __name__ == '__main__':
    mc = MouseClient()
    mc.run()
