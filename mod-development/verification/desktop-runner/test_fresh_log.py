"""Actual FreshLog cursor behavior over bounded, fallible SFTP boundaries."""
import io
from types import SimpleNamespace
import unittest

import paramiko
from lifecycle import FreshLog, LifecycleError


def cursor(log):
    return log.offset, log.head, log.head_length, log.partial, log.generation


class RemoteFile(io.BytesIO):
    def __init__(self, remote):
        super().__init__(remote.data)
        self.remote = remote

    def stat(self):
        return SimpleNamespace(st_size=len(self.getbuffer()))

    def read(self, length=-1):
        self.remote.direct_reads.append(length)
        return super().read(length)

    def readv(self, chunks):
        self.remote.batches.append(list(chunks))
        data = self.getvalue()
        for index, (offset, length) in enumerate(chunks):
            if self.remote.hook:
                self.remote.hook(index)
            block = data[offset:offset + length]
            if self.remote.short and index == 0:
                block = block[:-1]
            yield block
        if self.remote.extra:
            yield b"extra"


class ParamikoReadvFile(RemoteFile):
    """Run installed Paramiko's scheduling method, mock only wire/buffer access."""
    readv = paramiko.SFTPFile.readv
    MAX_REQUEST_SIZE = paramiko.SFTPFile.MAX_REQUEST_SIZE

    def __init__(self, remote):
        super().__init__(remote)
        self.sftp = SimpleNamespace(_log=lambda *args: None)
        self.handle = b"test"

    def _data_in_prefetch_requests(self, *args): return False
    def _data_in_prefetch_buffers(self, *args): return None
    def _start_prefetch(self, chunks):
        self.remote.batches.append(list(chunks))


class Remote:
    def __init__(self, file_type=RemoteFile):
        self.data = b"H" * 128 + b"\n"
        self.file_type = file_type
        self.batches, self.direct_reads = [], []
        self.short = self.extra = False
        self.hook = None

    def open(self, path, mode):
        assert mode == "rb"
        return self.file_type(self)


