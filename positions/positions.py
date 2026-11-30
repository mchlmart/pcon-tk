import minimalmodbus
import serial

instrument = minimalmodbus.Instrument('COM5', 2, mode=minimalmodbus.MODE_RTU)
minimalmodbus.BAUDRATE = 38400
minimalmodbus.PARITY = serial.PARITY_NONE      
minimalmodbus.BYTESIZE = 8
minimalmodbus.STOPBITS = 1            
minimalmodbus.TIMEOUT = 0.5

def read_position(n):
    base = 0x1000 + 16 * n
    r = instrument.read_registers(base, 16)
    def s32(hi, lo):
        v = (hi << 16) | lo
        return v - (1 << 32) if v & (1 << 31) else v
    return {
        "position_mm": s32(r[0], r[1]) / 100,
        "band_mm":     s32(r[2], r[3]) / 100,
        "speed_mm_s":  s32(r[4], r[5]) / 100,
        "zone_plus":   s32(r[6], r[7]) / 100,
        "zone_minus":  s32(r[8], r[9]) / 100,
        "accel_g":     r[10] / 100,
        "decel_g":     r[11] / 100,
        "raw": " ".join(f"{x:04X}" for x in r),
    }

i = 0
try:
    with open("positions.txt","w") as f:
        while(1):
            try:
                f.write(f"{i+1} pos: {read_position(i)}\n")
                i += 1
            except Exception as e:
                print(f"error: {type(e).__name__}")
                break
finally:
    instrument.serial.close()