import struct
import sys
from pathlib import Path

BOOT0_MAGIC = b"eGON.BT0"
BROM_STAMP_VALUE = 0x5F0A6C39
SPL_SIGNATURE = b"SPL" + bytes([0x02])  # SPL_HEADER_VERSION (0, 2)
HEADER_SIZE = 96  # sizeof(struct boot_file_head) in U-Boot sunxi_image.h (multiple of 32)
BLOCK_SIZE = 0x2000  # 8192 bytes, matching mksunxiboot

def build_sunxi_image(code: bytes, out_path: Path) -> None:
    total_unaligned = HEADER_SIZE + len(code)
    total_len = ((total_unaligned + BLOCK_SIZE - 1) // BLOCK_SIZE) * BLOCK_SIZE
    buf = bytearray(total_len)

    # b_instruction: ARM 'b' from offset 0 to offset HEADER_SIZE
    b_imm = (HEADER_SIZE // 4 - 2) & 0x00FFFFFF
    b_instr = 0xEA000000 | b_imm

    struct.pack_into("<I8sII4s", buf, 0,
                     b_instr,
                     BOOT0_MAGIC,
                     BROM_STAMP_VALUE,
                     total_len,
                     SPL_SIGNATURE)

    buf[HEADER_SIZE:HEADER_SIZE + len(code)] = code

    # Compute 32-bit word sum checksum with STAMP_VALUE at offset 0x0C
    words = struct.unpack_from(f"<{total_len // 4}I", buf, 0)
    checksum = sum(words) & 0xFFFFFFFF
    struct.pack_into("<I", buf, 0x0C, checksum)

    out_path.write_bytes(buf)
    print(f"Wrote {out_path} ({total_len} bytes, code={len(code)} bytes, checksum=0x{checksum:08x})")

if __name__ == "__main__":
    code_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    build_sunxi_image(code_path.read_bytes(), out_path)

