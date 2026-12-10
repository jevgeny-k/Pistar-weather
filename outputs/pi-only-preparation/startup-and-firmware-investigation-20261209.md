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
