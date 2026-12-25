setenv bootargs console=ttyS2,115200 console=ttyS0,115200 root=/dev/mmcblk0p2 rootwait panic=10
load mmc 0:1 0x80008000 zImage
load mmc 0:1 0x80C00000 seeku-wsb070.dtb
bootz 0x80008000 - 0x80C00000
