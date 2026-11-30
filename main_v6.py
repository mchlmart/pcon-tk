import tkinter as tk
import datetime
from pcon_v6 import PCON

PORT = "COM5"
SLAVE = 2


class GUI:
    def __init__(self):
        self.pcon = PCON(PORT, SLAVE)
        self.connected = False
        self.homing_ticks = 0

        self.root = tk.Tk()
        self.width = 600
        self.height = 400
        self.button_width = 100
        self.root.geometry(f"{self.width}x{self.height}")

        self.button_servo = tk.Button(self.root, text="servo ON", font=("Times", 15), command=self.servo_on)
        self.button_servo.place(x=self.width - 20 - self.button_width, y=(1/3) * self.height, width=self.button_width)
        self.button_homing = tk.Button(self.root, text="homing", font=("Times", 15), command=self.homing)
        self.button_homing.place(x=self.width - 20 - self.button_width, y=(1/3) * self.height + 50, width=self.button_width)
        self.log_box = tk.Text(self.root, font=("Times", 7), state="disabled")
        self.log_box.place(x=20, y=2 * self.height / 3, width=self.width - self.button_width - 60, height=self.height / 3 - 20)

        self.connect()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    # ---------- połączenie ----------
    def connect(self):
        try:
            self.pcon.connect()
            self.connected = True
            self.log(f"connected {PORT}, slave {SLAVE}")
        except Exception as e:
            self.log(f"connection error: {type(e).__name__}")
            self.button_servo.config(state="disabled")
            self.button_homing.config(state="disabled")

    def on_close(self):
        if self.connected:
            try:
                self.pcon.close()
            except Exception:
                pass
        self.root.destroy()

    # ---------- log ----------
    def log(self, text):
        now = datetime.datetime.now()
        self.log_box.config(state="normal")
        self.log_box.insert("end", f"{now.strftime('%H:%M:%S')} {text}\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    # ---------- servo ----------
    def servo_on(self):
        self.log(self.pcon.servo_on())

    # ---------- homing ----------
    def homing(self):
        msg = self.pcon.homing()
        self.log(msg)
        if msg.endswith("homing started"):
            self.button_homing.config(state="disabled")
            self.homing_ticks = 0
            self.root.after(1000, self.check_homing)

    def check_homing(self):
        try:
            done = self.pcon.status()["homing_done"]
        except Exception as e:
            self.log(f"error: {type(e).__name__}")
            self.button_homing.config(state="normal")
            return
        if done:
            self.log("homing completed")
            self.button_homing.config(state="normal")
        elif self.homing_ticks > 300:
            self.log("homing timeout")
            self.button_homing.config(state="normal")
        else:
            self.homing_ticks += 1
            self.root.after(200, self.check_homing)


GUI()
