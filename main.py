import tkinter as tk
import pcon
import datetime


class GUI:
    def __init__(self):
        self.root = tk.Tk()
        self.pos_var = tk.StringVar()
        self.target = None
        self.width = 600
        self.height = 400
        self.button_width = 100
        self.root.geometry(f"{self.width}x{self.height}")
        self.button_servo = tk.Button(self.root,text="servo ON",font=("Times",15),command=self.servo_on)
        self.button_servo.place(x=self.width-20-self.button_width, y=(1/3)*self.height,width=self.button_width)
        self.button_homing = tk.Button(self.root,text="homing",font=("Times",15),command=self.homing)
        self.button_homing.place(x=self.width-20-self.button_width, y=(1/3)*self.height+50,width=self.button_width)
        self.button_moving = tk.Button(self.root,text="move to pos",font=("Times",15),command=self.move_to_position)
        self.button_moving.place(x=self.width-20-self.button_width, y=(1/3)*self.height+100,width=self.button_width)
        self.log_box = tk.Text(self.root,font=("Times",7),state="disabled")
        self.log_box.place(x = 20, y = 2*self.height/3,width=self.width - self.button_width-60,height=self.height/3-20)
        self.pos_entry = tk.Entry(self.root,textvariable=self.pos_var,font=("Times",15))
        self.pos_entry.place(x=self.width-20-self.button_width, y=(1/3)*self.height+150)
        
        self.root.mainloop()

    def log(self,text):
        now = datetime.datetime.now()
        self.log_box.config(state="normal")
        self.log_box.insert("end",f"{now.strftime('%H:%M:%S')} {text}\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def servo_on(self):
        self.log(pcon.servo_on())

    def homing(self):
        msg = pcon.homing()
        self.log(msg)
        if msg.endswith("homing started"):
            self.homing_ticks = 0
            self.root.after(1000, self.check_homing)

    def check_homing(self):
        try:
            done = pcon.status()["homing_done"]
        except Exception as e:
            self.log(f"error: {type(e).__name__}")
            return
        if done:
            self.log("homing completed")
        elif self.homing_ticks > 300:
            self.log("homing timeout")
        else:
            self.homing_ticks += 1
            self.root.after(200, self.check_homing)

    def move_to_position(self):
        try:
            self.target = int(self.pos_var.get())
        except ValueError:
            self.log("please type an integer")
            return
        msg = pcon.move_to_position(self.target)
        self.log(msg)
        if msg.endswith("moving started"):
            self.moving_ticks = 0
            self.root.after(1000, self.check_move_to_position)

    def check_move_to_position(self):
        try:
            done = pcon.completed_position() == self.target
        except Exception as e:
            self.log(f"error: {type(e).__name__}")
            return
        if done:
            self.log(f"moving completed to position {self.target}")
        elif self.moving_ticks > 300:
            self.log("moving timeout")
        else:
            self.moving_ticks += 1
            self.root.after(200, self.check_move_to_position)
GUI()