class FreshLogTests(unittest.TestCase):
    def setUp(self):
        self.remote = Remote()
        self.log = FreshLog(SimpleNamespace(sftp=self.remote), "private.log")
        self.log.checkpoint()
        self.remote.direct_reads.clear()

    def test_payload_is_pipelined_and_each_read_stays_within_existing_budget(self):
        self.remote.data += b"x\n" * 140000
        start = self.log.offset
        self.assertEqual(len(self.log.read()), 131072)
        self.assertEqual(self.log.offset, start + 262144)
        self.assertEqual(len(self.remote.batches), 1)
        batch = self.remote.batches[0]
        self.assertEqual(len(batch), 8)
        self.assertEqual(batch, [(start + n * 32768, 32768) for n in range(8)])
        self.assertTrue(all(length <= 128 for length in self.remote.direct_reads))
        self.assertEqual(len(self.log.read()), 8928)
        self.assertEqual(self.log.offset, len(self.remote.data))

    def test_installed_paramiko_readv_schedules_the_entire_bounded_batch(self):
        self.remote.file_type = ParamikoReadvFile
        self.remote.data += b"x\n" * 140000
        self.assertEqual(len(self.log.read()), 131072)
        self.assertEqual(len(self.remote.batches), 1)
        self.assertEqual(len(self.remote.batches[0]), 8)

    def test_partial_utf8_line_spanning_transfer_budget_and_restore(self):
        prefix = b"a" * (262144 - 1)
        self.remote.data += prefix + b"\xc5"
        self.assertEqual(self.log.read(), [])
        saved = cursor(self.log)
        replacement = FreshLog(SimpleNamespace(sftp=self.remote), "private.log")
        replacement.offset, replacement.head, replacement.head_length, replacement.partial, replacement.generation = saved
        self.remote.data += b"\xbc\r\nlast\n"
        self.assertEqual(replacement.read(), [prefix.decode() + "ż", "last"])
        self.assertEqual(replacement.partial, b"")

    def test_read_failure_after_one_block_never_commits_cursor_or_partial(self):
        self.remote.data += b"pending"
        self.log.read()
        before = cursor(self.log)
        self.remote.data += b"x" * 70000
        def fail(index):
            if index == 1: raise EOFError("lost read acknowledgement")
        self.remote.hook = fail
        with self.assertRaises(EOFError): self.log.read()
        self.assertEqual(cursor(self.log), before)
        self.remote.hook = None
        self.remote.data += b"\n"
        self.assertEqual(self.log.read(), ["pending" + "x" * 70000])

    def test_short_or_extra_blocks_reject_without_accepting_any_bytes(self):
        self.remote.data += b"next\n"
        before = cursor(self.log)
        for flag in ("short", "extra"):
            with self.subTest(flag=flag):
                setattr(self.remote, flag, True)
                with self.assertRaises(LifecycleError): self.log.read()
                self.assertEqual(cursor(self.log), before)
                setattr(self.remote, flag, False)

    def test_replaced_path_after_prefetch_rejects_old_handle_bytes(self):
        self.remote.data += b"next\n" * 8000
        before = cursor(self.log)
        self.remote.hook = lambda index: setattr(self.remote, "data", b"N" * len(self.remote.data)) if index == 0 else None
        with self.assertRaisesRegex(LifecycleError, "changed"): self.log.read()
        self.assertEqual(cursor(self.log), before)
        self.remote.hook = None
        self.remote.data = b"new\n"
        self.assertEqual(self.log.read(), ["new"])
        self.assertEqual(self.log.generation, before[-1] + 1)

    def test_truncated_path_mid_read_rejects_and_does_not_adopt_rotation(self):
        self.remote.data += b"next\n"
        before = cursor(self.log)
        self.remote.hook = lambda index: setattr(self.remote, "data", self.remote.data[:129])
        with self.assertRaisesRegex(LifecycleError, "changed"): self.log.read()
        self.assertEqual(cursor(self.log), before)

    def test_appended_bytes_during_prefetch_are_left_for_the_next_read(self):
        self.remote.data += b"first\n"
        self.remote.hook = lambda index: setattr(self.remote, "data", self.remote.data + b"second\n")
        self.assertEqual(self.log.read(), ["first"])
        self.remote.hook = None
        self.assertEqual(self.log.read(), ["second"])

    def test_rotation_read_failure_keeps_original_generation_and_header(self):
        before = cursor(self.log)
        self.remote.data = b"new\n"
        self.remote.short = True
        with self.assertRaises(LifecycleError): self.log.read()
        self.assertEqual(cursor(self.log), before)
        self.remote.short = False
        self.assertEqual(self.log.read(), ["new"])
        self.assertEqual(self.log.generation, before[-1] + 1)

    def test_checkpoint_short_read_preserves_prior_cursor(self):
        before = cursor(self.log)
        class ShortHeader(RemoteFile):
            def read(self, length=-1): return super().read(max(0, length - 1))
        self.remote.file_type = ShortHeader
        self.remote.data = b"changed\n"
        with self.assertRaises(LifecycleError): self.log.checkpoint()
        self.assertEqual(cursor(self.log), before)

    def test_unknown_postread_confirmation_keeps_all_cursor_fields(self):
        self.remote.data += b"partial"
        self.log.read()
        before = cursor(self.log)
        self.remote.data += b"\nnext\n"
        original = self.remote.open
        opens = []
        def unknown(path, mode):
            opens.append(path)
            if len(opens) == 2: raise TimeoutError("confirmation unavailable")
            return original(path, mode)
        self.remote.open = unknown
        with self.assertRaises(TimeoutError): self.log.read()
        self.assertEqual(cursor(self.log), before)
        self.remote.open = original
        self.assertEqual(self.log.read(), ["partial", "next"])

    def test_transport_without_readv_retains_bounded_compatible_line_semantics(self):
        class PlainFile(RemoteFile): readv = None
        self.remote.file_type = PlainFile
        self.remote.data += "ż\r\nlast".encode("utf-8")
        self.assertEqual(self.log.read(), ["ż"])
        self.assertEqual(self.log.partial, b"last")
        self.assertFalse(self.remote.batches)

    def test_empty_read_does_not_prefetch_or_create_a_confirmation_round_trip(self):
        opens = []
        original = self.remote.open
        def observed(path, mode):
            opens.append(path)
            return original(path, mode)
        self.remote.open = observed
        before = cursor(self.log)
        self.assertEqual(self.log.read(), [])
        self.assertEqual(cursor(self.log), before)
        self.assertEqual(len(opens), 1)
        self.assertFalse(self.remote.batches)


if __name__ == "__main__": unittest.main()
