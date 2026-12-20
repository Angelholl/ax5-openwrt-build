"""build_fit.py 回归测试（v20 计划任务 4 / T4）。

全部使用合成夹具、无网络；依赖归档的用例（4.4）在缺少
V20_ARCHIVE_DIR 环境变量时单独 skip。项目根目录运行：
    python -I -B -m unittest discover -s kernel/tools -p "test_build_fit.py" -v
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_fit

import contextlib
import hashlib
import io
import lzma
import struct
import tempfile
import unittest
import zlib

# 冻结字符串表（v20 计划任务 4 冻结布局，108 字节，与归档实测逐字一致）
EXPECTED_STRING_TABLE = (
    b"description\0"
    b"#address-cells\0"
    b"data\0"
    b"type\0"
    b"arch\0"
    b"os\0"
    b"compression\0"
    b"load\0"
    b"entry\0"
    b"algo\0"
    b"default\0"
    b"kernel\0"
    b"fdt\0"
    b"timestamp\0"
    b"value\0"
)

# 合成夹具（两个几十字节的 blob）
KERNEL_FIXTURE = b"AX5-KERNEL-FIXTURE-" + bytes(range(32))     # 50 字节
DTB_FIXTURE = b"\xd0\x0d\xfe\xed" + b"DTB-DTB-DTB-DTB-DTB-DTB"  # 35 字节

DEFAULT_KWARGS = dict(
    timestamp=1712832132,
    total_size=65536,
    load=0x41008000,
    entry=0x41008000,
    config_name="config@cp03-c1",
    description_fit="ARM OpenWrt FIT (Flattened Image Tree)",
    description_kernel="ARM OpenWrt Linux-5.4.213",
    description_fdt="ARM OpenWrt redmi_ax5 device tree blob",
    description_config="OpenWrt",
)


def make_small_fit(**overrides):
    kwargs = dict(DEFAULT_KWARGS)
    kwargs.update(overrides)
    return build_fit.build_fit(KERNEL_FIXTURE, DTB_FIXTURE, **kwargs)


def parse_fdt(blob):
    """测试自带的最小 FDT 解析器：读头 → 从 off_dt_struct 走 token →
    收集「节点路径 → {属性名: 原始值字节}」。nameoff 查字符串表。
    返回 (头部十字段 dict, 节点 dict, 字符串表字节)。"""
    (magic, totalsize, off_dt_struct, off_dt_strings, off_mem_rsvmap,
     version, last_comp_version, boot_cpuid_phys,
     size_dt_strings, size_dt_struct) = struct.unpack_from(">10I", blob, 0)
    header = {
        "magic": magic,
        "totalsize": totalsize,
        "off_dt_struct": off_dt_struct,
        "off_dt_strings": off_dt_strings,
        "off_mem_rsvmap": off_mem_rsvmap,
        "version": version,
        "last_comp_version": last_comp_version,
        "boot_cpuid_phys": boot_cpuid_phys,
        "size_dt_strings": size_dt_strings,
        "size_dt_struct": size_dt_struct,
    }
    string_table = blob[off_dt_strings:off_dt_strings + size_dt_strings]

    def string_at(off):
        end = string_table.index(b"\0", off)
        return string_table[off:end].decode("utf-8")

    nodes = {}
    stack = []
    props = {}
    off = off_dt_struct
    end = off_dt_struct + size_dt_struct

    def current_path():
        return "/" + "/".join(stack[1:]) if len(stack) > 1 else "/"

    while off < end:
        (token,) = struct.unpack_from(">I", blob, off)
        off += 4
        if token == 1:  # FDT_BEGIN_NODE
            nul = blob.index(b"\0", off)
            name = blob[off:nul].decode("utf-8")
            off = nul + 1
            off += (-off) % 4
            stack.append(name)
            props = {}
            nodes[current_path()] = props
        elif token == 2:  # FDT_END_NODE
            stack.pop()
            props = nodes.get(current_path(), {})
        elif token == 3:  # FDT_PROP
            length, nameoff = struct.unpack_from(">II", blob, off)
            off += 8
            value = blob[off:off + length]
            off += length
            off += (-off) % 4
            props[string_at(nameoff)] = value
        elif token == 9:  # FDT_END
            break
        else:
            raise AssertionError("unexpected FDT token %d" % token)
    return header, nodes, string_table


class BuildFitTest(unittest.TestCase):

    # ---- 4.1 test_help ----
    def test_help(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                build_fit.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)

    # ---- 4.2 test_deterministic ----
    def test_deterministic(self):
        first = make_small_fit()
        second = make_small_fit()
        self.assertEqual(first, second)
        self.assertEqual(len(first), DEFAULT_KWARGS["total_size"])

    # ---- 4.3 test_roundtrip ----
    def test_roundtrip(self):
        blob = make_small_fit()
        header, nodes, string_table = parse_fdt(blob)

        self.assertEqual(set(nodes), {
            "/",
            "/images",
            "/images/kernel@1",
            "/images/kernel@1/hash@1",
            "/images/kernel@1/hash@2",
            "/images/fdt@1",
            "/images/fdt@1/hash@1",
            "/images/fdt@1/hash@2",
            "/configurations",
            "/configurations/config@cp03-c1",
        })

        root = nodes["/"]
        (timestamp,) = struct.unpack(">I", root["timestamp"])
        self.assertEqual(timestamp, 1712832132)
        self.assertEqual(root["description"],
                         b"ARM OpenWrt FIT (Flattened Image Tree)\0")
        (address_cells,) = struct.unpack(">I", root["#address-cells"])
        self.assertEqual(address_cells, 1)

        kern = nodes["/images/kernel@1"]
        self.assertEqual(kern["description"], b"ARM OpenWrt Linux-5.4.213\0")
        self.assertEqual(kern["data"], KERNEL_FIXTURE)
        self.assertEqual(kern["type"], b"kernel\0")
        self.assertEqual(kern["arch"], b"arm\0")
        self.assertEqual(kern["os"], b"linux\0")
        self.assertEqual(kern["compression"], b"gzip\0")
        (load,) = struct.unpack(">I", kern["load"])
        (entry,) = struct.unpack(">I", kern["entry"])
        self.assertEqual(load, 0x41008000)
        self.assertEqual(entry, 0x41008000)

        kh1 = nodes["/images/kernel@1/hash@1"]
        self.assertEqual(kh1["value"],
                         struct.pack(">I", zlib.crc32(KERNEL_FIXTURE) & 0xFFFFFFFF))
        self.assertEqual(kh1["algo"], b"crc32\0")
        kh2 = nodes["/images/kernel@1/hash@2"]
        self.assertEqual(kh2["value"], hashlib.sha1(KERNEL_FIXTURE).digest())
        self.assertEqual(kh2["algo"], b"sha1\0")

        fdt = nodes["/images/fdt@1"]
        self.assertEqual(fdt["description"],
                         b"ARM OpenWrt redmi_ax5 device tree blob\0")
        self.assertEqual(fdt["data"], DTB_FIXTURE)
        self.assertEqual(fdt["type"], b"flat_dt\0")
        self.assertEqual(fdt["arch"], b"arm\0")
        self.assertEqual(fdt["compression"], b"none\0")
        fh1 = nodes["/images/fdt@1/hash@1"]
        self.assertEqual(fh1["value"],
                         struct.pack(">I", zlib.crc32(DTB_FIXTURE) & 0xFFFFFFFF))
        self.assertEqual(fh1["algo"], b"crc32\0")
        fh2 = nodes["/images/fdt@1/hash@2"]
        self.assertEqual(fh2["value"], hashlib.sha1(DTB_FIXTURE).digest())
        self.assertEqual(fh2["algo"], b"sha1\0")

        conf = nodes["/configurations"]
        self.assertEqual(conf["default"], b"config@cp03-c1\0")
        cfg = nodes["/configurations/config@cp03-c1"]
        self.assertEqual(cfg["description"], b"OpenWrt\0")
        self.assertEqual(cfg["kernel"], b"kernel@1\0")
        self.assertEqual(cfg["fdt"], b"fdt@1\0")

        # 头部 10 个字段
        self.assertEqual(header["magic"], 0xd00dfeed)
        self.assertEqual(header["off_dt_struct"], 56)
        self.assertEqual(header["off_mem_rsvmap"], 40)
        self.assertEqual(header["version"], 17)
        self.assertEqual(header["last_comp_version"], 16)
        self.assertEqual(header["boot_cpuid_phys"], 0)
        self.assertEqual(header["totalsize"], DEFAULT_KWARGS["total_size"])
        self.assertEqual(header["off_dt_strings"], 56 + header["size_dt_struct"])
        self.assertEqual(header["size_dt_strings"], 108)
        self.assertEqual(string_table, EXPECTED_STRING_TABLE)

    # ---- 4.4 test_archive_backfill（依赖归档，缺 V20_ARCHIVE_DIR 时 skip）----
    @unittest.skipUnless(os.environ.get("V20_ARCHIVE_DIR"), "需要 V20_ARCHIVE_DIR")
    def test_archive_backfill(self):
        archive = os.path.join(os.environ["V20_ARCHIVE_DIR"],
                               "kernel-config", "kernel-mtd22.bin")
        with open(archive, "rb") as fh:
            original = fh.read()
        kernel_blob = original[228:228 + 3871492]
        dtb_blob = original[3872028:3872028 + 53246]
        self.assertEqual(len(kernel_blob), 3871492,
                         "归档文件不足以切出 kernel blob（偏移 228 起 3871492 字节）")
        self.assertEqual(len(dtb_blob), 53246,
                         "归档文件不足以切出 dtb blob（偏移 3872028 起 53246 字节）")
        rebuilt = build_fit.build_fit(
            kernel_blob,
            dtb_blob,
            timestamp=1712832132,
            total_size=3926612,
            load=0x41008000,
            entry=0x41008000,
            config_name="config@cp03-c1",
            description_fit="ARM OpenWrt FIT (Flattened Image Tree)",
            description_kernel="ARM OpenWrt Linux-5.4.213",
            description_fdt="ARM OpenWrt redmi_ax5 device tree blob",
            description_config="OpenWrt",
        )
        expected = original[:3926612]
        if rebuilt != expected:
            limit = min(len(rebuilt), len(expected))
            diff_at = next((i for i in range(limit)
                            if rebuilt[i] != expected[i]), limit)
            lo = max(0, diff_at - 32)
            hi_got = min(len(rebuilt), diff_at + 32)
            hi_exp = min(len(expected), diff_at + 32)
            self.fail(
                "回填重建与原厂 FIT 不一致：首个差异偏移 %d\n"
                "rebuilt [%d:%d] = %s\n"
                "expected[%d:%d] = %s"
                % (diff_at, lo, hi_got, rebuilt[lo:hi_got].hex(),
                   lo, hi_exp, expected[lo:hi_exp].hex()))
        self.assertEqual(len(rebuilt), 3926612)

    # ---- 4.6 test_header_offsets_small ----
    def test_header_offsets_small(self):
        blob = make_small_fit()
        header, nodes, string_table = parse_fdt(blob)
        self.assertEqual(header["off_mem_rsvmap"], 40)
        self.assertEqual(header["off_dt_struct"], 56)
        self.assertEqual(header["version"], 17)
        self.assertEqual(header["last_comp_version"], 16)
        self.assertEqual(header["off_dt_strings"], 56 + header["size_dt_struct"])
        self.assertEqual(header["size_dt_strings"], 108)
        self.assertEqual(len(EXPECTED_STRING_TABLE), 108)
        self.assertEqual(string_table, EXPECTED_STRING_TABLE)
        # 保留映射表：@40 起一条全零终止项（16 字节）
        self.assertEqual(blob[40:56], b"\0" * 16)

    # ---- 4.7 test_defaults ----
    def test_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            kernel_path = os.path.join(tmp, "kernel.bin")
            dtb_path = os.path.join(tmp, "disk.dtb")
            out_path = os.path.join(tmp, "rebuilt.fit")
            with open(kernel_path, "wb") as fh:
                fh.write(KERNEL_FIXTURE)
            with open(dtb_path, "wb") as fh:
                fh.write(DTB_FIXTURE)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = build_fit.main(["--kernel-blob", kernel_path,
                                     "--dtb", dtb_path, "--out", out_path])
            self.assertEqual(rc, 0)
            self.assertRegex(stdout.getvalue().strip(),
                             r"^FIT_OK bytes=3926612 sha256=[0-9a-f]{64}$")
            with open(out_path, "rb") as fh:
                blob = fh.read()
            self.assertEqual(len(blob), 3926612)
            header, nodes, _ = parse_fdt(blob)
            self.assertEqual(header["totalsize"], 3926612)
            (timestamp,) = struct.unpack(">I", nodes["/"]["timestamp"])
            self.assertEqual(timestamp, 1712832132)
            self.assertEqual(nodes["/"]["description"],
                             b"ARM OpenWrt FIT (Flattened Image Tree)\0")
            kern = nodes["/images/kernel@1"]
            (load,) = struct.unpack(">I", kern["load"])
            (entry,) = struct.unpack(">I", kern["entry"])
            self.assertEqual(load, 0x41008000)
            self.assertEqual(entry, 0x41008000)
            self.assertEqual(kern["description"], b"ARM OpenWrt Linux-5.4.213\0")
            self.assertEqual(nodes["/images/fdt@1"]["description"],
                             b"ARM OpenWrt redmi_ax5 device tree blob\0")
            self.assertEqual(nodes["/configurations"]["default"],
                             b"config@cp03-c1\0")
            self.assertEqual(nodes["/configurations/config@cp03-c1"]["description"],
                             b"OpenWrt\0")

    # ---- 4.8 test_bad_inputs ----
    def test_bad_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            kernel_path = os.path.join(tmp, "kernel.bin")
            dtb_path = os.path.join(tmp, "disk.dtb")
            out_path = os.path.join(tmp, "rebuilt.fit")
            with open(kernel_path, "wb") as fh:
                fh.write(KERNEL_FIXTURE)
            with open(dtb_path, "wb") as fh:
                fh.write(DTB_FIXTURE)

            # 内容长度超过 --total-size
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = build_fit.main(["--kernel-blob", kernel_path,
                                     "--dtb", dtb_path, "--out", out_path,
                                     "--total-size", "16"])
            self.assertEqual(rc, 2)
            self.assertTrue(err.getvalue().startswith("FIT_BAD"),
                            "stderr 须以 FIT_BAD 开头，实际：%r" % err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())

            # 参数越界：timestamp 不在 0..2^32-1
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = build_fit.main(["--kernel-blob", kernel_path,
                                     "--dtb", dtb_path, "--out", out_path,
                                     "--timestamp", "4294967296"])
            self.assertEqual(rc, 2)
            self.assertTrue(err.getvalue().startswith("FIT_BAD"),
                            "stderr 须以 FIT_BAD 开头，实际：%r" % err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())

            # 输入文件不存在
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = build_fit.main(["--kernel-blob",
                                     os.path.join(tmp, "missing-kernel.bin"),
                                     "--dtb", dtb_path, "--out", out_path])
            self.assertEqual(rc, 2)
            self.assertTrue(err.getvalue().startswith("FIT_BAD"),
                            "stderr 须以 FIT_BAD 开头，实际：%r" % err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())


    # ---- R3.1 收益内核扩展：--compression（owner 2026-12-20 放行）----
    def test_compression_lzma_and_none(self):
        for comp in ("lzma", "none"):
            blob = build_fit.build_fit(KERNEL_FIXTURE, DTB_FIXTURE,
                                       compression=comp, **DEFAULT_KWARGS)
            _, nodes, _ = parse_fdt(blob)
            self.assertEqual(nodes["/images/kernel@1"]["compression"],
                             (comp + "\0").encode("ascii"))
            # fdt@1 维持 none（既有行为不动）
            self.assertEqual(nodes["/images/fdt@1"]["compression"], b"none\0")

    def test_compression_invalid_rejects(self):
        with self.assertRaises(ValueError):
            build_fit.build_fit(KERNEL_FIXTURE, DTB_FIXTURE,
                                compression="bzip2", **DEFAULT_KWARGS)

    def test_compression_cli_default_and_lzma(self):
        with tempfile.TemporaryDirectory() as tmp:
            kernel_path = os.path.join(tmp, "kernel.bin")
            dtb_path = os.path.join(tmp, "disk.dtb")
            with open(kernel_path, "wb") as fh:
                fh.write(KERNEL_FIXTURE)
            with open(dtb_path, "wb") as fh:
                fh.write(DTB_FIXTURE)
            for extra, expected in (([], b"gzip\0"),
                                    (["--compression", "lzma"], b"lzma\0"),
                                    (["--compression", "none"], b"none\0")):
                out_path = os.path.join(tmp, "rebuilt.fit")
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    rc = build_fit.main(["--kernel-blob", kernel_path,
                                         "--dtb", dtb_path, "--out", out_path]
                                        + extra)
                self.assertEqual(rc, 0)
                with open(out_path, "rb") as fh:
                    blob = fh.read()
                _, nodes, _ = parse_fdt(blob)
                self.assertEqual(nodes["/images/kernel@1"]["compression"],
                                 expected)

    # ---- R3.1 收益内核扩展：--fix-lzma-header（FORMAT_ALONE 回解）----
    def test_fix_lzma_header_roundtrip(self):
        fixture = bytes(range(256)) * 7  # 1792 字节
        raw = lzma.compress(fixture, format=lzma.FORMAT_ALONE, preset=6)
        fixed = build_fit.fix_lzma_header(raw, len(fixture))
        self.assertEqual(len(fixed), len(raw))    # 总长不变（8 字节原位改写）
        self.assertEqual(fixed[:5], raw[:5])      # properties + dict size 未动
        self.assertEqual(fixed[13:], raw[13:])    # 压缩流本体未动
        self.assertEqual(fixed[5:13], struct.pack("<Q", len(fixture)))
        self.assertEqual(lzma.decompress(fixed, format=lzma.FORMAT_ALONE),
                         fixture)
        # unknown-size 路径消除：手工把 size 字段改回 0xFF..FF 再改写 → 仍可回解
        corrupted = raw[:5] + b"\xff" * 8 + raw[13:]
        fixed2 = build_fit.fix_lzma_header(corrupted, len(fixture))
        self.assertEqual(fixed2[5:13], struct.pack("<Q", len(fixture)))
        self.assertEqual(lzma.decompress(fixed2, format=lzma.FORMAT_ALONE),
                         fixture)

    def test_fix_lzma_header_bad_inputs(self):
        with self.assertRaises(ValueError):
            build_fit.fix_lzma_header(b"short", 1)              # < 13 字节头部
        with self.assertRaises(ValueError):
            build_fit.fix_lzma_header(bytes(20), -1)            # 负数
        with self.assertRaises(ValueError):
            build_fit.fix_lzma_header(bytes(20), 1 << 64)       # u64 越界

    def test_fix_lzma_header_cli(self):
        fixture = b"AX5-LZMA-CLI-FIXTURE" + bytes(range(64))
        raw = lzma.compress(fixture, format=lzma.FORMAT_ALONE, preset=6)
        with tempfile.TemporaryDirectory() as tmp:
            in_path = os.path.join(tmp, "image.lzma")
            out_path = os.path.join(tmp, "fixed.lzma")
            with open(in_path, "wb") as fh:
                fh.write(raw)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = build_fit.main(["--fix-lzma-header", in_path,
                                     "--uncompressed-size", str(len(fixture)),
                                     "--out", out_path])
            self.assertEqual(rc, 0)
            self.assertRegex(stdout.getvalue().strip(),
                             r"^LZMA_HDR_FIXED bytes=\d+ size_field=\d+"
                             r" sha256=[0-9a-f]{64}$")
            with open(out_path, "rb") as fh:
                fixed = fh.read()
            self.assertEqual(lzma.decompress(fixed,
                                             format=lzma.FORMAT_ALONE), fixture)
            # 缺 --uncompressed-size → FIT_BAD exit 2
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = build_fit.main(["--fix-lzma-header", in_path,
                                     "--out", out_path])
            self.assertEqual(rc, 2)
            self.assertTrue(err.getvalue().startswith("FIT_BAD"))
            self.assertNotIn("Traceback", err.getvalue())
            # 输入短于 13 字节头部 → FIT_BAD exit 2
            short_path = os.path.join(tmp, "short.lzma")
            with open(short_path, "wb") as fh:
                fh.write(b"\x00" * 5)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = build_fit.main(["--fix-lzma-header", short_path,
                                     "--uncompressed-size", "10",
                                     "--out", out_path])
            self.assertEqual(rc, 2)
            self.assertTrue(err.getvalue().startswith("FIT_BAD"))
            self.assertNotIn("Traceback", err.getvalue())


if __name__ == "__main__":
    unittest.main()
