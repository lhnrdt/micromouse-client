import dearpygui.dearpygui as dpg
import numpy as np
from collections import deque
from mouse import Mouse
from serial_frame import SerialFrame
import time


class Visualizer:

    MAX_BUFFER_SIZE = 10000
    MAZE_CELL_SIZE_MM = 180  # size of each cell in the maze in cm
    TIME_SUBSTRACT_MS = 1_692_000_000  # substract this value from all timestamps to avoid overflow

    def __init__(self, receive_buffer,  dimensions: tuple[int, int], pos=(0, 0)) -> None:
        self.pos = pos
        self.dimensions = dimensions
        self.receive_buffer = receive_buffer
        self.time_window_sensors_s = 10
        self.time_window_motors_s = 5
        self.show()

        # Create a buffer for odometry data
        self.odometry_data = {
            "position_x": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "position_y": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_left_x": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_left_y": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_diag_left_x": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_diag_left_y": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_front_x": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_front_y": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_diag_right_x": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_diag_right_y": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_right_x": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
            "sensor_right_y": deque(maxlen=Visualizer.MAX_BUFFER_SIZE),
        }

    def show(self):
        """
        Creates the visualizer in the GUI.
        """
        with dpg.window(label="Visualizer", width=self.dimensions[0], height=self.dimensions[1], pos=self.pos, no_close=True, no_collapse=True):
            # create a theme for the plot
            with dpg.theme(tag="plot_theme"):
                with dpg.theme_component(dpg.mvScatterSeries):
                    # dpg.add_theme_color(dpg.mvPlotCol_Line, (0, 255, 0, 127), category=dpg.mvThemeCat_Plots)
                    dpg.add_theme_style(dpg.mvPlotStyleVar_MarkerSize, 2, category=dpg.mvThemeCat_Plots)

            # creates odometry plot
            with dpg.plot(label="odometry", height=600, width=-1, anti_aliased=True, equal_aspects=True, tag="odometry_plot"):
                dpg.add_plot_axis(dpg.mvXAxis, label="Position X", tag="posx_axis")
                dpg.add_plot_axis(dpg.mvYAxis, label="Position Y", tag="posy_axis")

            with dpg.group(horizontal=True, height=30):
                dpg.add_button(label="clear", callback=self.clear_odometry)

            dpg.add_separator()

            # create time series plot for the sensor data
            with dpg.plot(label="Mouse Data", height=260, width=-1, anti_aliased=True):
                dpg.add_plot_legend()

                dpg.add_plot_axis(dpg.mvXAxis, label="Time", tag="x_axis")
                dpg.add_plot_axis(dpg.mvYAxis, label="Value", tag="y_axis")

            with dpg.group(horizontal=True, height=30):
                dpg.add_slider_int(label="Time Window (s)", default_value=self.time_window_sensors_s, tag="sensor_time_window_slider",
                                   callback=self.on_sensor_time_window_change, min_value=1, max_value=60)

            dpg.set_axis_limits("y_axis", 0, 255)

            with dpg.plot(label="Motors", height=260, width=-1, anti_aliased=True):
                dpg.add_plot_legend()

                dpg.add_plot_axis(dpg.mvXAxis, label="Time", tag="x_axis_motors")
                dpg.add_plot_axis(dpg.mvYAxis, label="RPM", tag="y_axis_motors")

            dpg.set_axis_limits("y_axis_motors", -150, 150)

            with dpg.group(horizontal=True, height=30):
                dpg.add_slider_int(label="Time Window (s)", default_value=self.time_window_sensors_s, tag="motor_time_window_slider",
                                   callback=self.on_motor_time_window_change, min_value=1, max_value=60)
                dpg.add_button(label="clear", callback=self.clear_time_series)

        for key in self.receive_buffer.keys():
            if "sensor" in key:
                dpg.add_line_series([], [], label=key, parent="y_axis", tag=f"series_{key}")  # add a line series to the time series plot
                scatter_series = dpg.add_scatter_series([], [], label=key, parent="posy_axis", tag=f"odometry_series_{key}")  # add a scatter series to the odometry plot
                dpg.bind_item_theme(scatter_series, "plot_theme")  # apply the theme to the scatter series
            if "motor" in key:
                dpg.add_line_series([], [], label=key, parent="y_axis_motors", tag=f"series_{key}")
            if "position_y" in key:
                dpg.add_line_series([], [], label=key, parent="posy_axis", tag=f"odometry_series_{key}")  # add a line series to the odometry plot

        self.draw_maze("labmaze.txt")
        self.update_sensor_time_axis_limits()
        self.update_motor_time_axis_limits()

    def on_sensor_time_window_change(self, sender):
        """
        Callback for when the time window slider is changed.
        """
        self.time_window_sensors_s = dpg.get_value(sender)
        self.update_sensor_time_axis_limits()

    def on_motor_time_window_change(self, sender):
        """
        Callback for when the time window slider is changed.
        """
        self.time_window_motors_s = dpg.get_value(sender)
        self.update_motor_time_axis_limits()

    def clear_odometry(self):
        # reset the receive buffer
        for key in self.odometry_data.keys():
            self.odometry_data[key].clear()

        self.update_visualizer(None)

    def clear_time_series(self):
        # reset the data
        for key in self.receive_buffer.keys():
            if "sensor" in key:
                self.receive_buffer[key].clear()

        self.update_visualizer(None)

    def update_visualizer(self, data):
        """
        Updates the data in the visualizer.
        """

        # update the time series plot
        if data is not None:
            self.transform_data(data)

        # update the odometry plot
        dpg.set_value("odometry_series_position_y", [list(self.odometry_data["position_x"]), list(self.odometry_data["position_y"])])
        dpg.set_value("odometry_series_sensor_left", [list(self.odometry_data["sensor_left_x"]), list(self.odometry_data["sensor_left_y"])])
        dpg.set_value("odometry_series_sensor_diag_left", [list(self.odometry_data["sensor_diag_left_x"]), list(self.odometry_data["sensor_diag_left_y"])])
        dpg.set_value("odometry_series_sensor_front", [list(self.odometry_data["sensor_front_x"]), list(self.odometry_data["sensor_front_y"])])
        dpg.set_value("odometry_series_sensor_diag_right", [list(self.odometry_data["sensor_diag_right_x"]), list(self.odometry_data["sensor_diag_right_y"])])
        dpg.set_value("odometry_series_sensor_right", [list(self.odometry_data["sensor_right_x"]), list(self.odometry_data["sensor_right_y"])])

        # update the time series plot
        for key, data_points in self.receive_buffer.items():
            if "sensor" in key:
                timestamps, values = zip(*data_points)
                seconds_ago = [timestamp - time.time() for timestamp in timestamps]
                dpg.set_value(f"series_{key}", [seconds_ago, values])
            if "motor" in key:
                timestamps, values = zip(*data_points)
                seconds_ago = [timestamp - time.time() for timestamp in timestamps]
                dpg.set_value(f"series_{key}", [seconds_ago, values])

    def draw_maze(self, path_to_maze):
        """
        Draws the maze on the visualizer.

        Example maze:
        o---o---o---o---o---o---o
        |           |       |   |
        o   o---o---o   o   o   o
        |               |   |   |
        o   o---o---o   o   o   o
        |       |       |   |   |
        o   o---o   o   o   o   o
        |       |       |   |   |
        o   o---o---o   o---o   o
        |               |       |
        o   o   o---o---o   o   o
        |   |               |   |
        o---o---o---o---o---o---o

        """

        with open(path_to_maze, "r") as file:
            maze = file.readlines()[::-1]
            for y, row in enumerate(maze):

                # if its a horizontal row
                if y % 2 == 0:
                    horizontal_walls = ['---' in segment for segment in row.split('o')[1:-1]]
                    for x, wall in enumerate(horizontal_walls):
                        if wall:  # if there is a wall
                            dpg.draw_line((x * Visualizer.MAZE_CELL_SIZE_MM - Visualizer.MAZE_CELL_SIZE_MM / 2, y * Visualizer.MAZE_CELL_SIZE_MM / 2 - Visualizer.MAZE_CELL_SIZE_MM / 2),
                                          ((x + 1) * Visualizer.MAZE_CELL_SIZE_MM - Visualizer.MAZE_CELL_SIZE_MM / 2, y * Visualizer.MAZE_CELL_SIZE_MM / 2 - Visualizer.MAZE_CELL_SIZE_MM / 2),
                                          thickness=2, parent="odometry_plot")
                else:
                    for x, char in enumerate(row):
                        if '|' in char:  # if there is a wall
                            dpg.draw_line((x * Visualizer.MAZE_CELL_SIZE_MM / 4 - Visualizer.MAZE_CELL_SIZE_MM / 2, (y-1) * Visualizer.MAZE_CELL_SIZE_MM / 2 - Visualizer.MAZE_CELL_SIZE_MM / 2),
                                          (x * Visualizer.MAZE_CELL_SIZE_MM / 4 - Visualizer.MAZE_CELL_SIZE_MM / 2, (y-1) * Visualizer.MAZE_CELL_SIZE_MM / 2 + Visualizer.MAZE_CELL_SIZE_MM / 2),
                                          thickness=2, parent="odometry_plot")

    def transform_data(self, data):
        """
        Calculates the positions of the sensors on the mouse.
        """

        pos_x = data[SerialFrame.DATA_NAMES_ENUM.position_x.value - 1]  # get the x position
        pos_y = data[SerialFrame.DATA_NAMES_ENUM.position_y.value - 1]  # get the y position
        angle_theta = data[SerialFrame.DATA_NAMES_ENUM.angle_theta.value - 1]  # get the angle

        # create the transformation matrix for the mouse
        t_world_mouse = np.array([[np.cos(angle_theta), -np.sin(angle_theta), pos_x],
                                  [np.sin(angle_theta), np.cos(angle_theta), pos_y],
                                  [0, 0, 1]])

        sensor_keys = [key for key in SerialFrame.DATA_NAMES if "sensor" in key]
        # update the sensor data
        for i, sensor_transform in enumerate(Mouse.TRANSFORM_MOUSE_SENSORS):

            distance = data[SerialFrame.DATA_NAMES_ENUM[sensor_keys[i]].value - 1]  # get the distance of the sensor

            # if the distance is greater than the maximum sensor distance, don't draw it
            if distance >= Mouse.MAX_SENSOR_DISTANCE_MM:
                continue

            # create the distance vector in the sensor frame
            distance_vector_sensor = np.array([[distance],
                                               [0],
                                               [1]])

            # transform the distance vector to the world frame
            distance_vector_world = t_world_mouse @ sensor_transform @ distance_vector_sensor

            # get the x and y position of the distance vector
            x, y, _ = distance_vector_world.flatten()

            self.odometry_data[f"{sensor_keys[i]}_x"].append(x)  # append the x position to the buffer
            self.odometry_data[f"{sensor_keys[i]}_y"].append(y)  # append the y position to the buffer

        # Calculate the position of the sensors on the mouse
        self.odometry_data["position_x"].append(pos_x)  # append the x position to the buffer
        self.odometry_data["position_y"].append(pos_y)  # append the y position to the buffer

    def update_sensor_time_axis_limits(self):
        """
        Updates the axis limits of the time series plot.
        """
        dpg.set_axis_limits("x_axis", -self.time_window_sensors_s, 0)

    def update_motor_time_axis_limits(self):
        """
        Updates the axis limits of the time series plot.
        """
        dpg.set_axis_limits("x_axis_motors", -self.time_window_motors_s, 0)
