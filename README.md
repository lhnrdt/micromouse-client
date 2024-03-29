# Micromouse client for communication and visualization

This client enables communication with a micromouse robot and visualizes incoming data.

## Installation / Setup
Navigate to the directory where you want to install the client and clone the repository:
```bash
$ git clone https://gitlab.lrz.de/micromouse-lab-ws23/micromouse-client
```

Create a python virtual environment (for example using venv):
```bash
$ python -m venv .mmclient
```

Activate the environment:
```bash
$ source .mmclient/bin/activate
```

For windows
```bat
$ .\.mmclient\Scripts\activate.bat
```

Install the required packages:
```bash
$ pip install -r requirements.txt
```

## Usage
Run the client:
```bash
$ python client.py
```



## Connection to the device

In general the client can accept a a connection to any serial device to send and receive data.

To get wireless communication over BLE the easiest way is to emulate a virtual serial port for a BLE device using a script like [ble-serial](https://github.com/Jakeler/ble-serial) by Jakeler. Our bluetooth module provides a [read and a write characteristic for UART transmission](https://developerhelp.microchip.com/xwiki/bin/view/applications/ble/android-development-for-bm70rn4870/transparent-uart-service-for-bm70rn4870/). Using the ble-serial script you can start a service to forward the BLE data to a virtual serial port using the following command (Adjust the uuids and MAC-address according to your BLE device).

Additional setup for the virtual serial port may be required. For more details see ble-serial's documentation. When using a virtual serial port, the connection settings (BAUD, ...) don't matter, as the BLE device is not a real serial device.

```bash
ble-serial -d <your devices MAC> -r 49535343-1e4d-4bd9-ba61-23c647249616 -w 49535343-8841-43f4-a8d4-ecbe34729bb3
```

Note: the connection on Linux does not work out of the box. When the transparent UART services is active on our RN4870 module, any connection is immediately closed. This most likely has something to do with the way Linux handles BLE connection parameter negotiation. The connection works fine on Windows and MacOS.

## Serial protocol used
The implemented protocol always consists of packets that follow a certain structure.

Every frame starts with an `<SoT>` byte and ends with an `<EoT>` byte. Currently the start byte is defined as `0x03` and the end byte as the ones complement of that. So for `0x03` the `<EoT>` would be `0xFC`.

Next a topic identifier is tarnsmitted. Currently there are two topics defined:

- `<0x4C>`for a visualizer data packet
- `<0xF4>`for a ASCII encoded message

In case of an ASCII encoded message, additionaly the size is transmitted as a 16-bit integer.

The bytes that follow this sequence are the data as well es the `<EoT>` byte. For a visualizer frame the byte sequence is defined in [serial_frame.py](serial_frame.py) using pythons struct module.

### Examples of valid packets


| Type       | `<SoT>` | `<topic>` | `<length ...>` | `<data ...>` | `<EoT>` |
| ---------- | ------- | --------- | -------------- | ------------ | ------- |
| ASCII      | 0x03    | 0xF4      | 0x0007         | 'Hello\n\0'  | 0xFC    |
| Visualizer | 0x03    | 0x4C      | -              | 0x010203¹    | 0xFC    |

¹For this example the DATA_FORMATS variable would be defined as something like the following to be interpreted correctly:

```python
DATA_FORMATS = {
    'my_uint8': 'B',
    'another_uint8': 'B',
    'third_uint8': 'B',
}
```

The application automatically resynchronizes if an invalid frame is received. The invalid frame is simply discarded.

Visualizer data is displayed in the plots. ASCII data gets decoded and displayed in the terminal. There are two special ASCII messages defined:

- `0x7e` clears the terminals text content
- `0x7f` clears the visualizers content

## Messages to the Micromouse
The terminal window can be utilized to send messages to the micromouse. These are send as raw ASCII to the connected serial port.

Message presets can be defined in [commands.py](commands.py). For every command defined in this file, a button and input widgets for the commands arguments are generated in the terminal window for quick access.

Example:
![image](terminal_example.png)

## UI Elements

Currently there are three plots to visualize data in.


### Odometry
The odometry plot can show position data and sensor measurements received. The point clouds xy-coordinates are calculated in `Visualizer.transform_data` according to the design specifications in [mouse.py](mouse.py). A representation of the maze can be drawn into the plot from a .txt file like [labmaze.txt](labmaze.txt). This is static and does not necessarely correspond with the micromouses internal representation of the walls.

![image](odometry.jpeg)

### Time series
Two live, time series plots display sensor measurements as well es rpm setpoints and rpm measurements

![image](time_series_example.png)

### Timer
This window starts a timer once the mouse leaves the start cell and ends the timer when the goal is reached. Note: it needs to be manually reset after each run.