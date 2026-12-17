# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ESP32-based IoT control system for industrial dual stepper motor management ("Corte de Bobinas" = Bobbin Cutting). Controls two synchronized stepper motors via a web interface with real-time position feedback, OTA updates, and persistent configuration.

## Build & Upload Commands

This project uses **PlatformIO**. Run commands from the project root.

```bash
# Build
platformio run

# Upload via USB (COM3)
platformio run --target upload

# Upload via OTA (WiFi, target IP: 192.168.1.100, static IP set in config.h)
platformio run --env esp32dev-ota --target upload

# Upload filesystem (web UI to LittleFS)
platformio run --target uploadfs

# Monitor serial output
platformio device monitor

# Build + upload in one step
platformio run --target upload && platformio device monitor
```

## Architecture

### Key Files

| File | Role |
|------|------|
| `src/main.cpp` | Entry point: WiFi, HTTP REST API, WebSocket server, button handling |
| `src/motor_logic.cpp` | Motor state machines, hardware timer ISRs, homing sequences |
| `include/config.h` | GPIO pin assignments, WiFi credentials, step resolutions, state enums |
| `include/motor_logic.h` | Public API declarations for motor control |
| `data/index.html` | Single-page web UI served from LittleFS |
| `src/hmi.cpp` | Nextion HMI on UART2 (J6): non-blocking line parser (`START`, `J1F`/`K1`/`J1S`, `SET D1=..`) and change-only `obj.txt=` updates. Protocol and Nextion Editor setup in `docs/nextion.md` |
| `include/app.h` | Actions shared by buttons, web and HMI (`requestEmergencyStop`, `setAcMotor`, `applySetting`, `saveMemory`/`loadMemory`), implemented in `main.cpp` |
| `platformio.ini` | Build config, board: `esp32dev`, dependencies |
| `hardware/pcb/pcb_layout.py` | Single-sided PCB for **laser engraving** (inches, 0.05" grid): parts, nets, routed tracks. `geometria.py` builds isolation channels, `verificar.py` checks clearance + raster connectivity, `generar_pcb.py` writes DXF (espejado/normal), 2:1 assembly PDF, PNG and schematic to `hardware/pcb/salida/` |

### Motor Control Architecture

Motor control is **interrupt-driven** using ESP32 hardware timers:
- Each motor has its own timer ISR that generates STEP pulses
- State machines track motor phases (IDLE, RUNNING, HOMING, HOMING_BACKOFF, HOMING_FINE, PAUSE_AT_END, WAIT_SYNC_*, etc.)
- Synchronization between motors is handled by `checkSync()` — each motor waits at WAIT_SYNC_END / WAIT_SYNC_START before proceeding
- Homing is three-phase: fast approach → backoff → slow fine search. The ISR only accepts a limit hit after `LIMIT_FILTER_SAMPLES` consecutive active reads (no steps while confirming), and the backoff needs the switch released for `LIMIT_RELEASE_MS`. Both limits are NC to GND (active HIGH); limit 2 used to be NO, and motor noise on the weak internal pull-up faked hits

**Step resolutions** (defined in `config.h`):
- Both CL42T at 6400 PPR (scale these and `HOMING_BACKOFF_STEPS_*` if the DIP PPR changes)
- Motor 1: 32512 steps/unit (5 mm/rev screw)
- Motor 2: 2156.018 steps/unit (rack, 16T module-1.5 pinion)

### Web Interface & API

The async web server (`ESPAsyncWebServer`) handles REST endpoints and a WebSocket at `/ws` that streams position updates every 100ms.

REST endpoints follow the pattern `/action[motor]` — e.g., `/startboth`, `/stopboth`, `/homing`, `/homingmotor2`, `/speed1`, `/speed2`, `/moveby1`, `/moveby2`, `/movefast1`, `/stopfast1`, `/setretract1`, `/saveMem`, `/loadMem`, `/getsettings`.

HTTP handlers run on the AsyncTCP task, so motion endpoints only enqueue a `Command` (FreeRTOS queue in `main.cpp`); `loop()` executes them via the API in `motor_logic.h`. Emergency stop sets `emergencyStop` immediately and is applied after the queue so it always wins. It disables driver 1 but keeps driver 2 enabled (holding torque, no pulses): motor 2's actuator has a return spring that would back-drive the unpowered shaft and lose the zero. Motion commands are ignored unless the motor is `IDLE` (START while running does nothing). Physical buttons: START (GPIO16), STOP (GPIO17), EMERGENCY (GPIO18), HOME both motors (GPIO19), AC motor toggle (GPIO5); START and HOME are ignored unless both motors are IDLE. Hold-to-move (`/movefast*`) needs `/keepfast*` every 250 ms or the firmware stops after 1 s.

Persistent settings (dist, retract, speed, delays) go through `applySetting()` so web, HMI and memories share validation and NVS keys. `hmiLoop()` runs in `loop()` and must never block (no waiting for Nextion replies; TX limited to 400 B per 100 ms).

The web UI (`data/index.html`) is pure HTML/CSS/JS — no build step needed. After editing it, re-upload the filesystem with `uploadfs`.

### Hardware / PCB

Both motors use external CL42T closed-loop drivers (signals go through one ULN2803 to their optocouplers, common-anode +5V; GPIO HIGH = opto on; channels 8..2 follow the ESP32 pin order so the traces run straight: 8-6 motor 1 → J1, 5-3 motor 2 → J2, 2 SSR → J7). Direction per motor is set by `DIR1_FORWARD_LEVEL`/`DIR2_FORWARD_LEVEL` in `config.h`. Pin numbers in `config.h` are tied to the PCB routing: M1 = GPIO32/33/25 (DIR/PUL/ENA), M2 = 26/27/14 (DIR/PUL/ENA), limits 23/22, buttons 19/18/17/16, AC-motor button 5, Nextion HMI on J6 (UART2: RX GPIO4, TX GPIO15). A 110 VAC motor is switched by an external SSR: GPIO12 → ULN2803 channel 2 → J7 SSR- (SSR+ on +5V); each AC-button press toggles it and any emergency stop turns it off. **Whenever a pin or hardware part changes, also update `PINOUT` and the `T(...)` routes in `hardware/pcb/pcb_layout.py` and regenerate** with `hardware/pcb/.venv/Scripts/python.exe hardware/pcb/generar_pcb.py` (venv with shapely/ezdxf/numpy/scipy/matplotlib, gitignored; recreate per hardware/pcb/README.md — no system Python on this machine). It refuses to write outputs if verification fails. Rules: 0.03" isolation, 0.04" edge, no wire jumpers. Board V5 (3.81" × 3.55", fits the 100 × 100 mm laser area): ESP32 38-pin with rows 0.9" apart, LM2596S module soldered on the board (24 V from J3 → 5.1 V for everything, ESP32 through D1 so USB is not needed); GND runs around the outer edge and 5V inside it so they never cross. The module hole spacing `MOD_DX`/`MOD_DY` is the typical one and must be measured on the real module.

### Persistent Storage

- **Preferences** (NVS): stores motor speeds, distances, delay timings
- **Memory slots**: 3 user-saveable presets via `/saveMem` and `/loadMem`
- **Cycle retract** (`ret1`/`ret2`): the cycle runs from zero to `dist`, then oscillates between `dist - retract` and `dist`; 0 (or ≥ dist) returns all the way to zero. STOP always returns to zero (the calibration point)
- **LittleFS**: hosts the web UI files

### Connectivity

- WiFi credentials live in `include/secrets.h` (gitignored); copy `include/secrets.example.h` to create it
- OTA hostname and IP target are in `platformio.ini` (`[env:esp32dev-ota]`)
- WebSocket endpoint: `ws://<device-ip>/ws`
