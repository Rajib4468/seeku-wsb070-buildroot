# Seeku WSB070-16M Hardware & Bring-Up Findings

## 1. Target Hardware (Verified)
- **HMI Model:** Seeku `WSB070-16M` (7-inch)
- **Main Board:** `AMTC070W124-L800X480R, V1.01` (`7" 103 MAIN BOARD`)
- **SoC:** Allwinner `F103s` QFN-88 (`AWUSBFEX soc=00001663(F1C100s)`)
- **Internal SPI NOR Flash:** Eon (`1Ch`, model `71h`), `16,777,216` bytes (16 MB) — *not* overwritten; full read-only backup saved locally at `backup/factory_spi_backup.bin` (SHA-256 prefix `b1dcf7487c0c4373`).
- **I/O Board:** `LCD-IOBOARD V1.0` (`2025-12-17`) with 24 V DC input, `GATEMODE GM3232E` RS-232 (`TX / RX / GND`), USB port, microSD slot, CR2032 RTC battery, and buzzer.

## 2. Boot & USB Enumeration Findings
- **Factory SPI NOR Boot (no microSD):** Boots Seeku's bare-metal/RTOS firmware (`eGON.BT0` at `0x0`, main application at `0x2000`). USB enumerates as `libusb-win32 devices` -> `Smart Control Device` (`USB\VID_7365&PID_616C`).
- **SD-First Boot Confirmed:** Writing a valid `eGON.BT0` image at the `8 KiB` (`8192` bytes) raw offset on microSD overrides internal SPI NOR flash.
- **USB FEL Mode Unlocked (Zero Soldering):** Booting `phase2_fel_sdboot/fel-sdboot.sunxi` from microSD jumps to BootROM FEL (`0xFFFF0020` / `0x00000020`) and enumerates `USB\VID_1F3A&PID_EFE8` (bound to `WinUSB` via Zadig).

## 3. Pinout & Peripheral Findings (from `factory_spi_backup.bin`)
- **LCD Data/Sync:** `PD0..PD21` (`0x01C2086C`, mux 2 = RGB666)
- **LCD Reset / Enable:** `PE9` (`0x01C20890`, pin 9 output, toggled High -> Low -> High)
- **LCD Backlight:** `PWM0` on `PE12` (`0x01C20890`, pin 12, mux 4) + `PE5` (`0x01C20890`, pin 5 output)
- **UARTs Initialized:** `UART0` (`0x01C25000`) and `UART2` (`0x01C25800`)
- **Touchscreen:** `TPADC` (`0x01C24800`, 4-wire resistive)
- **USB OTG:** `0x01C13000`

## 4. Buildroot 6.1 Status & Next Steps
- **Why the first `sdcard.img` had no display/USB:** Mainline Linux `v6.1` `suniv-f1c100s.dtsi` only includes `spi0`, `spi1`, `mmc0`, `mmc1`, `ccu`, `intc`, `pio`, `wdt`, and `uart0..2`—it does not yet include `suniv` display engine (`be0`/`tcon0`), `pwm`, `tpadc`, or `usb_otg` nodes.
- **Next Steps:**
  1. *(Optional quick RAM test)* Use Zig 0.13.0 + `sunxi-fel` to light up `PE5`, `PE9`, `PE12` (PWM0), and the 800×480 RGB panel directly in RAM.
  2. Update `br2-external` to use a `suniv`-enabled Linux 6.1 kernel + custom `seeku-wsb070.dts` (`PE5`/`PE9`/`PE12`, 800×480 panel, `tpadc`, `usb_otg` `peripheral` mode), rebuild via GitHub Actions, and run custom Zig + LVGL UI binaries (`/boot/hmi_app`).

