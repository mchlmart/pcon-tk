import time
import minimalmodbus
import serial


class PCON:
    DRG1 = 0x0D00      # rejestr sterujący (zapis)
    DSS1 = 0x9005      # rejestr statusu (odczyt)
    ALARM = 0x9002     # kod alarmu (odczyt)
    MOVE = 0x9900      # ruch z zadaniem wartości (zapis 7 rejestrów)
    SERVO_DELAY = 1.0  # pauza [s] między Servo ON a HOME w homing()

    def __init__(self, port, slave, baudrate=38400):
        self.port = port
        self.slave = slave
        self.baudrate = baudrate
        self.instrument = None

    # ================= połączenie =================
    def connect(self):
        self.instrument = minimalmodbus.Instrument(
            self.port, self.slave, mode=minimalmodbus.MODE_RTU
        )
        self.instrument.serial.baudrate = self.baudrate
        self.instrument.serial.parity = serial.PARITY_NONE
        self.instrument.serial.bytesize = 8
        self.instrument.serial.stopbits = 1
        self.instrument.serial.timeout = 0.5
        self.instrument.close_port_after_each_call = True

    def close(self):
        self.instrument.serial.close()

    # ================= PODSTAWOWE: jeden zapis / odczyt =================
    def write_control(self, value):
        self.instrument.write_register(self.DRG1, value, functioncode=6)

    def read_dss1(self):
        return self.instrument.read_register(self.DSS1, functioncode=3)

    def read_alarm(self):
        return self.instrument.read_register(self.ALARM, functioncode=3)

    def write_move(self, register_values):
        self.instrument.write_registers(self.MOVE, register_values)

    def status(self):
        s = self.read_dss1()
        return {
            "servo_on":    bool(s & (1 << 12)),
            "alarm_major": bool(s & (1 << 10)),
            "alarm_minor": bool(s & (1 << 9)),
            "homing_done": bool(s & (1 << 4)),
            "move_done":   bool(s & (1 << 3)),
        }

    # ================= PODSTAWOWE: polecenia =================
    def alarm_reset_on(self):
        self.write_control(0x0100)

    def alarm_reset_off(self):
        self.write_control(0x0000)

    def servo_on_cmd(self):
        self.write_control(0x1000)

    def home_cmd(self):
        self.write_control(0x1010)   # Servo ON + HOME

    def home_release_cmd(self):
        self.write_control(0x1000)   # zdjęcie HOME, Servo ON zostaje

    def move_cmd(self, position_mm, tolerance_mm, speed_mm_s, accel_g):
        # jednostki 0,01 (mm, mm/s, G); pozycja, tolerancja, prędkość = 32 bity
        pos = int(round(position_mm * 100)) & 0xFFFFFFFF
        tol = int(round(tolerance_mm * 100))
        spd = int(round(speed_mm_s * 100))
        acc = int(round(accel_g * 100))
        self.write_move([
            pos >> 16, pos & 0xFFFF,
            tol >> 16, tol & 0xFFFF,
            spd >> 16, spd & 0xFFFF,
            acc,
        ])

    # ================= ZAGNIEŻDŻONE =================
    def has_alarm(self):
        st = self.status()
        return st["alarm_minor"] or st["alarm_major"]

    def reset_alarm(self):
        self.alarm_reset_on()
        time.sleep(0.2)
        self.alarm_reset_off()
        time.sleep(0.2)

    def clear_alarm(self):
        """Jeśli jest alarm: resetuje go. Zwraca (ok, tekst).
        tekst = kod skasowanego alarmu (albo None), a przy niepowodzeniu opis błędu."""
        if not self.has_alarm():
            return True, None
        alarm_st = hex(self.read_alarm())
        self.reset_alarm()
        if self.has_alarm():
            return False, f"alarm {alarm_st} not cleared, code: {hex(self.read_alarm())}"
        return True, alarm_st

    def _run(self, command, ok_text):
        """Wspólny schemat: wyczyść alarm -> wyślij polecenie -> zwróć komunikat."""
        try:
            ok, alarm_st = self.clear_alarm()
            if not ok:
                return alarm_st
            command()
            if alarm_st:
                return f"alarm {alarm_st} cleared, {ok_text}"
            return ok_text
        except Exception as e:
            return f"error: {type(e).__name__}"

    def servo_on(self):
        return self._run(self.servo_on_cmd, "servo ON sent")

    def servo_then_home(self):
        self.servo_on_cmd()
        time.sleep(self.SERVO_DELAY)
        self.home_cmd()

    def homing(self):
        return self._run(self.servo_then_home, "homing started")

    def move_to(self, position_mm, tolerance_mm=0.1, speed_mm_s=100.0, accel_g=0.1):
        return self._run(
            lambda: self.move_cmd(position_mm, tolerance_mm, speed_mm_s, accel_g),
            "move sent",
        )


if __name__ == "__main__":
    pcon = PCON("COM5", 2)
    try:
        pcon.connect()
        print(pcon.servo_on())
        time.sleep(1)
        print(pcon.homing())
        while not pcon.status()["homing_done"]:
            time.sleep(0.1)
        print(pcon.move_to(20))
    finally:
        pcon.close()
