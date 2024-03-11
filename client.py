import asyncio
import threading
import dearpygui.dearpygui as dpg
from BLE_device import BLEDevice

# Use a threading.Event to signal readiness of the event loop
loop_ready = threading.Event()
background_event_loop = None


def run_asyncio_loop():
    global background_event_loop
    background_event_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(background_event_loop)
    loop_ready.set()
    background_event_loop.run_forever()


def schedule_coroutine(coroutine):
    if background_event_loop.is_running():
        asyncio.run_coroutine_threadsafe(coroutine, background_event_loop)
    else:
        print("Background event loop is not running.")


class MouseClient:
    def __init__(self):
        dpg.create_context()
        dpg.create_viewport(title='Terminal', width=800, height=600)
        dpg.setup_dearpygui()

        self.ble_device = None
        self.is_polling = False

        with dpg.value_registry():
            dpg.add_bool_value(tag="connected", default_value=False)

        self.show_connection_menu()

    def show_connection_menu(self):
        with dpg.window(label="Connection", width=400, pos=(0, 0)):
            with dpg.group(horizontal=False):
                dpg.add_input_text(label="device mac", default_value="40:84:32:50:91:1B", tag="device_mac")
                dpg.add_button(label="Connect", callback=self.connect_ble_device)
                dpg.add_button(label="Disconnect", callback=self.disconnect_ble_device)
                dpg.add_button(label="Start Polling", callback=self.toggle_polling, tag="polling_button")

            with dpg.group(horizontal=True):
                dpg.add_text("Connection Status:")
                dpg.add_text("Disconnected", tag="connection_status", color=(255, 0, 0))

    def connect_ble_device(self, sender, app_data, user_data):
        mac_address = dpg.get_value("device_mac")
        self.ble_device = BLEDevice(mac_address)

        # Update connection status to "Connecting..."
        dpg.set_value("connection_status", "Connecting...")
        dpg.configure_item("connection_status", color=(255, 255, 0))  # Yellow

        # Schedule the connection coroutine
        schedule_coroutine(self.async_connect())

    async def async_connect(self):
        await self.ble_device.connect()
        if self.ble_device.connected:
            dpg.set_value("connection_status", "Connected")
            dpg.configure_item("connection_status", color=(0, 255, 0))
        else:
            dpg.set_value("connection_status", "Failed to Connect")
            dpg.configure_item("connection_status", color=(255, 0, 0))

    def disconnect_ble_device(self, sender, app_data, user_data):
        if self.ble_device and self.ble_device.connected:
            # Schedule the disconnection coroutine
            schedule_coroutine(self.async_disconnect())

    async def async_disconnect(self):
        await self.ble_device.disconnect()
        dpg.set_value("connection_status", "Disconnected")
        dpg.configure_item("connection_status", color=(255, 0, 0))

    def toggle_polling(self, sender=None, app_data=None, user_data=None):
        if self.ble_device and self.ble_device.connected:
            self.is_polling = not self.is_polling
            if self.is_polling:
                # Schedule start_polling coroutine
                schedule_coroutine(self.ble_device.start_polling(500))
                dpg.set_item_label("polling_button", "Stop Polling")
            else:
                # Logic to stop polling, if implemented in BLEDevice
                schedule_coroutine(self.ble_device.stop_polling())
                dpg.set_item_label("polling_button", "Start Polling")

    async def safely_disconnect(self):
        if self.ble_device and self.ble_device.connected:
            await self.ble_device.disconnect()
            print("Disconnected from the BLE device.")

    def on_gui_close(self):
        # Since the safely_disconnect method is async, use schedule_coroutine for proper handling
        schedule_coroutine(self.safely_disconnect())
        dpg.stop_dearpygui()  # Stop Dear PyGui to close the application

    def run(self):

        # Set the callback for when the viewport is closing
        dpg.set_exit_callback(self.on_gui_close)

        dpg.show_viewport()
        dpg.maximize_viewport()
        dpg.set_viewport_vsync(False)
        dpg.start_dearpygui()
        dpg.destroy_context()


if __name__ == '__main__':
    # Initialize the background thread and start the asyncio event loop there
    loop_thread = threading.Thread(target=run_asyncio_loop, daemon=True)
    loop_thread.start()

    # Wait until the background event loop is ready
    # loop_ready.wait()

    mc = MouseClient()
    mc.run()
