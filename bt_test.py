import asyncio
from bleak import BleakClient


# Your BLE device's address here (replace with the actual device address)
DEVICE_ADDRESS = "40:84:32:50:91:0F"

# The UUID of the characteristic you want to read from
CHARACTERISTIC_UUID = "49535343-1E4D-4BD9-BA61-23C647249616"


async def main():
    async with BleakClient(DEVICE_ADDRESS) as client:
        if client.is_connected:
            print("Connected to the device.")
            await client.start_notify(CHARACTERISTIC_UUID, notification_handler)
            await asyncio.Future()  # run forever
        else:
            print("Failed to connect to the device.")


async def notification_handler(sender, data):
    print(f"Received data: {data}")


# Run the main function
loop = asyncio.get_event_loop()
loop.run_until_complete(main())
