# RC Collector — MicroPython script for RP2040-PiZero
# Reads OBS lines from T114 RPTR via UART, buffers observations.
#
# Hardware: RP2040-PiZero
#   UART0 TX -> GP0  -> T114 RX (hardware UART pin)
#   UART0 RX <- GP1  <- T114 TX (hardware UART pin)
#
# Serial protocol (T114 → RP2040):
#   OBS|ADV|<pubkey_hex32>|<rssi>|<snr>|<uptime_s>|<name>|<lat>|<lon>  — advert
#   OBS|RX|<pkt_hash_hex4>|<rssi>|<snr>|<uptime_s>                      — coverage
#   OMCOLLECT                                                             — trigger relay
#   OMCOUNT                                                               — report buffer count
#   RC alive | uptime=<s>s                                               — heartbeat (ignored)
#
# Serial protocol (RP2040 → T114):
#   RELAY|OMCOLLECT_START|<id>|<count>\r              — start of relay burst
#   RELAY|OBS|<type>|<id>|<rssi>|<snr>|<ts>\r        — one buffered observation
#   RELAY|OMCOLLECT_END\r                             — end of relay burst (T114 clears ctx)

import time
from machine import UART, Pin

# ── Config ─────────────────────────────────────────────────────────────────────
UART_ID       = 0
UART_TX_PIN   = 0       # GP0
UART_RX_PIN   = 1       # GP1
UART_BAUD     = 115200
BUFFER_SIZE   = 200     # max observations in ring buffer
COLLECTOR_ID  = "RC1"   # identifies this unit in OM
RELAY_INTERVAL_MS = 3000 # pace mesh DMs from T114 back to OM
RELAY_RETRY_MS = 1200    # repeat control markers after the T114 has time to queue them

# ── Ring buffer ────────────────────────────────────────────────────────────────
# Each entry: raw OBS line as received from T114
_buf   = []
_stats = {'adv': 0, 'rx': 0, 'dropped': 0, 'parse_err': 0}

def _buf_add(line):
    if len(_buf) >= BUFFER_SIZE:
        _buf.pop(0)
        _stats['dropped'] += 1
    _buf.append(line)

# ── Parser ─────────────────────────────────────────────────────────────────────
def parse_obs(line):
    """Return True if line is a valid OBS entry worth buffering."""
    try:
        parts = line.split('|')
        if len(parts) < 6 or parts[0] != 'OBS':
            return False
        if parts[1] not in ('ADV', 'RX', 'ANON', 'PEER'):
            return False
        float(parts[3]); float(parts[4])  # rssi, snr must be numeric
        return True
    except Exception:
        return False

def decode_line(raw):
    """Decode one UART line using MicroPython-compatible APIs."""
    raw = raw.strip()
    if not raw:
        return ''
    try:
        return raw.decode('utf-8').strip()
    except UnicodeError:
        return ''.join(chr(b) if 32 <= b < 127 else '' for b in raw).strip()

# ── Stats / dump ───────────────────────────────────────────────────────────────
def dump_stats():
    print("RC stats: buf={} adv={} rx={} dropped={} err={}".format(
        len(_buf), _stats['adv'], _stats['rx'], _stats['dropped'], _stats['parse_err']))

# ── DM delivery via RELAY| protocol ───────────────────────────────────────────
def relay_line(uart, payload, repeat=1, gap_ms=RELAY_RETRY_MS):
    data = ("RELAY|" + payload + "\r\n").encode()
    for i in range(repeat):
        uart.write(data)
        if i + 1 < repeat:
            time.sleep_ms(gap_ms)

def deliver_relay(uart):
    entries = list(_buf)  # snapshot
    _buf.clear()           # clear before sending — new obs continue accumulating cleanly
    _stats['adv'] = 0
    _stats['rx'] = 0
    print("RELAY: {} entries".format(len(entries)))
    relay_line(uart, "OMCOLLECT_START|{}|{}".format(COLLECTOR_ID, len(entries)), repeat=2)
    time.sleep_ms(RELAY_INTERVAL_MS)
    for line in entries:
        relay_line(uart, line)
        time.sleep_ms(RELAY_INTERVAL_MS)
    relay_line(uart, "OMCOLLECT_END", repeat=2)

# ── Main loop ──────────────────────────────────────────────────────────────────
def main():
    uart = UART(UART_ID, baudrate=UART_BAUD,
                tx=Pin(UART_TX_PIN), rx=Pin(UART_RX_PIN))

    print("RC collector ready | buf_size={} id={}".format(BUFFER_SIZE, COLLECTOR_ID))

    line_buf = b''
    last_stats = time.ticks_ms()

    while True:
        # Read available bytes
        if uart.any():
            chunk = uart.read(256)
            if chunk:
                line_buf += chunk
                while b'\n' in line_buf:
                    raw, line_buf = line_buf.split(b'\n', 1)
                    line = decode_line(raw)

                    if line.startswith('OBS|'):
                        if parse_obs(line):
                            _buf_add(line)
                            obs_type = line.split('|')[1] if '|' in line else ''
                            if obs_type == 'ADV':
                                _stats['adv'] += 1
                            else:
                                _stats['rx'] += 1
                        else:
                            _stats['parse_err'] += 1

                    elif line == 'OMCOLLECT':
                        deliver_relay(uart)

                    elif line == 'OMCOUNT':
                        print("OMCOUNT request | count={}".format(len(_buf)))
                        time.sleep_ms(300)
                        print("OMCOUNT send result")
                        relay_line(uart, "OMCOUNT_RESULT|{}|{}".format(COLLECTOR_ID, len(_buf)), repeat=2)
                        time.sleep_ms(RELAY_RETRY_MS)
                        print("OMCOUNT send end")
                        relay_line(uart, "OMCOLLECT_END", repeat=2)

        # Print stats every 60s
        if time.ticks_diff(time.ticks_ms(), last_stats) > 60_000:
            dump_stats()
            last_stats = time.ticks_ms()

        time.sleep_ms(10)

main()
