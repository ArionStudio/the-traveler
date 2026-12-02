"""Execute matched StrChar and ANSI Chr instructions. VM/string allocation are stubbed."""
from pathlib import Path
import hashlib, struct, pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_R8, UC_X86_REG_RSP, UC_X86_REG_RAX, UC_X86_REG_RIP
EXE = Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/startup-hang-minidump-5176/editor.exe')
PAGES = {0x143bff000: '5441adea3dab6a7d8e840f55a28fac5246feedb7c6b51300318de6253cea359c',
         0x1439e1000: '86021421d13d18ae7a200ccf94487dd5c42cfc67193e372dce1c61cc7eadb400'}
def character(number):
    pe = pefile.PE(str(EXE), fast_load=True)
    u = Uc(UC_ARCH_X86, UC_MODE_64)
    for address, pin in PAGES.items():
        raw = pe.get_data(address - 0x140000000, 4096)
        assert hashlib.sha256(raw).hexdigest() == pin
        u.mem_map(address, 4096); u.mem_write(address, raw)
    for address in (0x143b05000, 0x145d0d000, 0x1439e6000, 0x145d0c000, 0x1404c0000, 0x1439df000, 0x4000000, 0x5000000, 0x6000000, 0x7000000, 0x9000000): u.mem_map(address, 4096)
    u.mem_write(0x7000f00, struct.pack('<Q', 0x9000000))
    u.reg_write(UC_X86_REG_RSP, 0x7000f00); u.reg_write(UC_X86_REG_RDX, 0x4000000); u.reg_write(UC_X86_REG_R8, 0x6000000)
    observed = []
    stubs = {0x143b05af0, 0x145d0d740, 0x1439e65a0, 0x145d0cb80, 0x1404c05f0, 0x1439dfec0}
    def hook(uc, address, size, data):
        if address == 0x1439e18a0: observed.append('native_ansi_chr')
        if address not in stubs: return
        c, d, z = [uc.reg_read(r) for r in (UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_R8)]
        result = 0
        if address == 0x143b05af0: uc.mem_write(z, struct.pack('<i', number))
        elif address == 0x145d0d740:
            while bytes(uc.mem_read(c + result, 1)) != b'\0':
                result += 1
                assert result <= 1
        elif address == 0x1439e65a0: uc.mem_write(c, struct.pack('<QI', 0x5000000, d)); result = c
        elif address == 0x145d0cb80: uc.mem_write(c, bytes(uc.mem_read(d, z))); result = c
        elif address == 0x1404c05f0: uc.mem_write(c, bytes(uc.mem_read(d, 12))); result = c
        sp = uc.reg_read(UC_X86_REG_RSP); ret = struct.unpack('<Q', bytes(uc.mem_read(sp, 8)))[0]
        uc.reg_write(UC_X86_REG_RAX, result); uc.reg_write(UC_X86_REG_RSP, sp + 8); uc.reg_write(UC_X86_REG_RIP, ret)
    u.hook_add(UC_HOOK_CODE, hook)
    u.emu_start(0x143bff370, 0x9000000, count=3000)
    ptr, length = struct.unpack('<QI', bytes(u.mem_read(0x6000000, 12)))
    assert observed == ['native_ansi_chr']
    return bytes(u.mem_read(ptr, length - 1)) if ptr else b''
if __name__ == '__main__':
    assert hashlib.sha256(EXE.read_bytes()).hexdigest() == '422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46'
    for n in [-1, *range(32)]: assert character(n) == b' '
    for n in [*range(1, 32), 32, 34, 92]: assert character(256 + n) == bytes([n])
    assert character(256) == b''
    assert character(28450) == b'"' and character(23383) == b'W'
    print('PASS matched native StrChar clamp and ANSI Chr instructions: 70 inputs; VM/allocator/strlen/memcpy/move/destructor boundaries stubbed; no Windows')
