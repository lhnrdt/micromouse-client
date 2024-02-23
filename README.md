# Micromouse client for communicating with the mouse

# Protocol PC -> PIC (tentative)
- send commands (CLI like interface)
- send simulator sensor packets

Data Frame:
`[Start Marker][Command Type][Payload Length][Data Payload][End Marker]`

## Possible Commands PC -> PIC  (tentative)
- enable sim output `stream -sim`
- disable sim output `stream -sim -d`
- request stream of motor voltage setpoints `stream -motors`
- stop stream of motor voltage setpoints `stream -motors -d`
- request stream of sensor data `stream -sensors`
- stop stream of sensor data `stream -sensors -d`
- enable simulator sensor parsing `stream -parsesim`
- disable simulator sensor parsing `stream -parsesim -d`
- request telemetry `stream -telemetry`
- stop telemetry `stream -telemetry -d`

- request maze map `memory -maze`
- clear maze map `memory -clearmaze`
- set position `memory -setpos <x> <y>`
- get position `memory -getpos`
- set orientation `memory -heading <deg>`
- get orientation `memory -getheading`
- set start position `memory -setstart <x> <y>`
- get start position `memory -getstart`
- set goal position `memory -setgoal <x> <y>`
- get goal position `memory -getgoal`

- start search `move -search`
- pause movement `move -pause`
- continue movement `move -continue`
- move forward `move -forward <mm>`
- move backward `move -backward <mm>`
- turn left `move -left <deg>`
- turn right `move -right <deg>`

Commands are first translated to a byte array and then sent to the PIC.
Each command consists of a command byte, an option byte and an optional argument bytes.
for example `stream -sim` would be translated to the following byte array:
`[0x01, 0x01, 0x00]`. The first byte is the command byte, the second byte is the option byte and the third byte is the argument byte.

## Frame elements:
| Frame element  | byte      | Description                     |
| -------------- | --------- | ------------------------------- |
| Start Marker   | 0x33      | Start of frame                  |
| Payload Length | 0x00-0xFF | Length of the payload in bytes  |
| End Marker     | 0xFC      | End of frame (inverse of start) |

## Command bytes:
| Command type | byte | Description           |
| ------------ | ---- | --------------------- |
| `stream`     | 0x01 | Stream related        |
| `memory`     | 0x02 | Memory related        |
| `move`       | 0x03 | Movement related      |
|              | 0x04 | Simulator data packet |

## Payload bytes:
| Option        | byte | Description              | Argument bytes |
| ------------- | ---- | ------------------------ | -------------- |
| `-sim`        | 0x01 | Enable simulator output  | 0              |
| `-d`          | 0x02 | Disable                  | 0              |
| `-motors`     | 0x03 | Motor voltage setpoints  | 0              |
| `-sensors`    | 0x04 | Sensor data              | 0              |
| `-parsesim`   | 0x05 | Simulator sensor parsing | 0              |
| `-telemetry`  | 0x06 | Telemetry                | 0              |
| `-maze`       | 0x07 | Maze map                 | 0              |
| `-clearmaze`  | 0x08 | Clear maze map           | 0              |
| `-setpos`     | 0x09 | Set position             | 2              |
| `-getpos`     | 0x0A | Get position             | 0              |
| `-heading`    | 0x0B | Set orientation          | 2              |
| `-getheading` | 0x0C | Get orientation          | 0              |
| `-setstart`   | 0x0D | Set start position       | 2              |
| `-getstart`   | 0x0E | Get start position       | 0              |
| `-setgoal`    | 0x0F | Set goal position        | 2              |
| `-getgoal`    | 0x10 | Get goal position        | 0              |
| `-search`     | 0x11 | Start search             | 0              |
| `-pause`      | 0x12 | Pause movement           | 0              |
| `-continue`   | 0x13 | Continue movement        | 0              |
| `-forward`    | 0x14 | Move forward             | 2              |
| `-backward`   | 0x15 | Move backward            | 2              |
| `-left`       | 0x16 | Turn left                | 2              |
| `-right`      | 0x17 | Turn right               | 2              |

## Examples
| Command              | [Start Marker] | [Command Type] | [Payload Length] | [Data Payload] | [End Marker] |
| -------------------- | -------------- | -------------- | ---------------- | -------------- | ------------ |
| `stream -sim`        | 0x33           | 0x01           | 0x01             | 0x01           | 0xFC         |
| `memory -setpos 3 6` | 0x33           | 0x02           | 0x03             | 0x09 0x03 0x06 | 0xFC         |
| `move -forward 100`  | 0x33           | 0x03           | 0x03             | 0x14 0x00 0x64 | 0xFC         |
| `sim data packet`    | 0x33           | 0x04           | 0x0E             | 0x12 ... 0x15  | 0xFC         |
| `move -left 90`      | 0x33           | 0x03           | 0x03             | 0x16 0x00 0x5A | 0xFC         |


# PIC -> PC
- answer to commands

## Data Frame:
`[Start Marker][Data Type][Payload Length][Data Payload][End Marker]`

## Frame elements:
| byte      | Interpretation |
| --------- | -------------- |
| 0x33      | Start of frame |
| 0x01      | Command type   |
| 0x00-0xFF | Payload length |
| 0x00-0xFF | Checksum       |
| 0xFC      | End of frame   |

## Data type bytes:
- mainly used to identify the type of data being sent, makes it easier to parse the data on the PC side.

| byte | Interpretation |
| ---- | -------------- |
| 0x01 | message        |
| 0x02 | sim command    |
| 0x03 | sensor data    |
| 0x04 | motor data     |
| 0x05 | telemetry      |
| 0x06 | maze map       |
| 0x07 | position       |
| 0x08 | orientation    |
| 0x09 | start position |
| 0x0A | goal position  |

## Examples
| Data Type                           | [Start Marker] | [Data type] | [Payload Length] | [Data Payload] (example) | [End Marker] |
| ----------------------------------- | -------------- | ----------- | ---------------- | ------------------------ | ------------ |
| message: "Starting sensor stream."  | 0x33           | 0x01        | 0x18             | 0x53 ... 0x00            | 0xFC         |
| sim command: "Set actuator 0 to xV" | 0x33           | 0x02        | 0x03             | 0x00 0xAB 0xCD           | 0xFC         |
| sensor data packet                  | 0x33           | 0x03        | 0x14             | 0x00 ... 0x00            | 0xFC         |
| motor data packet                   | 0x33           | 0x04        | 0x0C             | 0x00 ... 0x00            | 0xFC         |
| telemetry packet                    | 0x33           | 0x05        | 0x0A             | 0x00 ... 0x00            | 0xFC         |
| maze map packet                     | 0x33           | 0x06        | 0x0A             | 0x00 ... 0x00            | 0xFC         |


# PIC considerations
- DMA copies data from UART to a buffer