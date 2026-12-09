"""Re-parse PX4 boards whose name exists under several vendor folders (same logic as flag_boards.px4_features, but per folder)."""
import re, glob, os, pandas as pd
IMU_DRV = r"(icm\d+\w*|iim\d+\w*|bmi\d+\w*|adis\d+\w*|mpu\d+\w*|lsm\d+\w*|ism\d+\w*|l3gd20\w*|lsm303\w*|icm45686)"
PX = "/home/claude/repos/px4/"
SHA = "95a0c23482329183d932ac99da00faa7e8d63143"
rd = lambda p: open(p, encoding="utf-8", errors="ignore").read() if os.path.exists(p) else ""
def feat(vendor, board):
    d = f"{PX}boards/{vendor}/{board}"
    cfg = rd(d+"/default.px4board"); sens = rd(d+"/init/rc.board_sensors"); bc = rd(d+"/src/board_config.h")
    dc = "".join(rd(p) for p in glob.glob(d+"/nuttx-config/*/defconfig"))
    chip = re.search(r"CONFIG_ARCH_CHIP_(STM32\w+|IMXRT\w+|S32K\w+|NRF\w+)=y", dc)
    starts = [l for l in sens.splitlines() if re.search(r"^\s*(if !\s*)?" + IMU_DRV + r"\b.*\bstart\b", l)]
    ch = re.search(r"DIRECT_PWM_OUTPUT_CHANNELS\s+(\d+)", bc); io = "CONFIG_DRIVERS_PX4IO=y" in cfg
    can = 2 if "CONFIG_DRIVERS_UAVCAN=y" in cfg and "CAN2" in dc.upper() else 1 if ("CONFIG_DRIVERS_UAVCAN=y" in cfg or "CYPHAL=y" in cfg) else 0
    rel = f"boards/{vendor}/{board}/default.px4board"
    return dict(px4_vendor=vendor, board=board, mcu=chip.group(1) if chip else "", imu_count=min(len(starts), 3), can_ports=can,
                io_coprocessor=io, heater="CONFIG_DRIVERS_HEATER=y" in cfg, outputs=(int(ch.group(1)) if ch else 0)+(8 if io else 0),
                evidence_url=f"https://github.com/PX4/PX4-Autopilot/blob/{SHA}/{rel}")
pairs = [("matek","h743"),("micoair","h743"),("zenfc","h743"),("ark","fmu-v6s"),("auterion","fmu-v6s"),
         ("ark","fmu-v6x"),("auterion","fmu-v6x"),("cuav","fmu-v6x"),("px4","fmu-v6x"),("ark","fmu-v6xrt"),("agam","fmu-v6xrt"),("px4","fmu-v6xrt")]
X = pd.DataFrame([feat(v, b) for v, b in pairs]); X.to_csv("px4_collision_reparse.csv", index=False); print(X.drop(columns="evidence_url").to_string())
