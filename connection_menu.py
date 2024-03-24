from serial_connection import SerialConnection
import dearpygui.dearpygui as dpg


class ConnectionMenu:

    def __init__(self, dimensions: tuple[int, int], pos=(0, 0)) -> None:
        self.connection = SerialConnection()
        self.available_ports = SerialConnection.get_available_ports()
        self.connection.set_port(self.available_ports[0].device)
        self.connection.set_baud_rate(57600)
        self.connection.on_connection_status_change = self.update_connection_status
        self.dimensions = dimensions
        self.pos = pos
        self.show()

    def show(self):
        with dpg.window(label="Connection", width=self.dimensions[0], pos=self.pos, no_close=True, no_collapse=True):

            dpg.add_text("To edit settings you must be disconnected.")
            dpg.add_text("Select a port and click connect to open the connection.")

            with dpg.group(horizontal=False):
                dpg.add_combo(
                    [port.device for port in self.available_ports],
                    label="port",
                    default_value=self.available_ports[0].device,
                    callback=lambda sender: self.connection.set_port(dpg.get_value(sender)),
                    tag="port_combo"
                )

                with dpg.tree_node(label="Connection Settings", default_open=False):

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

                dpg.add_button(label="Connect", callback=self.on_connect, tag="connect_button")
                dpg.add_button(label="Disconnect", callback=self.on_disconnect, tag="disconnect_button")

            with dpg.group(horizontal=True):
                dpg.add_text("Connection Status:")
                dpg.add_text("Disconnected", tag="connection_status", color=(255, 0, 0, 255))

    def on_connect(self):
        """
        Callback for when the connect button is pressed.
        """
        self.connection.open_connection()

    def on_disconnect(self):
        """
        Callback for when the disconnect button is pressed.
        """
        self.connection.close_connection()

    def update_connection_status(connection, connected: bool, status: str, color):
        dpg.set_value("connection_status", status)
        dpg.configure_item("connection_status", color=color)
        dpg.set_value("connected", connected)
        dpg.configure_item("port_combo", enabled=not connected)
        dpg.configure_item("baudrate_input", enabled=not connected)
        dpg.configure_item("databits_combo", enabled=not connected)
        dpg.configure_item("stopbits_combo", enabled=not connected)
        dpg.configure_item("parity_combo", enabled=not connected)
        dpg.configure_item("connect_button", enabled=not connected)
        dpg.configure_item("disconnect_button", enabled=connected)
        dpg.configure_item("console_input_text", enabled=connected)
        dpg.configure_item("send_button", enabled=connected)
