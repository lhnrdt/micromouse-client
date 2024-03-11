import asyncio
from bleak import BleakClient


# Your BLE device's address here (replace with the actual device address)
DEVICE_ADDRESS = "40:84:32:50:91:1B"

# The UUID of the characteristic you want to read from
CHARACTERISTIC_UUID = "114ac0df-afd9-4206-b983-6424f57ea3ec"


async def read_characteristic_every_500ms(client, characteristic_uuid):
    try:
        while True:
            value = await client.read_gatt_char(characteristic_uuid)
            print("Characteristic value:", value)
            await asyncio.sleep(0.01)  # Sleep for 500ms
    except Exception as e:
        print("Error:", e)


async def main():
    async with BleakClient(DEVICE_ADDRESS) as client:
        # Connect to the device
        connected = await client.is_connected()
        if connected:
            print("Connected to the device.")
            await read_characteristic_every_500ms(client, CHARACTERISTIC_UUID)
        else:
            print("Failed to connect to the device.")

# Run the main function
loop = asyncio.get_event_loop()
loop.run_until_complete(main())
