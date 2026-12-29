"""Open VTS Technical Labs B01. Check the supplied offline examples, never a live device.
Python 3.10+. Uses only the standard library. Deliberately limited to these profiles.
"""
import json
from pathlib import Path


def require(condition, cause):
    if not condition:
        raise ValueError(cause)


def crc(data, poly, seed=0, final=0):
    """Reflected bit-at-a-time CRC. Wire values here are stored big-endian."""
    reg = seed
    for value in data:
        reg ^= value
        for _ in range(8):
            reg = (reg >> 1) ^ (poly if reg & 1 else 0)
    return reg ^ final


def number(data):
    return int.from_bytes(data, "big")


def gt06(packet):
    require(len(packet) >= 10 and packet[:2] == bytes.fromhex("78 78"), "GT06 start")
    require(packet[2] + 5 == len(packet), "GT06 length")
    require(packet[3] == 1 and packet[-2:] == bytes((13, 10)), "GT06 type or end")
    require(crc(packet[2:-4], 0x8408, 0xFFFF, 0xFFFF) == number(packet[-4:-2]), "GT06 CRC")
    return packet[4:-6], number(packet[-6:-4])


def gt_pair(tx, rx):
    data, serial = gt06(tx)
    payload, echo = gt06(rx)
    require(len(data) in (8, 10) and data[:8] == bytes.fromhex("0000000000000042"), "GT06 lab ID")
    require(data[8:] in (b"", bytes((0, 1))), "GT06 variant")
    require(not payload and echo == serial, "GT06 echo")
    return serial


def gt_stream(data, reads):
    """Consume consecutive short frames at a known start. No resynchronization."""
    offset, result, steps = 0, [], []
    tail = b""
    for size in reads:
        require(size > 0 and offset + size <= len(data), "read plan")
        tail += data[offset:offset + size]
        offset += size
        count = 0
        while len(tail) >= 3:
            require(tail.startswith(bytes.fromhex("78 78")), "GT06 stream start")
            end = 5 + tail[2]
            if len(tail) < end:
                break
            frame, tail = tail[:end], tail[end:]
            gt06(frame)
            result.append(frame)
            count += 1
        steps.append((count, len(tail)))
    require(not tail and offset == len(data), "incomplete stream")
    return result, steps


def avl(identity, accept, packet, response):
    require(number(identity[:2]) == 15 and identity[2:] == b"000000000000042", "Teltonika ID")
    require(accept == bytes([1]), "Teltonika IMEI answer")
    require(len(packet) == 45 and packet[:4] == bytes(4), "AVL envelope")
    field = packet[8:-4]
    require(number(packet[4:8]) == len(field) == 33 and field[0] == 8, "Codec 8 length or ID")
    require(crc(field, 0xA001) == number(packet[-4:]), "AVL CRC")
    require(field[1] == field[-1] == 1, "AVL counts")
    record = field[2:-1]
    require(number(record[:8]) == 1704067200000 and record[8:] == bytes(22), "lab record")
    require(len(response) == 4 and number(response) == field[1], "AVL response count")


def jt(packet):
    require(len(packet) >= 3 and packet[0] == packet[-1] == 0x7E, "JT flags")
    raw = bytearray()
    escaped = False
    for octet in packet[1:-1]:
        if escaped:
            require(octet in (1, 2), "JT escape")
            raw.append(0x7C + octet)
            escaped = False
        elif octet == 0x7D:
            escaped = True
        else:
            require(octet != 0x7E, "JT internal flag")
            raw.append(octet)
    require(not escaped and len(raw) >= 18, "JT incomplete")
    check = 0
    for octet in raw:
        check ^= octet
    require(check == 0, "JT checksum")
    attrs = number(raw[2:4])
    require(attrs & 0xFC00 == 0x4000 and raw[4] == 1, "JT versioned clear header")
    require(attrs & 0x03FF == len(raw) - 18, "JT length")
    require(raw[5:15] == bytes.fromhex("00000000000000000042"), "JT lab ID")
    return number(raw[:2]), number(raw[15:17]), bytes(raw[17:-1])


def jt_pair(heartbeat, response):
    message, original, data = jt(heartbeat)
    kind, own, body = jt(response)
    require(message == 2 and data == b"", "JT heartbeat")
    require(kind == 0x8001 and len(body) == 5 and body[4] == 0, "JT response")
    require(number(body[:2]) == original and number(body[2:4]) == message, "JT reference")
    return original, own


def reject(cause, fn, *args):
    try:
        fn(*args)
    except ValueError as failure:
        require(str(failure) == cause, "unexpected rejection: " + str(failure))
        print("REJECT", cause)
        return
    raise ValueError("negative control passed: " + cause)


def main():
    src = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))

    def get(group, *keys):
        return [bytes.fromhex(src[group][k]) for k in keys]

    # Independent check values for CRC-16/IBM-SDLC and CRC-16/ARC.
    require(crc(b"123456789", 0x8408, 0xFFFF, 0xFFFF) == 0x906E, "GT check vector")
    require(crc(b"123456789", 0xA001) == 0xBB3D, "AVL check vector")
    a, ar, b, br = get("gt06", "login", "reply", "longer", "nextReply")
    require((len(a), len(b)) == (18, 20), "GT06 examples")
    require((gt_pair(a, ar), gt_pair(b, br)) == (42, 43), "GT06 pairs")
    stream = a + b
    frames, steps = gt_stream(stream, src["gt06"]["reads"])
    require(frames == [a, b] and steps == [(0, 7), (1, 4), (1, 0)], "read boundaries")
    for cut in range(1, len(stream)):
        require(gt_stream(stream, [cut, len(stream) - cut])[0] == frames, "split")
    for sizes in ([len(stream)], [1] * len(stream)):
        require(gt_stream(stream, sizes)[0] == frames, "chunking")
    print("GT06 | 18 + 20 bytes | serials 002A, 002B | all 37 two-read splits OK")
    print("Per read (completed frames, buffered bytes):", steps)
    imei, accept, pkt, count = get("teltonika", "identity", "accept", "codec8", "count")
    avl(imei, accept, pkt, count)
    print("Teltonika | 17-byte identity -> 01 | 45-byte Codec 8 -> 00000001")
    hb, reply, other = get("jt808", "heartbeat", "response", "otherSerial")
    require(jt_pair(hb, reply) == (126, 9), "JT serials")
    print("JT/T 808-2019 | 0002 -> 8001 | own 0009 | reference 007E 0002 | result 00")
    reject("GT06 length", gt06, b[:18])
    reject("GT06 CRC", gt06, a[:4] + bytes([1]) + a[5:])
    reject("GT06 echo", gt_pair, a, br)
    reject("AVL response count", avl, imei, accept, pkt, accept)
    reject("AVL response count", avl, imei, accept, pkt, bytes(4))
    reject("JT reference", jt_pair, hb, other)
    reject("JT escape", jt, hb.replace(bytes((125, 2)), bytes((125, 3))))
    print("PASS | 3 families, 7 negative controls | offline synthetic examples only")


if __name__ == "__main__":
    main()
