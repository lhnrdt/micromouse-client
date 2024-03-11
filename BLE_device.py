import asyncio
from bleak import BleakClient
from datetime import datetime


class BLEDevice:
    def __init__(self, address):
        self.address = address
        self.client = None
        self.connected = False
        self.sensor_service_uuid = "81a86640-33ac-4bc9-8b97-e1e34eaaa90e"
        self.sensor_characteristics = []
        self.polling = False  # Flag to control polling
        self.data = {}  # Dictionary to store data for each characteristic

    async def connect(self):
        self.client = BleakClient(self.address, winrt={"use_cached_services": False})
        await self.client.connect()
        self.connected = self.client.is_connected
        if self.connected:
            print(f"Connected to {self.address}")
            await self.enumerate_sensors()

    async def disconnect(self):
        await self.client.disconnect()
        self.connected = self.client.is_connected
        if not self.connected:
            print(f"Disconnected from {self.address}")

    async def enumerate_sensors(self):
        services = self.client.services
        for service in services:
            if service.uuid == self.sensor_service_uuid:
                self.sensor_characteristics = [char.uuid for char in service.characteristics]
                print(f"Found sensor service: {service.uuid}")
                print("Characteristics:")
                for char in service.characteristics:
                    print(f" - {char.uuid}")

    async def poll_characteristic_async(self, char_uuid, polling_interval_ms):
        self.data[char_uuid] = []  # Initialize the list for this characteristic
        while self.connected and self.polling:
            value = await self.client.read_gatt_char(char_uuid)
            timestamp = datetime.now()  # Get current time
            # data is eg. bytearray(b'\x01') so convert to int
            value = int.from_bytes(value, byteorder="little")
            print(f"Read from {char_uuid}: {value}")
            self.data[char_uuid].append((timestamp, value))  # Store data with timestamp
            await asyncio.sleep(polling_interval_ms / 1000)

    async def start_polling(self, polling_interval_ms=500):
        if not self.connected or not self.sensor_characteristics:
            print("Device not connected or no characteristics found.")
            return

        self.polling = True  # Start polling
        tasks = []
        for char_uuid in self.sensor_characteristics:
            task = asyncio.create_task(self.poll_characteristic_async(char_uuid, polling_interval_ms))
            tasks.append(task)

        await asyncio.gather(*tasks)

    async def stop_polling(self):
        self.polling = False  # Stop polling
        print("Polling stopped.")


async def main():
    device_address = "40:84:32:50:91:1B"  # Replace with your device's address
    ble_device = BLEDevice(device_address)
    try:
        await ble_device.connect()
        if ble_device.connected:
            await ble_device.start_polling(500)  # Poll every 500ms
    except KeyboardInterrupt:
        print("KeyboardInterrupt caught, disconnecting device...")
    finally:
        if ble_device.connected:
            await ble_device.disconnect()
        print("Disconnected, exiting script.")

if __name__ == "__main__":
    asyncio.run(main())
