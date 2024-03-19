import dearpygui.dearpygui as dpg
from serial_connection import SerialConnection
from protocol import Protocol
from variable import Variable


class MouseClient:
    """
    This class is responsible for creating the GUI and handling the user input.
    It uses the SerialConnection class to send and receive data from the serial port.
    """

    def __init__(self):
        """
        Initializes the MouseClient class and creates the GUI.
        """

        self.connection = SerialConnection()
        self.available_ports = SerialConnection.get_available_ports()

        self.connection.set_port(self.available_ports[0].device)
        self.connection.set_baud_rate(57600)

        dpg.create_context()
        dpg.create_viewport(title='Terminal', width=800, height=600)
        dpg.setup_dearpygui()

        self.variables = [Variable(Variable.PICSize.INT)] * 2 + [Variable(Variable.PICSize.FLOAT)] * 5

        # import dearpygui.demo as demo
        # demo.show_demo()

        with dpg.value_registry():
            dpg.add_bool_value(tag="connected", default_value=False)

        self.show_connection_menu()

        self.show_terminal()
        self.show_variable_editor()
        self.show_visualizer()

    def show_connection_menu(self):
        """
        Creates the connection menu in the GUI.
        """

        with dpg.window(label="Connection", width=400, pos=(0, 0)):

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

                dpg.add_button(label="Disconnect", callback=self.connection.close_connection, tag="disconnect_button")
                dpg.add_button(label="Connect", callback=self.connection.open_connection, tag="connect_button")

            with dpg.group(horizontal=True):
                dpg.add_text("Connection Status:")
                dpg.add_text("Disconnected", tag="connection_status", color=(255, 0, 0, 255))

    def show_visualizer(self):
        """
        Creates the visualizer in the GUI.
        """
        with dpg.window(label="Visualizer"):
            dpg.add_text("Visualizer")
            dpg.add_separator()

    def show_terminal(self):
        """
        Creates the terminal in the GUI.
        """
        # Create the main window with enough height to fit both child windows
        with dpg.window(label="Terminal", pos=(0, 300), width=1000, height=600):

            with dpg.group(horizontal=True):
                dpg.add_text("Connection Status:")
                dpg.add_text("Disconnected", tag="connection_status_terminal", color=(255, 0, 0, 255))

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
                dpg.add_button(label="clear", callback=lambda: dpg.delete_item("terminal_output_window", children_only=True))

            dpg.add_separator()

            with dpg.child_window(tag="terminal_output_window"):
                dpg.add_text("Welcome to the terminal!", tag="terminal_output")

    def show_variable_editor(self):
        """
        Creates the variable editor in the GUI.
        """
        with dpg.window(label="Variable Editor", pos=(600, 0)):
            dpg.add_text("Variable Editor")
            dpg.add_separator()
            for variable in self.variables:
                dpg.add_text(variable)

    def on_send_command(self, command):
        """
        Sends the command to the serial port and displays it in the terminal.
        """
        with dpg.group(parent="terminal_output_window", horizontal=True):
            dpg.add_text(">>")
            dpg.add_text(command)
        try:
            if command != "help":
                command_bytes: list[bytes] = Protocol.interpret_command(command)
                self.connection.send_data(command_bytes)
                hex_str = " ".join([f'0x{byte.hex()}' for byte in command_bytes])
                dpg.add_text(f">> {hex_str}", color=(99, 99, 99, 255), parent="terminal_output_window")
            else:
                with dpg.group(parent="terminal_output_window", horizontal=True):
                    dpg.add_text("Commands:")
                    for command in Protocol.COMMANDS:
                        dpg.add_text(command)
        except KeyError:
            print("Failed to interpret command")
            dpg.add_text(f"Failed to interpret command: {command}", parent="terminal_output_window", color=(255, 0, 0, 255))
        except ValueError as e:
            dpg.add_text(f"Failed to send command: {e}", parent="terminal_output_window", color=(255, 0, 0, 255))
            print(f"Failed to send command: {e}")
        dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def on_send_hex_command(self, command):
        """
        Sends the command to the serial port and displays it in the terminal.
        """
        try:
            command_bytes = Protocol.interpret_hex_command(command)
            self.connection.send_data(command_bytes)
            hex_str = " ".join([f'0x{byte.hex()}' for byte in command_bytes])
            dpg.add_text(f">> {hex_str}", color=(99, 99, 99, 255), parent="terminal_output_window")
        except ValueError as e:
            dpg.add_text(f"Failed to send command: {e}", parent="terminal_output_window", color=(255, 0, 0, 255))
            print(f"Failed to send command: {e}")

        dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def run(self):
        """
        Runs the GUI.
        """
        dpg.show_viewport()
        dpg.maximize_viewport()
        dpg.set_viewport_vsync(False)
        dpg.start_dearpygui()
        dpg.destroy_context()


if __name__ == '__main__':
    mc = MouseClient()
    mc.run()
