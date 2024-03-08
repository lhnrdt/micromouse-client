import asyncio
from bleak import BleakClient

device_address = "40:84:32:50:91:1B"  # TurboRodent
# device_address = "40:84:32:58:38:1F"  # Wall.M
UART_SERVICE_UUID = "346864dc0fbc4aa48de3e6c0192bccdc"
RX_CHAR_UUID = "49535343-8841-43f4-a8d4-ecbe34729bb3"  # Example TX Characteristic UUID
TX_CHAR_UUID = "49535343-1e4d-4bd9-ba61-23C647249616"  # The characteristic UUID you mentioned


async def connect_and_read(address):
    async with BleakClient(address, winrt=dict(use_cached_services=False)) as client:
        # Check if we're connected
        if client.is_connected:
            print(f"Connected to {address}")

            # discover services
            services = client.services.services

            print(services)

            for handle, service in services.items():
                print(f"Service: {service}")
                for characteristic in service.characteristics:
                    print(f"Characteristic: {characteristic}")
        else:
            print(f"Failed to connect to {address}")


def handle_rx(sender, data):
    print(f"Received data: {data}")


loop = asyncio.get_event_loop()
loop.run_until_complete(connect_and_read(device_address))
