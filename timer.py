import time
import dearpygui.dearpygui as dpg


class Timer:
    def __init__(self, pos):
        self.pos = pos
        self.time = 0
        self.last_time = 0
        self.running = False
        self.show()

    def reset(self):
        self.time = 0

    def increment(self):
        current = time.time()
        self.time += current - self.last_time
        self.last_time = current

    def start(self):
        self.running = True
        self.last_time = time.time()

    def stop(self):
        self.running = False
        self.increment()

    def show(self):
        with dpg.window(label="Timer", pos=self.pos):
            dpg.add_text("Time: 0.0", tag="timer_label")
            dpg.add_button(label="Start", callback=self.start)
            dpg.add_button(label="Stop", callback=self.stop)
            dpg.add_button(label="Reset", callback=self.reset)

    
