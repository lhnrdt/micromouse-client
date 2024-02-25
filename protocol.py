class Protocol:

    """
    This class is responsible for interpreting commands and payloads into bytes objects.
    """
    COMMANDS = {
        "stream": b'\x01',
        "memory": b'\x02',
        "move": b'\x03',
    }

    PAYLOADS = {
        "0": b'\x00',
        "-sim": b'\x01',
        "-d": b'\x02',
        "-motors": b'\x03',
        "-sensors": b'\x04',
        "-parsesim": b'\x05',
        "-telemetry": b'\x06',
        "-maze": b'\x07',
        "-clearmaze": b'\x08',
        "-setpos": b'\x09',
        "-getpos": b'\x0A',
        "-heading": b'\x0B',
        "-getheading": b'\x0C',
        "-setstart": b'\x0D',
        "-getstart": b'\x0E',
        "-setgoal": b'\x0F',
        "-getgoal": b'\x10',
        "-search": b'\x11',
        "-pause": b'\x12',
        "-continue": b'\x13',
        "-forward": b'\x14',
        "-backward": b'\x15',
        "-left": b'\x16',
        "-right": b'\x17',
    }

    @staticmethod
    def interpret_command(command_str: str) -> list[bytes]:
        """
        Interprets a command string into a list of bytes objects.
        :param command_str: The command string to interpret.
        :return: A list of bytes objects.
        """
        out: list[bytes] = []
        tokens = command_str.split(" ")

        # ensure tokens is length 4, if not extend with "0"s
        tokens.extend(["0"] * (4 - len(tokens)))

        if tokens[0] not in Protocol.COMMANDS:
            raise KeyError("Command not recognized.")

        if tokens[1] not in Protocol.PAYLOADS or not "0":
            raise KeyError("Payload not recognized.")

        out.append(Protocol.COMMANDS[tokens[0]])
        out.append(Protocol.PAYLOADS[tokens[1]])
        out.append(Protocol.string_to_byte(tokens[2]))
        out.append(Protocol.string_to_byte(tokens[3]))
        return out

    @staticmethod
    def string_to_byte(string_value):
        """
        Converts a number in a string to an 8-bit byte.
        """
        # Convert string to integer
        int_value = int(string_value)

        # Ensure the value is within the 8-bit range
        if int_value < 0 or int_value > 255:
            raise ValueError("Value is outside the 8-bit range (0-255).")

        # Convert to bytes object with length 1, ensuring 8-bit representation
        byte_value = int_value.to_bytes(1, byteorder='big')

        return byte_value

    @staticmethod
    def interpret_hex_command(command):
        """
        Interprets a hex command string into a list of bytes objects.
        :param command: The hex command string to interpret.
        :return: A list of bytes objects.
        """
        out: list[bytes] = []
        tokens = command.split(" ")
        if len(tokens) != 4:
            raise ValueError("Must be 4 values separated by spaces.")

        for token in tokens:
            # convert token to bytes object e.g. AB -> b'\xAB'
            out.append(bytes.fromhex(token))
        return out
