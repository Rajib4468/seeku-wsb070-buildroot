#!/bin/sh
set -e
# Generate U-Boot boot.scr and run genimage to produce sdcard.img
mkimage -C none -A arm -T script -d "${BR2_EXTERNAL_SEEKU_WSB070_PATH}/board/seeku/wsb070/boot.cmd" "${BINARIES_DIR}/boot.scr"
"${HOST_DIR}/bin/genimage" \
	--rootpath "${TARGET_DIR}" \
	--tmppath "${BUILD_DIR}/genimage.tmp" \
	--inputpath "${BINARIES_DIR}" \
	--outputpath "${BINARIES_DIR}" \
	--config "${BR2_EXTERNAL_SEEKU_WSB070_PATH}/board/seeku/wsb070/genimage.cfg"

