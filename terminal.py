import dearpygui.dearpygui as dpg
from serial_connection import SerialConnection
from commands import commands


class Terminal:

    def __init__(self, connection: SerialConnection,  dimensions: tuple[int, int], pos=(0, 0)) -> None:
        self.connection = connection
        self.pos = pos
        self.dimensions = dimensions
        self.last_commands = []
        self.command_index = -1
        self.show()

    def show(self):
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
        with dpg.window(label="Terminal", pos=self.pos, width=self.dimensions[0], height=self.dimensions[1], no_close=True, no_collapse=True):

            with dpg.group(horizontal=True):
                dpg.add_input_text(
                    hint="Enter command",
                    tag="console_input_text",
                    on_enter=True,
                    callback=lambda sender: self.on_send_command(dpg.get_value(sender)),
                )
                with dpg.handler_registry():
                    dpg.add_key_down_handler(key=dpg.mvKey_Up, callback=self.on_key_up)
                    dpg.add_key_down_handler(key=dpg.mvKey_Down, callback=self.on_key_down)
                dpg.add_button(label="Send", callback=lambda: self.on_send_command(dpg.get_value("console_input_text")), tag="send_button")

            with dpg.group(horizontal=True):
                dpg.add_button(label="clear", callback=self.clear_terminal)

            dpg.add_separator()

            with dpg.tree_node(label="Control", default_open=True):
                # add buttons for each command along with appropriate input fields
                for command, data in commands.items():
                    with dpg.tree_node(label=data["description"], default_open=True):
                        for arg in data["args"]:
                            if arg["type"] == "int":
                                dpg.add_slider_int(
                                    label=arg["name"],
                                    min_value=arg["range"][0],
                                    max_value=arg["range"][1],
                                    tag=f"{command}_{arg['name']}_input",
                                    default_value=arg["default"]
                                )
                            elif arg["type"] == "float":
                                dpg.add_slider_float(
                                    label=arg["name"],
                                    min_value=arg["range"][0],
                                    max_value=arg["range"][1],
                                    tag=f"{command}_{arg['name']}_input",
                                    default_value=arg["default"]
                                )
                            elif arg["type"] == "string" and arg["values"]:
                                dpg.add_combo(
                                    label=arg["name"],
                                    items=arg["values"],
                                    tag=f"{command}_{arg['name']}_input",
                                    default_value=arg["default"]
                                )
                            elif arg["type"] == "string":
                                dpg.add_input_text(label=arg["name"], tag=f"{command}_{arg['name']}_input")
                            elif arg["type"] == "bool":
                                dpg.add_checkbox(label=arg["name"], tag=f"{command}_{arg['name']}_input", default_value=arg["default"])
                        dpg.add_button(label="Send", callback=self.on_command_button_pressed, user_data=command)
            dpg.add_separator()

            with dpg.child_window(tag="terminal_output_window"):
                dpg.add_text("Welcome to the terminal!", tag="terminal_output")
            dpg.bind_item_theme("terminal_output_window", "terminal_theme")

    def on_send_command(self, command):
        """
        Sends the command to the serial port and displays it in the terminal.
        """
        self.last_commands.append(command)
        self.command_index = len(self.last_commands)
        dpg.set_value("console_input_text", "")

        # Echo the command to the terminal
        with dpg.group(parent="terminal_output_window", horizontal=True):
            dpg.add_text(">> ", color=(110, 110, 110, 255))
            dpg.add_text(command, color=(110, 110, 110, 255))

        self.connection.send_command(command)
        dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def on_command_button_pressed(self, sender, app_data):
        """
        Callback for when a command button is pressed.
        """
        command = dpg.get_item_user_data(sender)
        args = {}
        for arg in commands[command]["args"]:
            value = dpg.get_value(f"{command}_{arg['name']}_input")
            if isinstance(value, (float)):
                value = round(value, 1)
            elif isinstance(value, (bool)):
                value = arg["value_true"] if value else arg["value_false"]
            args[arg["name"]] = value
        arg_string = " ".join([f"{value}" for key, value in args.items()])
        self.on_send_command(f"{command} {arg_string}")

    def clear_terminal(self):
        dpg.delete_item("terminal_output_window", children_only=True)

    def on_key_up(self, sender, app_data):
        if dpg.is_item_focused("console_input_text"):  # Check if the input text is focused
            if self.command_index > 0:
                self.command_index -= 1
                dpg.set_value("console_input_text", self.last_commands[self.command_index])

    def on_key_down(self, sender, app_data):
        if dpg.is_item_focused("console_input_text"):  # Check if the input text is focused
            if self.command_index < len(self.last_commands) - 1:
                self.command_index += 1
                dpg.set_value("console_input_text", self.last_commands[self.command_index])
