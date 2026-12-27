import unittest

from trace import checksum, decode, replay, split_stream

C = bytes.fromhex("787817121A0C1A090014CA02E593C0085E639024345A002AEAF80D0A")


class TestTrip(unittest.TestCase):
    def test_packet(self):
        self.assertEqual(checksum(C[2:24]), 0xEAF8)
        self.assertEqual(decode(C), dict(vehicle="Van 07", serial=42, fixUtc="2026-12-26T09:00:20Z",
                                         lat=27, lng=78.002, speedKph=36, headingDeg=90,
                                         satellites=10, valid=True))

    def test_stream(self):
        for i in range(57):
            data = C + C
            self.assertEqual(list(split_stream([data[:i], data[i:]])), [C, C])
        self.assertEqual(list(split_stream(bytes([b]) for b in C)), [C])

    def test_damage(self):
        with self.assertRaises(ValueError):
            list(split_stream([C[:-1]]))
        for i in range(len(C)):
            bad = bytearray(C)
            bad[i] ^= 1
            with self.assertRaises(ValueError):
                decode(bad)

    def test_hemispheres(self):
        data = bytearray(C)
        data[20] ^= 0x0c
        data[24:26] = checksum(data[2:24]).to_bytes(2, "big")
        point = decode(data)
        self.assertEqual((point["lat"], point["lng"]), (-27, -78.002))

    def test_history_and_current(self):
        steps = replay()
        self.assertEqual([s["decision"] for s in steps],
                         ["advance", "advance", "duplicate", "history only", "no fix", "advance"])
        self.assertEqual([s["mapLng"] for s in steps], [78, 78.002, 78.002, 78.002, 78.002, 78.004])
        self.assertEqual([len(s["history"]) for s in steps], [1, 2, 2, 3, 3, 4])
        self.assertEqual([t[11:19] for t in steps[-1]["history"]],
                         ["09:00:00", "09:00:10", "09:00:20", "09:00:40"])


if __name__ == "__main__":
    unittest.main()
