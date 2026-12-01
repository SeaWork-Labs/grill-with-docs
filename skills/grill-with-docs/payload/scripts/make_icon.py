#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_icon.py — 生成 grill-with-docs 的扁平图标（纯标准库，无依赖）。

设计：一张文档页 + 覆盖其上的放大镜（搜索），表达「对着文档拷问 / 深挖」。
实色无渐变，符合 anti-ui-slop 原则。
输出：assets/icon.png（256x256，RGBA 透明背景）
"""

import os
import zlib
import struct

W = H = 256


def new_buf():
    return bytearray(W * H * 4)


def px(buf, x, y, rgba):
    if x < 0 or x >= W or y < 0 or y >= H:
        return
    i = (y * W + x) * 4
    buf[i] = rgba[0]; buf[i + 1] = rgba[1]; buf[i + 2] = rgba[2]; buf[i + 3] = rgba[3]


def fill_rrect(buf, x0, y0, x1, y1, r, rgba):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            inside = True
            if x < x0 + r and y < y0 + r:
                inside = (x0 + r - x) ** 2 + (y0 + r - y) ** 2 <= r * r
            elif x > x1 - r and y < y0 + r:
                inside = (x - (x1 - r)) ** 2 + (y0 + r - y) ** 2 <= r * r
            elif x < x0 + r and y > y1 - r:
                inside = (x0 + r - x) ** 2 + (y - (y1 - r)) ** 2 <= r * r
            elif x > x1 - r and y > y1 - r:
                inside = (x - (x1 - r)) ** 2 + (y - (y1 - r)) ** 2 <= r * r
            if inside:
                px(buf, x, y, rgba)


def fill_rect(buf, x0, y0, x1, y1, rgba):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            px(buf, x, y, rgba)


def fill_circle(buf, cx, cy, r, rgba):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px(buf, x, y, rgba)


def write_png(buf, path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * W * 4:(y + 1) * W * 4])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack('>I', len(data)) + typ + data
        c += struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff)
        return c

    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 6, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(sig); f.write(chunk(b'IHDR', ihdr))
        f.write(chunk(b'IDAT', comp)); f.write(chunk(b'IEND', b''))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.abspath(os.path.join(here, '..', 'assets', 'icon.png'))

    buf = new_buf()
    SLATE = (100, 116, 139, 255)
    WHITE = (255, 255, 255, 255)
    INDIGO = (79, 70, 229, 255)

    # 文档页（slate 描边 + 白底）
    fill_rrect(buf, 50, 46, 166, 206, 14, SLATE)
    fill_rrect(buf, 56, 52, 160, 200, 10, WHITE)
    # 文档内文本行（灰）
    for i, yy in enumerate((72, 92, 112, 132, 152)):
        fill_rect(buf, 68, yy, 148, yy + 8, SLATE)
    # 放大镜：透镜环（indigo 外圆 + 白内圆） + 手柄
    fill_circle(buf, 176, 150, 30, INDIGO)
    fill_circle(buf, 176, 150, 19, WHITE)
    fill_rect(buf, 196, 168, 214, 186, INDIGO)

    write_png(buf, out)
    print('icon written:', out)


if __name__ == '__main__':
    main()
