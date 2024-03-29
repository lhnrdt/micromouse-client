import dearpygui.dearpygui as dpg
import struct
from collections import deque
import time
from connection_menu import ConnectionMenu
from terminal import Terminal
from visualizer import Visualizer
from serial_frame import SerialFrame
from timer import Timer


class MouseClient:
    """
    This class is responsible for creating the GUI and handling the user input.
    It uses the SerialConnection class to send and receive data from the serial port.
    """

    MOUSE_NAME = "TurboRodent"
    MAZE_CELL_SIZE = 180

    # define goal region rectangle
    GOAL_CELL_INDEX1 = (2, 2)
    GOAL_CELL_INDEX2 = (3, 3)

    WINDOW_SPLIT_MIDDLE = 800
    WINDOW_WIDTH = 1920
    WINDOW_HEIGHT = 1000

    MAX_BUFFER_SIZE = 5000

    def __init__(self):
        """
        Initializes the MouseClient class and creates the GUI.
        """

        self.receive_buffer = self.create_receive_buffer(SerialFrame.FRAME_STRUCTURE)  # creates a dictionary of fixed size buffers for each variable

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
        self.terminal = Terminal(connection=self.connection_menu.connection, dimensions=(MouseClient.WINDOW_SPLIT_MIDDLE, MouseClient.WINDOW_HEIGHT - 185), pos=(0, 185))

        # setup visualizer
        self.visualizer = Visualizer(receive_buffer=self.receive_buffer, dimensions=(MouseClient.WINDOW_WIDTH -
                                     MouseClient.WINDOW_SPLIT_MIDDLE - 120, MouseClient.WINDOW_HEIGHT), pos=(MouseClient.WINDOW_SPLIT_MIDDLE + 120, 0))

        self.timer = Timer(pos=(MouseClient.WINDOW_SPLIT_MIDDLE, 0))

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
        keys = [SerialFrame.DATA_NAMES[i] for i, value in enumerate(example_values)]

        # Create a dictionary with buffers of specified size for each key that store the last n received values
        return {key: deque(maxlen=MouseClient.MAX_BUFFER_SIZE) for key in keys}

    def on_receive_data(self, data):
        """
        Callback for when data is received from the serial port.
        """

        # Add the received data to the receive buffer
        for key, value in zip(self.receive_buffer.keys(), data):
            # append the received data to the buffer along with the current time
            if "sensor" in key:
                self.receive_buffer[key].append((time.time(), value))

            if "motor" in key:
                self.receive_buffer[key].append((time.time(), value))

        pos = (data[SerialFrame.DATA_NAMES_ENUM.position_x.value - 1] + MouseClient.MAZE_CELL_SIZE / 2,
               data[SerialFrame.DATA_NAMES_ENUM.position_y.value - 1] + MouseClient.MAZE_CELL_SIZE / 2)

        print(pos)
        # start the timer if not already running and position is outsite of start cell
        if not self.timer.running and self.outside_of_start(pos) and not self.in_goal(pos):
            self.timer.reset()
            self.timer.start()

        # stop the timer if the mouse reaches the goal region
            # goal region is defined by the two cells (2, 2) and (3, 3)
        if self.timer.running and self.in_goal(pos):
            self.timer.stop()

        self.visualizer.update_visualizer(data)

    def in_goal(self, pos):
        return (MouseClient.GOAL_CELL_INDEX1[0] * MouseClient.MAZE_CELL_SIZE < pos[0] < (MouseClient.GOAL_CELL_INDEX2[0] + 1) * MouseClient.MAZE_CELL_SIZE
                and MouseClient.GOAL_CELL_INDEX1[1] * MouseClient.MAZE_CELL_SIZE < pos[1] < (MouseClient.GOAL_CELL_INDEX2[1] + 1) * MouseClient.MAZE_CELL_SIZE)

    def outside_of_start(self, pos):
        return (pos[0] > 0.5 * MouseClient.MAZE_CELL_SIZE
                or pos[1] > 0.5 * MouseClient.MAZE_CELL_SIZE)

    def on_receive_ascii_data(self, data):
        """
        Callback for when ascii data is received from the serial port.
        """

        if data == '\x7e':
            # if the received data is a DELETE clear the terminal
            self.terminal.clear()
            print("Mouse reset detected, clearing terminal")
            return

        if data == '\x7f':
            # if the received data is an ESCAPE clear the visualizer
            self.visualizer.clear()
            print("Mouse reset detected, clearing visualizer")
            return

        color = (255, 0, 0, 255) if "error" in data.lower() else (255, 255, 255, 255)
        dpg.add_text(data, parent="terminal_output_window", color=color)  # add the received data to the terminal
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
            dpg.set_value("timer_label", f"Time:  {self.timer.time:.2f}")
            if self.timer.running:
                self.timer.increment()
        dpg.destroy_context()


if __name__ == '__main__':
    mc = MouseClient()
    mc.run()
