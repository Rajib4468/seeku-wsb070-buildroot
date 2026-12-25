import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
OPEN_EXISTING = 3
INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value
FSCTL_LOCK_VOLUME = 0x00090018
FSCTL_DISMOUNT_VOLUME = 0x00090020
FSCTL_UNLOCK_VOLUME = 0x0009001C
IOCTL_DISK_UPDATE_PROPERTIES = 0x00070140

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

def ioctl(handle, code):
    bytes_ret = wintypes.DWORD(0)
    ok = kernel32.DeviceIoControl(handle, code, None, 0, None, 0, ctypes.byref(bytes_ret), None)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())

def main():
    if len(sys.argv) != 4:
        print("Usage: flash_sdcard_img.py <disk_num> <drive_letter_or_none> <img_path>")
        sys.exit(2)

    disk_num = int(sys.argv[1])
    if disk_num == 0:
        raise RuntimeError("Refusing to write to PhysicalDrive0!")

    drive_letter = sys.argv[2].rstrip(":\\").upper()
    img_path = Path(sys.argv[3])
    total_size = img_path.stat().st_size
    if total_size % 512 != 0:
        raise ValueError("Image size must be a multiple of 512 bytes")

    h_vol = INVALID_HANDLE_VALUE
    if drive_letter and drive_letter != "NONE":
        vol_path = f"\\\\.\\{drive_letter}:"
        h_vol = kernel32.CreateFileW(vol_path, GENERIC_READ | GENERIC_WRITE,
                                     FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, 0, None)
        if h_vol != INVALID_HANDLE_VALUE:
            ioctl(h_vol, FSCTL_LOCK_VOLUME)
            ioctl(h_vol, FSCTL_DISMOUNT_VOLUME)

    disk_path = f"\\\\.\\PhysicalDrive{disk_num}"
    h_disk = kernel32.CreateFileW(disk_path, GENERIC_READ | GENERIC_WRITE,
                                  FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, 0, None)
    if h_disk == INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        chunk_size = 1024 * 1024
        written_total = 0
        with img_path.open("rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                written = wintypes.DWORD(0)
                if not kernel32.WriteFile(h_disk, chunk, len(chunk), ctypes.byref(written), None):
                    raise ctypes.WinError(ctypes.get_last_error())
                if written.value != len(chunk):
                    raise RuntimeError(f"Short write: {written.value} != {len(chunk)}")
                written_total += written.value

        kernel32.FlushFileBuffers(h_disk)
        try:
            ioctl(h_disk, IOCTL_DISK_UPDATE_PROPERTIES)
        except Exception:
            pass

        # Read-back verify first 16 KiB (MBR + eGON.BT0 at 8 KiB)
        new_pos = ctypes.c_longlong(0)
        if not kernel32.SetFilePointerEx(h_disk, ctypes.c_longlong(0), ctypes.byref(new_pos), 0):
            raise ctypes.WinError(ctypes.get_last_error())
        read_buf = ctypes.create_string_buffer(16384)
        read_bytes = wintypes.DWORD(0)
        if not kernel32.ReadFile(h_disk, read_buf, 16384, ctypes.byref(read_bytes), None):
            raise ctypes.WinError(ctypes.get_last_error())
        with img_path.open("rb") as f:
            expected = bytearray(f.read(16384))
        actual = bytearray(read_buf.raw)
        # Windows may write a 4-byte NT disk signature at MBR bytes 440..443
        actual[440:444] = expected[440:444]
        if actual != expected:
            raise RuntimeError("Read-back verification mismatch in first 16 KiB!")
        if read_buf.raw[0x1FE:0x200] != b"\x55\xAA":
            raise RuntimeError("Missing MBR 0x55AA signature!")
        if read_buf.raw[0x2004:0x200C] != b"eGON.BT0":
            raise RuntimeError("Missing eGON.BT0 magic at 8 KiB!")

        print(f"SUCCESS: Flashed {written_total} bytes to {disk_path} and verified MBR + eGON.BT0.")
    finally:
        kernel32.CloseHandle(h_disk)
        if h_vol != INVALID_HANDLE_VALUE:
            try:
                ioctl(h_vol, FSCTL_UNLOCK_VOLUME)
            except Exception:
                pass
            kernel32.CloseHandle(h_vol)

if __name__ == "__main__":
    main()

