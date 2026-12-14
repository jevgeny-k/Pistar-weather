# Startup, power and firmware investigation

The operator reported recurrent silence and repeater timeout, including after whole-system restarts. The fault remains unresolved. Do not equate an active service, master login, UART submission or modem TX status with audible RF reception.

## Observed before recovery

The current failure occurred after more than ten days of OS uptime and approximately three hours after a scheduled host restart. It is therefore not solely an immediate OS-boot failure. The operator confirmed repeater timeout and that the Pi was powered from a computer USB port.

Repeated `vcgencmd get_throttled` readings returned `0x50005`: current undervoltage and throttling, with historical flags as well. This is a present power fault, not proof that it causes every radio failure. Temperature was approximately 54 C. Historical bits can remain after power improves; inspect current bits 0 and 2 independently. See the [official vcgencmd manual](https://github.com/raspberrypi/utils/blob/master/vcgencmd/vcgencmd.1).

A bounded pre-restart capture contained 111 status queries and 111 replies, no reported overflow/lockout flags, and voice submissions on both slots. Reported free capacities varied between 5 and 28 on slot one and between 2 and 28 on slot two. A short known recording completed through the application while the operator had reported timeout. No listener confirmation of that particular recording was available at capture time. UART responsiveness does not exclude a radio-chip or firmware state fault.

An older retained overflow-triggered capture was also preserved before rearming the recorder. Its 113 status replies reported no modem overflow/lockout, with slot-one capacity fixed at 28 and slot-two capacity between 5 and 28. A host queue overflow is not itself proof of a stuck modem FIFO.

After a host-only restart, the first audition was interrupted by host reconnection and was discarded as a reception test. The repeated recording completed. Its capture contained 110 status replies, no reported modem faults, and 126 slot-one submissions, matching the pre-restart submission count. Unlike the pre-restart window, it also contained 15 received slot-two modem frames and corresponding upstream packets. The operator then confirmed audible playback and working PTT. This establishes immediate recovery, not long-term stability. Undervoltage remained active after restart. An independent supply was not available, so the power comparison remains pending.

## Startup inspection

Only one host process owned the UART. The serial console service was inactive. The relay was ordered before the host, with network-online and DHCP ahead of the relay. The boot timer is a one-shot, not an additional recurring restart loop.

Boot, protected maintenance and manual systemd restart use the same host executable, configuration and factory start/stop script. The factory script's IP wait compares against a single space rather than an empty string, but effective service ordering and successful network login do not establish that condition as the cause. The earliest boot logs were no longer retained. No factory startup script was patched on speculation.

## Firmware candidate, not an established fix

The installed dual-hat firmware identifies as 1.6.1, a 2023 WPSD build with a 14.7456 MHz clock. Upstream [version.h at the inspected revision](https://github.com/g4klx/MMDVM_HS/blob/29ef194ad13dc817abf4b2a12bc3255a98f98a52/version.h) identifies 1.6.5.

[Receiver-reset change #12](https://github.com/g4klx/MMDVM_HS/pull/12), merged November 25, resets receiver state after configuration resets and recalibrates the radio chip. It includes DMR receiver state. The described defect concerns loss of receiver synchronization during configuration; it does not demonstrate a fix for indefinite RF silence or this installation's timeout. The installed fork must be compared before assuming any specific patch is absent.

Do not flash while active undervoltage persists. First establish stable power, then identify the exact board/MCU and recovery method, retain the current configuration and compatible rollback image, and select the duplex 14.7456 MHz target. Follow the [firmware build and upgrade instructions](https://github.com/g4klx/MMDVM_HS#upgrading-firmware). A version number alone is not a board compatibility check.

## Next verification

1. Retain the bounded fault capture before recovery; keep raw evidence private and off the public repository.
2. Compare the same short recording and PTT before and after a host-only restart, including listener confirmation. Wait for actual network reconnection before starting playback.
3. Repeat with an adequate independent supply and short cable, confirming that current undervoltage/throttling bits clear. Do not change several radio settings simultaneously.
4. If recurrence persists with stable power, evaluate a board-matched firmware update and compare the same tests over multiple normal bulletin cycles.

No firmware, frequency, power-level, network subscription or factory startup configuration was changed during this inspection. The existing diagnostic recorder remains bounded and one-shot; it cannot automatically prove RF silence from status replies.

## December 10 follow-up: source comparison and boot ordering

The installed firmware's exact source revision was located in `W0CHP/MMDVM_HS-W0CHP`: `7e1609958ae601913b2ab73054670c1d3f65592e`. It lacks `resetReceivers()` after radio configuration. The newer upstream DMR transmit and receive state-machine files do not contain a newly documented fix for this persistent failure. The receiver-reset change remains a reasonable test candidate, not an established cure.

The locally bundled `hs_dual_hat.bin` is a different, older 1.6.1 build (`20230526`, revision `7ff74ed`), not the installed WPSD build. Local updater metadata also advertises 1.6.1. Consequently a stock local modem upgrade would not install upstream 1.6.5 and must not be presented as that update. Preserve an actual modem readback or a proven matching rollback build before flashing; the bundled image is not an exact backup.

Pi-Star's `/etc/rc.local` invokes `pistar-mmdvmhshatreset boot` on Pi 4. That script toggles the GPIO modem reset pins. Both rc.local and the relay follow network-online, but the host had no dependency on completion of rc.local. The host timer's 30-second startup delay is not an ordering guarantee if rc.local runs slowly. The last retained boot had rc.local complete approximately 27 seconds after boot, so this inspection does not prove that boot suffered the race.

Installed `work/pistar-weather/15-modem-boot-reset-ordering.conf` as `/etc/systemd/system/mmdvmhost.service.d/15-modem-boot-reset-ordering.conf`. It adds only `After=rc-local.service`. Apply this drop-in only to the inspected Pi-Star startup layout, after checking rc.local dependencies for cycles and confirming that its modem-reset invocation exists. It does not introduce another reset or address faults recurring hours after successful startup.

The effective unit graph passed `systemd-analyze verify` (with an unrelated pre-existing Plymouth KillMode warning). After daemon reload, the effective host `After` includes rc-local, the host PID was unchanged, host/relay/timers remained active, radio configuration checksum was unchanged, and the filesystem was restored read-only. Private root-only backups preserve the factory unit, rc.local and configuration checksum. Rollback removes only the added drop-in and reloads systemd. No reboot was performed, so cold-start behavior is still unverified. No firmware was flashed; current undervoltage still reads `0x50005`.

## December 10: authorized firmware trial

Following the operator's instruction to proceed, upstream 1.6.5 was built and installed as a controlled firmware trial. This supersedes the earlier unflashed status; it does not establish a cure for the intermittent fault. Current undervoltage persisted, so power remains an uncontrolled factor in this trial.

The build used upstream revision `29ef194ad13dc817abf4b2a12bc3255a98f98a52`, its pinned STM32F10X_Lib submodule `1debc23063f3942608e2bd62d04d5e1249c47fa3`, and Arm GNU Toolchain 12.3.Rel1 for Windows (GCC 12.3.1). `tools/build_mmdvm_hs_windows.py` reproduces the serial STM32F1 build using the upstream Makefile's flags and `configs/MMDVM_HS_Dual_Hat.h`. It performs no flashing. This target preserves duplex, 14.7456 MHz TCXO, automatic receiver gain and USART1 host selection, and constrains ROM to 64 KiB. MCU clock HSE_VALUE=8 MHz is separate from the radio TCXO frequency.

The official compiler archive was obtained from Arm over HTTPS: `https://developer.arm.com/-/media/Files/downloads/gnu/12.3.rel1/binrel/arm-gnu-toolchain-12.3.rel1-mingw-w64-i686-arm-none-eabi.zip`. Its locally recorded SHA-256 is `d52888bf59c5262ebf3e6b19b9f9e6270ecb60fd218cf81a4e793946e805a654`. This is a local integrity record, not an independently checked publisher signature. Only the required Cortex-M3 compiler components were extracted; a short Windows toolchain path avoids legacy MAX_PATH failures.

The resulting binary is 52,388 bytes, SHA-256 `7154fce8be278d81f062ec7ced0830d4d855cddc7b1fa42cf4d0886fc8f70f84`. ELF sections: text 52,228, data 160, BSS 12,592 bytes. Initial stack is `0x20005000`, reset vector `0x08007c95`; firmware identity and ROM bounds were checked. Newlib nosys linker warnings concern unimplemented standard I/O stubs; the firmware communicates through its existing UART driver. Source changes were limited to selecting the upstream board Config.h and generating GitVersion.h.

Before writing, stm32flash identified device ID `0x0410`, bootloader `0x22`, and successfully read all 131,072 available flash bytes. The dump's vectors and installed revision marker matched expectations. A full exact readback, its checksum, and the live configuration were preserved privately on the Pi; an independently hash-verified copy of the dump was saved on the laptop. Raw dumps can contain hardware identifiers and must not enter this public repository.

Operations held the existing weather/maintenance lock. Watchdog activation, the host timer and diagnostics were paused for writing and restored to their previous active states afterward. The candidate was written with stm32flash verification enabled; byte verification succeeded, followed by hardware reset and host startup. A rollback to the verified original dump was available if the writer returned failure. The filesystem remained read-only except for short private-backup windows.

At 18:38:13 UTC the host identified `MMDVM_HS_Dual_Hat-v1.6.5 20261203 14.7456MHz dual ADF7021 ... GitID #29ef194`; fresh master login followed at 18:38:28. A known short recording completed through the application with 72 packets accepted by the local host. Audible reception and PTT confirmation were requested separately. All existing timers, relay, host and bounded diagnostic recorder were active afterward. No OS reboot, frequency, RF power, talkgroup or voice change accompanied the trial.

Do not run the bundled stock modem updater expecting to preserve this trial: its bundled image remains the older 1.6.1. Cold-start behavior and stability over multiple hours are still unverified. Keep the existing six-hour maintenance interval unless the operator requests a separate change.

## December 14: recent boot and corrupt Python caches

Inspection found approximately two minutes of OS uptime. The radio retained firmware 1.6.5 and the relay was connected. Available post-boot host logs contained no error or queue-overflow entries; these short retained logs cannot establish stability throughout the preceding four days. Current undervoltage remained `0x50005`; temperature was approximately 33 C, with roughly 25 GiB free on the card.

Weather and reminder services had failed on invalid Python bytecode. A scan of 885 Python 3.9 cache files found five invalid entries: `configparser`, `datetime`, `email.feedparser`, `email.header`, and `email._header_value_parser`. Package verification of `libpython3.9-stdlib` passed, and bypassing existing caches allowed imports from the installed sources. This establishes invalid cache data; it does not establish whether the cause was power interruption, storage damage or another fault. No MMC/EXT4 I/O errors were found in the retained kernel messages, which did record undervoltage.

The five cache files were backed up privately and rebuilt atomically from the unchanged, package-verified source files. Normal imports then passed as the service user. The missing RAM-only weather lock was recreated as that user, without truncating an existing lock. The bounded diagnostic recorder was restarted and confirmed armed. Failed application unit states were cleared for the next scheduled runs.

The installed reminder passed two real native codec checks with RF disabled. Fresh weather preparation also completed successfully as the service user, without transmission. The root filesystem was restored read-only. No host reset, firmware flash, voice change, schedule change or extra RF test was performed during this repair. Audible reception and long-term radio stability are not established by these checks.
