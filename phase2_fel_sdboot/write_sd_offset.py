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

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

def ioctl(handle, code):
    bytes_ret = wintypes.DWORD(0)
    ok = kernel32.DeviceIoControl(handle, code, None, 0, None, 0, ctypes.byref(bytes_ret), None)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())

def main():
    if len(sys.argv) != 4:
        print("Usage: write_sd_offset.py <disk_num> <drive_letter> <image_path>")
        sys.exit(2)

    disk_num = int(sys.argv[1])
    drive_letter = sys.argv[2].rstrip(":\\").upper()
    image_path = Path(sys.argv[3])
    data = image_path.read_bytes()
    if len(data) % 512 != 0:
        raise ValueError("Image size must be a multiple of 512 bytes")

    vol_path = f"\\\\.\\{drive_letter}:"
    disk_path = f"\\\\.\\PhysicalDrive{disk_num}"

    h_vol = kernel32.CreateFileW(vol_path, GENERIC_READ | GENERIC_WRITE,
                                 FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, 0, None)
    if h_vol == INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        ioctl(h_vol, FSCTL_LOCK_VOLUME)
        ioctl(h_vol, FSCTL_DISMOUNT_VOLUME)

        h_disk = kernel32.CreateFileW(disk_path, GENERIC_READ | GENERIC_WRITE,
                                      FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, 0, None)
        if h_disk == INVALID_HANDLE_VALUE:
            raise ctypes.WinError(ctypes.get_last_error())

        try:
            offset = 8192  # 8 KiB
            new_pos = ctypes.c_longlong(0)
            if not kernel32.SetFilePointerEx(h_disk, ctypes.c_longlong(offset), ctypes.byref(new_pos), 0):
                raise ctypes.WinError(ctypes.get_last_error())

            written = wintypes.DWORD(0)
            if not kernel32.WriteFile(h_disk, data, len(data), ctypes.byref(written), None):
                raise ctypes.WinError(ctypes.get_last_error())
            if written.value != len(data):
                raise RuntimeError(f"Short write: {written.value} != {len(data)}")

            kernel32.FlushFileBuffers(h_disk)

            # Read-back verification
            if not kernel32.SetFilePointerEx(h_disk, ctypes.c_longlong(offset), ctypes.byref(new_pos), 0):
                raise ctypes.WinError(ctypes.get_last_error())
            read_buf = ctypes.create_string_buffer(len(data))
            read_bytes = wintypes.DWORD(0)
            if not kernel32.ReadFile(h_disk, read_buf, len(data), ctypes.byref(read_bytes), None):
                raise ctypes.WinError(ctypes.get_last_error())
            if read_buf.raw != data:
                raise RuntimeError("Read-back verification mismatch!")

            print(f"SUCCESS: Wrote and verified {written.value} bytes to {disk_path} at offset {offset} bytes (8 KiB).")
        finally:
            kernel32.CloseHandle(h_disk)
    finally:
        try:
            ioctl(h_vol, FSCTL_UNLOCK_VOLUME)
        except Exception:
            pass
        kernel32.CloseHandle(h_vol)

if __name__ == "__main__":
    main()

