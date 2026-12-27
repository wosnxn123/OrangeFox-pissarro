"""Import stock pissarro boot components or check an OrangeFox boot image."""

import argparse
import hashlib
import struct
from pathlib import Path


STOCK_SHA256 = '98b43551b481b22ff477774393c34a40c9df95239824eba36a21da9bafa98c3c'
COMPONENTS = {
    'kernel': '12f7e06c15a2ceab9f9f495864479c8785d2b8411722d1b2fcbd116b0bd1660a',
    'dtb.img': 'dc0e4a13d2fe96497b9667a28d6182840ce1188d361694ae6f56a4fbffec7a35',
}
PREBUILT = Path(__file__).resolve().parents[1] / 'prebuilt'
PAGE = 2048
PARTITION = 128 * 1024 * 1024


def align(size):
    return (size + PAGE - 1) // PAGE * PAGE


def components(image):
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
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['extract', 'verify'])
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    with args.image.open('rb') as image:
        if args.command == 'extract':
            digest = hashlib.sha256()
            for chunk in iter(lambda: image.read(1024 * 1024), b''):
                digest.update(chunk)
            if digest.hexdigest() != STOCK_SHA256:
                raise ValueError('Not the expected V816.0.24.0.TKTCNXM stock boot')
        payload = components(image)
    for name, data in payload.items():
        if args.command == 'extract':
            (PREBUILT / name).write_bytes(data)
        print(f'{COMPONENTS[name]}  {name}')


if __name__ == '__main__':
    main()
