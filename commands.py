commands = {
    "reset": {
        "description": "Reset the mouse.",
        "args": []
    },
    "start": {
        "description": "Start a run.",
        "args": [
            {
                "name": "rpm",
                "type": "float",
                "optional": True,
                "range": (10.0, 200.0),
                "default": 80.0
            },
            {
                "name": "wait ms",
                "type": "int",
                "optional": True,
                "range": (0, 1000),
                "default": 100
            }
        ]
    },
    "sensorstream": {
        "description": "Start or stop streaming sensor data.",
        "args": [
            {
                "name": "start",
                "type": "bool",
                "optional": False,
                "value_true": "start",
                "value_false": "stop",
                "default": True
            }
        ]
    },
    "led": {
        "description": "Toggle different LEDs on the mouse.",
        "args": [
            {
                "name": "led",
                "type": "string",
                "values": ["amber", "green", "yellow", "red"],
                "default": "green"
            },
            {
                "name": "state",
                "type": "bool",
                "value_true": "on",
                "value_false": "off",
                "default": True
            }
        ]
    },
}
