"""Import stock pissarro boot components or check an OrangeFox boot image."""

import argparse
import gzip
import hashlib
import io
import struct
from pathlib import Path
from xml.etree import ElementTree


STOCK_SHA256 = '98b43551b481b22ff477774393c34a40c9df95239824eba36a21da9bafa98c3c'
COMPONENTS = {
    'kernel': '12f7e06c15a2ceab9f9f495864479c8785d2b8411722d1b2fcbd116b0bd1660a',
    'dtb.img': 'dc0e4a13d2fe96497b9667a28d6182840ce1188d361694ae6f56a4fbffec7a35',
}
PREBUILT = Path(__file__).resolve().parents[1] / 'prebuilt'
PAGE = 2048
PARTITION = 128 * 1024 * 1024

BOOT_LIBS = {
    'system/lib64/hw/android.hardware.boot@1.0-impl-1.2-mtkimpl.so':
        '4b372a0b1233d861fca978af18d2a0710b6c13d7bed57f4c3f1d79c18b124668',
    'system/lib64/libmtk_bsg.so':
        'd70e1418381b26719c46b203a74a9e5e2b7cb19a290ec269728eca83a096c21d',
}
SERVICE = 'system/bin/android.hardware.boot@1.2-service'
SERVICE_RC = 'system/etc/init/android.hardware.boot@1.2-service.rc'
DEVICE_RC = 'init.recovery.mt6877.rc'
MANIFEST = 'vendor/etc/vintf/manifest.xml'
VERSIONS = ('1.0', '1.1', '1.2')


def align(size):
    return (size + PAGE - 1) // PAGE * PAGE


def check_boot_hal(archive):
    # Walk Android mkbootfs newc records without unpacking the ramdisk to disk.
    required = {
        SERVICE, SERVICE_RC, DEVICE_RC, MANIFEST, *BOOT_LIBS,
        *(f'system/lib64/android.hardware.boot@{v}.so' for v in VERSIONS),
    }
    files = {}
    while True:
        header = archive.read(110)
        if len(header) != 110 or header[:6] != b'070701':
            raise ValueError('Invalid newc recovery ramdisk')
        size = int(header[54:62], 16)
        length = int(header[94:102], 16)
        name = archive.read(length).rstrip(b'\0').decode().removeprefix('./')
        archive.read(-(110 + length) % 4)
        if name == 'TRAILER!!!':
            if size or archive.read().strip(b'\0'):
                raise ValueError('Unexpected content after ramdisk trailer')
            break
        if name in required:
            if name in files or not size:
                raise ValueError(f'Duplicate or empty ramdisk file: {name}')
            files[name] = archive.read(size)
        elif name.rsplit('/', 1)[-1].startswith('android.hardware.boot@'):
            raise ValueError(f'Unexpected Boot HAL file: {name}')
        else:
            archive.seek(size, 1)
        archive.read(-size % 4)

    missing = required - files.keys()
    if missing:
        raise ValueError(f'Missing Boot HAL files: {sorted(missing)}')
    for name, digest in BOOT_LIBS.items():
        if hashlib.sha256(files[name]).hexdigest() != digest:
            raise ValueError(f'Unexpected MTK library: {name}')

    lines = {line.strip() for line in files[SERVICE_RC].decode().splitlines()}
    if f'service boot-hal-1-2 /{SERVICE}' not in lines or not all(
        f'interface android.hardware.boot@{v}::IBootControl default' in lines for v in VERSIONS
    ):
        raise ValueError('Invalid Boot HAL service or missing inherited interfaces')
    if not any(line.strip() == b'start boot-hal-1-2' for line in files[DEVICE_RC].splitlines()):
        raise ValueError('Device init does not start boot-hal-1-2')
    manifest = ElementTree.fromstring(files[MANIFEST])
    hals = manifest.findall("hal[name='android.hardware.boot']")
    if len(hals) != 1 or hals[0].findtext('fqname') != '@1.2::IBootControl/default':
        raise ValueError('Expected one Boot Control 1.2 declaration in the device manifest')
    print('Boot Control: MTK 1.2 + libmtk_bsg, interfaces 1.0/1.1/1.2')


def components(image, *, recovery=False):
    size = image.seek(0, 2)
    if not PAGE <= size <= PARTITION:
        raise ValueError('Invalid boot partition size')
    image.seek(0)
    header = image.read(PAGE)
    kernel, ka, ramdisk, ra, second, _, tags, page, version = struct.unpack_from('<9I', header, 8)
    recovery_dtbo, _, header_len, dtb, da = struct.unpack_from('<IQIIQ', header, 1632)
    if (header[:8], version, header_len, page, second, recovery_dtbo) != (b'ANDROID!', 2, 1660, PAGE, 0, 0):
        raise ValueError('Expected a pissarro Android v2 boot header')
    if (ka, ra, tags, da) != (0x40080000, 0x51100000, 0x47C80000, 0x47C80000):
        raise ValueError('Unexpected kernel, ramdisk, tags or DTB load address')
    if not header[64:576].startswith(b'bootopt=64S3,32N2,64N2'):
        raise ValueError('Missing MediaTek boot options')
    dtb_offset = PAGE + align(kernel) + align(ramdisk)
    if not ramdisk or dtb_offset + dtb > size:
        raise ValueError('Missing ramdisk or truncated boot image')
    payload = {'kernel': image.read(kernel)}
    image.seek(dtb_offset)
    payload['dtb.img'] = image.read(dtb)
    for name, data in payload.items():
        if hashlib.sha256(data).hexdigest() != COMPONENTS[name]:
            raise ValueError(f'{name} differs from the supplied stock boot')
    if recovery:
        image.seek(PAGE + align(kernel))
        with gzip.GzipFile(fileobj=io.BytesIO(image.read(ramdisk)), mode='rb') as archive:
            check_boot_hal(archive)
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['extract', 'verify', 'verify-recovery'])
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    with args.image.open('rb') as image:
        if args.command == 'extract':
            digest = hashlib.sha256()
            for chunk in iter(lambda: image.read(1024 * 1024), b''):
                digest.update(chunk)
            if digest.hexdigest() != STOCK_SHA256:
                raise ValueError('Not the expected V816.0.24.0.TKTCNXM stock boot')
        payload = components(image, recovery=args.command == 'verify-recovery')
    for name, data in payload.items():
        if args.command == 'extract':
            (PREBUILT / name).write_bytes(data)
        print(f'{COMPONENTS[name]}  {name}')


if __name__ == '__main__':
    main()
