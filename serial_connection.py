import serial
from serial.tools.list_ports import comports
import dearpygui.dearpygui as dpg
import threading
from typing import Optional
from serial.tools.list_ports_common import ListPortInfo


class SerialConnection:
    """
    A class to represent a serial connection to the mouse.
    """

    def __init__(self) -> None:
        """
        Initializes the SerialConnection class.
        """
        self.is_open: bool = False

        self.ser: Optional[serial.Serial] = None
        self.port: Optional[str] = None
        self.baud_rate: Optional[int] = None
        self.bytesize: int = serial.EIGHTBITS,
        self.parity: str = serial.PARITY_NONE,
        self.stopbits: float = serial.STOPBITS_ONE,

        self.receive_data_thread: threading.Thread = None

    def set_port(self, port: str) -> None:
        self.port = port

    def get_baud_rate(self) -> Optional[int]:
        return self.baud_rate

    def set_baud_rate(self, baud_rate: int) -> None:
        self.baud_rate = baud_rate

    def set_bytesize(self, bytesize: int) -> None:
        self.bytesize = bytesize

    def set_parity(self, parity: str) -> None:
        self.parity = parity

    def set_stopbits(self, stopbits: float) -> None:
        self.stopbits = stopbits

    def open_connection(self) -> None:
        """
        Opens the serial connection and starts a thread to receive data.
        """
        if not self.port or not self.baud_rate:
            print("Port and baud rate must be set before opening the connection.")

        try:
            self.ser = serial.Serial(self.port, self.baud_rate)
            if self.ser:
                self.is_open = True
                self.receive_data_thread = threading.Thread(target=self.receive_data, daemon=True).start()
                SerialConnection.update_connection_status(True, f"Connected to {self.port} at {self.baud_rate} baud.", (0, 255, 0, 255))
        except serial.SerialException as e:
            print(f"Failed to open serial port: {e}")
            SerialConnection.update_connection_status(False, f"Failed to open serial port: {e}", (255, 0, 0, 255))

    def send_data(self, data: list[bytes]) -> None:
        """
        Sends data to the serial port.
        :param data: The data to send.
        """

        if self.ser:
            self.ser.write(b''.join(data))

    def receive_data(self):
        """
        Receives data from the serial port and displays it in the terminal.
        """

        while self.is_open:
            incoming_data = self.ser.read(self.ser.in_waiting)
            incoming_data_str = " ".join([f"{byte:02X}" for byte in incoming_data])
            print(incoming_data_str)
            # add text to terminal output window
            with dpg.group(parent="terminal_output_window", horizontal=True):
                dpg.add_text("[TurboRodent]:", color=(0, 255, 0, 255))
                dpg.add_text(incoming_data_str)

            dpg.set_y_scroll("terminal_output_window", dpg.get_y_scroll_max("terminal_output_window") + 1000)

    def close_connection(self) -> None:
        """
        Closes the serial connection.
        """
        if self.receive_data_thread:
            self.receive_data_thread.join()

        if self.ser:
            self.is_open = False
            self.ser.close()
            self.ser = None
            SerialConnection.update_connection_status(False, "Disconnected", (255, 0, 0, 255))

    def __del__(self) -> None:
        """
        Destructor for the SerialConnection class to ensure the connection is closed.
        """
        self.close_connection()

    @staticmethod
    def update_connection_status(connected: bool, status: str, color):
        dpg.set_value("connection_status", status)
        dpg.configure_item("connection_status", color=color)
        dpg.set_value("connection_status_terminal", status)
        dpg.configure_item("connection_status_terminal", color=color)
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

    @staticmethod
    def get_available_ports():
        """
        Returns a list of available serial ports.
        """
        virtual_port = ListPortInfo("COM9")
        ports = comports()
        return ports + [virtual_port]
