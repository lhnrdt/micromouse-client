import dearpygui.dearpygui as dpg
from serial_connection import SerialConnection
from protocol import Protocol
import struct
from collections import deque
from datetime import datetime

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

        self.connection = SerialConnection()
        self.available_ports = SerialConnection.get_available_ports()

        self.connection.set_port(self.available_ports[0].device)
        self.connection.set_baud_rate(57600)
        self.connection.receive_callback = self.on_receive_data  # what to do when data is received
        self.connection.receive_ascii_callback = self.on_receive_ascii_data  # what to do when ascii data is received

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
        dpg.create_viewport(title='Terminal', width=800, height=600)
        dpg.setup_dearpygui()

        with dpg.value_registry():
            dpg.add_bool_value(tag="connected", default_value=False)

        self.show_connection_menu()
        self.show_terminal()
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

    def show_connection_menu(self):
        """
        Creates the connection menu in the GUI.
        """

        with dpg.window(label="Connection", width=MouseClient.WINDOW_SPLIT_MIDDLE, pos=(0, 0)):

            dpg.add_text("To edit settings you must be disconnected.")

            with dpg.group(horizontal=False):
                dpg.add_combo(
                    [port.device for port in self.available_ports],
                    label="port",
                    default_value=self.available_ports[0].device,
                    callback=lambda sender: self.connection.set_port(dpg.get_value(sender)),
                    tag="port_combo"
                )
                dpg.add_input_int(
                    label="Baudrate",
                    step=100,
                    default_value=self.connection.get_baud_rate(),
                    callback=lambda sender: self.connection.set_baud_rate(dpg.get_value(sender)),
                    tag="baudrate_input",
                )

                dpg.add_combo(
                    label="Data Bits",
                    items=["5", "6", "7", "8"],
                    default_value="8",
                    callback=lambda sender: self.connection.set_bytesize(int(dpg.get_value(sender))),
                    tag="databits_combo",

                )

                dpg.add_combo(
                    label="Stop Bits",
                    items=["1", "1.5", "2"],
                    default_value="1",
                    callback=lambda sender: self.connection.set_stopbits(float(dpg.get_value(sender))),
                    tag="stopbits_combo",
                )

                dpg.add_combo(
                    label="Parity",
                    items=["None", "Even", "Odd", "Mark", "Space"],
                    default_value="None",
                    callback=lambda sender: self.connection.set_parity(dpg.get_value(sender)),
                    tag="parity_combo",
                )

                dpg.add_button(label="Connect", callback=self.connection.open_connection, tag="connect_button")
                dpg.add_button(label="Disconnect", callback=self.on_disconnect, tag="disconnect_button")

            with dpg.group(horizontal=True):
                dpg.add_text("Connection Status:")
                dpg.add_text("Disconnected", tag="connection_status", color=(255, 0, 0, 255))

    def on_disconnect(self):
        """
        Callback for when the disconnect button is pressed.
        """
        self.connection.close_connection()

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

    def show_terminal(self):
        """
        Creates the terminal in the GUI.
        """

        # create a theme for the terminal
        with dpg.theme(tag="terminal_theme"):
            with dpg.theme_component(dpg.mvAll):
                # remove spacing between widgets
                dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 0, 0, category=dpg.mvThemeCat_Core)
                dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 0, 0, category=dpg.mvThemeCat_Core)

        # Create the main window with enough height to fit both child windows
        with dpg.window(label="Terminal", pos=(0, 240), width=MouseClient.WINDOW_SPLIT_MIDDLE, height=MouseClient.WINDOW_HEIGHT - 240):

            with dpg.group(horizontal=True):
                dpg.add_input_text(
                    hint="Enter command",
                    tag="console_input_text",
                    on_enter=True,
                    callback=lambda sender: self.on_send_command(dpg.get_value(sender))
                )
                dpg.add_button(label="Send", callback=lambda: self.on_send_command(dpg.get_value("console_input_text")), tag="send_button")

            with dpg.group(horizontal=True):
                dpg.add_input_text(
                    hint="Enter HEX command",
                    tag="console_input_hex_text",
                    on_enter=True,
                    callback=lambda sender: self.on_send_hex_command(dpg.get_value(sender))
                )
                dpg.add_button(label="Send", callback=lambda: self.on_send_hex_command(dpg.get_value("console_input_hex_text")), tag="send_button_hex")

            with dpg.group(horizontal=True):
                dpg.add_button(label="clear", callback=self.clear_terminal)

            dpg.add_separator()

            with dpg.child_window(tag="terminal_output_window"):
                dpg.add_text("Welcome to the terminal!", tag="terminal_output")
            dpg.bind_item_theme("terminal_output_window", "terminal_theme")

    def clear_terminal(self):
        dpg.delete_item("terminal_output_window", children_only=True)

    def on_send_command(self, command):
        """
        Sends the command to the serial port and displays it in the terminal.
        """

        # Echo the command to the terminal
        with dpg.group(parent="terminal_output_window", horizontal=True):
            dpg.add_text(">>")
            dpg.add_text(command)

        # try to interpret the command and send it
        try:
            if command != "help":
                # construct bytes from the command
                command_bytes: list[bytes] = Protocol.interpret_command(command)

                # send the bytes to the serial port
                self.connection.send_data(command_bytes)

                # echo the sent bytes to the terminal
                hex_str = " ".join([f'0x{byte.hex()}' for byte in command_bytes])
                dpg.add_text(f">> {hex_str}", color=(99, 99, 99, 255), parent="terminal_output_window")
            else:

                # if the command is "help", display the available commands
                dpg.add_text("Commands:", parent="terminal_output_window")
                for command in Protocol.COMMANDS:
                    dpg.add_text(command, parent="terminal_output_window")

                # display the available payloads
                dpg.add_text("Payloads:", parent="terminal_output_window")
                for payload in Protocol.PAYLOADS:
                    dpg.add_text(payload, parent="terminal_output_window")

        except KeyError:
            print("Failed to interpret command")
            dpg.add_text(f"Failed to interpret command: {command}", parent="terminal_output_window", color=(255, 0, 0, 255))
        except ValueError as e:
            dpg.add_text(f"Failed to send command: {e}", parent="terminal_output_window", color=(255, 0, 0, 255))
            print(f"Failed to send command: {e}")
        dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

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

        # with dpg.group(parent="terminal_output_window", horizontal=True):
        #     dpg.add_text(f"[{MouseClient.MOUSE_NAME} (Data)]:", color=(0, 255, 0, 255))  # add the mouse name to the terminal

        #     # add the received data to the terminal
        #     for variable in data:
        #         dpg.add_text(str(variable))
        #         self.terminal_buffer_size += 1

        # if the terminal buffer size is greater than 1000, clear the terminal
        # if self.terminal_buffer_size > 1000:
        #     dpg.delete_item("terminal_output_window", children_only=True)
        #     self.terminal_buffer_size = 0

        # # scroll the terminal to the bottom
        # dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def on_receive_ascii_data(self, data):
        """
        Callback for when ascii data is received from the serial port.
        """

        if data == '\x7F':
            # if the received data is a DELETE clear the terminal
            self.clear_terminal()
            print("Mouse reset detected, clearing terminal")
            return
        
        if data == '\x8B':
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
            self.connection.send_data(command_bytes)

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
