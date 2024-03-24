import serial
import struct
from serial.tools.list_ports import comports
import dearpygui.dearpygui as dpg
import threading
from typing import Optional
from serial.tools.list_ports_common import ListPortInfo
from enum import Enum


class SerialConnection:
    """
    A class to represent a serial connection to the mouse.
    """

    FRAME_MARKER = 0x03
    VIS_FRAME_MARKER = 0x4C
    ASCII_FRAME_MARKER = 0xF4

    DATA_FORMAT = '<fffBBBBBBf'
    # create an enum for
    DATA_NAMES = ('position_x', 'position_y', 'angle_theta', 'sensor_left', 'sensor_diag_left', 'sensor_front', 'sensor_diag_right', 'sensor_right', 'direction', 'estimated_angle')
    DATA_NAMES_ENUM = Enum('DataNames', " ".join(DATA_NAMES))

    FRAME_SIZE = struct.calcsize(DATA_FORMAT) + 2  # Including start and end bytes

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
        self.receive_callback = None
        self.receive_ascii_callback = None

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

    def send_command(self, data: str) -> None:
        """
        Sends data to the serial port.
        :param data: The data to send.
        """
        data += '\n'  # Add newline character to the end of the data

        if self.ser:
            self.ser.write(data.encode('ascii'))

    def receive_data(self):
        """
        Receives data from the serial port and displays it in the terminal.
        """

        # Attempt to synchronize and read a valid frame
        while True:
            # Read the start of frame byte
            start_byte = self.ser.read(1)

            if not start_byte:
                continue  # Timeout or other error

            if start_byte[0] == SerialConnection.FRAME_MARKER:

                # next byte should be the type of frame
                topic_byte = self.ser.read(1)

                if topic_byte[0] == SerialConnection.VIS_FRAME_MARKER:
                    if self.process_visualizer_frame():
                        # If we successfully processed a frame, continue to the next iteration
                        continue

                if topic_byte[0] == SerialConnection.ASCII_FRAME_MARKER:
                    if self.process_ascii_frame():
                        # If we successfully processed a frame, continue to the next iteration
                        continue

    def process_visualizer_frame(self):

        # Attempt to read the rest of the frame
        frame = self.ser.read(SerialConnection.FRAME_SIZE - 1)
        if len(frame) != SerialConnection.FRAME_SIZE - 1:
            return False  # Not enough bytes for a full frame, try to resynchronize

        data = frame[:-1]  # Extract data bytes
        end_byte = frame[-1]

        # Validate end byte (one's complement of start byte)
        if end_byte == (~SerialConnection.FRAME_MARKER & 0xFF):
            try:
                if self.receive_callback:
                    unpacked_data = struct.unpack(SerialConnection.DATA_FORMAT, data)
                    self.receive_callback(unpacked_data)
                    return True
            except struct.error:
                return False  # Failed to unpack, try to resynchronize

        return False

    def process_ascii_frame(self):
        print("Received ASCII frame.")

        # Next byte is supposed to be the length of the ASCII string
        size = self.ser.read(2)

        if not size:
            return False  # Timeout or other error

        size = int.from_bytes(size, 'little')
        frame = self.ser.read(size + 1)

        if len(frame) != size + 1:
            return False  # Not enough bytes for a full frame, try to resynchronize

        data = frame[:-1]  # Extract data bytes
        print(data)
        end_byte = frame[-1]
        # Validate end byte (one's complement of start byte)
        if end_byte == (~SerialConnection.FRAME_MARKER & 0xFF):
            try:
                if self.receive_callback:
                    self.receive_ascii_callback(data.decode('ascii', errors='ignore'))
                    return True
            except struct.error:
                return False  # Failed to unpack, try to resynchronize
            except UnicodeDecodeError:
                print("Failed to decode ASCII frame.")
                return False

        return False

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
        virtual_port = ListPortInfo("/tmp/ttyBLE")
        ports = comports()
        return ports + [virtual_port]
