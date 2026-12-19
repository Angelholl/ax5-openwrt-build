# -*- coding: utf-8 -*-
"""compare_build.py 的回归测试（unittest；v20 计划任务 3 / T3）。

全部夹具用 tempfile.TemporaryDirectory() 现场制造，无网络。
真实归档重放（3.9）仅在设置 V20_ARCHIVE_DIR 环境变量时运行。
"""
import contextlib
import gzip
import hashlib
import io
import json
import os
import struct
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_build as cb


# --------------------------------------------------------------------------
# 夹具工具
# --------------------------------------------------------------------------

def write_fake_elf32ko(path, sections):
    """手拼最小 ELF32 小端 EM_ARM ET_REL 文件。

    sections: {节名: 字节}；函数自动追加 .shstrtab 与节头表，
    节名经 .shstrtab 索引。布局：ELF 头(52) + 各节数据(4 字节对齐)
    + .shstrtab 数据 + 节头表(40*节数)。
    """
    names = list(sections.keys())
    # 1) 各节数据区（从偏移 52 起，4 字节对齐）
    blob = bytearray()
    data_off = {}
    pos = 52
    for name in names:
        data_off[name] = pos
        blob += sections[name]
        pos += len(sections[name])
        pad = (-pos) % 4
        if pad:
            blob += bytes(pad)
            pos += pad
    # 2) .shstrtab 数据（含全部数据节名 + ".shstrtab" 自身）
    all_names = names + [".shstrtab"]
    strtab = bytearray(b"\x00")
    name_off = {}
    for name in all_names:
        name_off[name] = len(strtab)
        strtab += name.encode("ascii") + b"\x00"
    strtab_off = pos
    blob += strtab
    pos += len(strtab)
    pad = (-pos) % 4
    if pad:
        blob += bytes(pad)
        pos += pad
    sh_off = pos
    n_sections = len(names) + 2  # 第 0 节 + 数据节 + .shstrtab
    shstrndx = n_sections - 1
    # 3) ELF 头（e_shoff 此时才确定）
    ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + bytes(8)
    header = struct.pack("<16sHHIIIIIHHHHHH",
                         ident,
                         1,     # e_type = ET_REL
                         40,    # e_machine = EM_ARM
                         1,     # e_version
                         0, 0, sh_off, 0,  # entry / phoff / shoff / flags
                         52, 0, 0, 40, n_sections, shstrndx)
    assert len(header) == 52
    # 4) 节头表
    entries = [struct.pack("<10I", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)]  # 第 0 节
    for name in names:
        entries.append(struct.pack(
            "<10I", name_off[name], 1, 0, 0,  # SHT_PROGBITS
            data_off[name], len(sections[name]), 0, 0, 1, 0))
    entries.append(struct.pack(
        "<10I", name_off[".shstrtab"], 3, 0, 0,  # SHT_STRTAB
        strtab_off, len(strtab), 0, 0, 1, 0))
    with open(path, "wb") as fh:
        fh.write(header + bytes(blob) + b"".join(entries))


def write_file(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def make_tar_gz(entries, tar_path):
    """entries: [(arcname, bytes)] → 写 gzip tar。"""
    with tarfile.open(tar_path, "w:gz") as tf:
        for arcname, data in entries:
            info = tarfile.TarInfo(arcname)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))


def make_synthetic_fit(image_bytes):
    """合成 FIT：magic + 补零到偏移 228 + gzip(Image)。

    文件总长 = 228 + len(gz)，切片 [228:228+3871492] 会被 Python 截断到
    文件尾，恰好等于 gzip 流本身。
    """
    gz = gzip.compress(image_bytes)
    return cb.FIT_MAGIC + b"\x00" * (228 - 4) + gz


DEFAULT_ARCHIVE_CONFIG = "\n".join([
    "CONFIG_ARM=y",
    "CONFIG_MTD=m",
    "CONFIG_CC_HAS_ASM_GOTO=y",
    "# CONFIG_DEBUG_INFO is not set",
    "CONFIG_LOCALVERSION=\"-ax5\"",
]) + "\n"

DEFAULT_REBUILT_CONFIG = "\n".join([
    "CONFIG_ARM=y",
    "CONFIG_MTD=m",
    "CONFIG_CC_HAS_ASM_GOTO=n",
    "# CONFIG_DEBUG_INFO is not set",
    "CONFIG_LOCALVERSION=\"-ax5\"",
]) + "\n"


def build_rebuilt_fixture(root, image=b"synthetic rebuilt kernel image\x00",
                          main_kos=None, noks_kos=None, raw_kos=None,
                          with_noks=True, with_raw=True, with_ko_list=True):
    """制造一套合成 --rebuilt 目录（必需 5 件 + 可选 3 件按开关）。"""
    if main_kos is None:
        main_kos = {"tun.ko": b"module payload tun\x00"}
    write_file(os.path.join(root, "Image"), image)
    write_file(os.path.join(root, "config-final.txt"),
               DEFAULT_REBUILT_CONFIG.encode("utf-8"))
    make_tar_gz([("./" + name, data) for name, data in main_kos.items()],
                os.path.join(root, "modules-rstrip.tar.gz"))
    vmlinux_payload = b"synthetic vmlinux payload\x00" * 8
    write_file(os.path.join(root, "vmlinux.gz"), gzip.compress(vmlinux_payload))
    summary = "vmlinux_sha256=%s\nvmlinux_size=%d\n" % (
        hashlib.sha256(vmlinux_payload).hexdigest(), len(vmlinux_payload))
    write_file(os.path.join(root, "summary.txt"), summary.encode("utf-8"))
    if with_noks:
        noks = noks_kos if noks_kos is not None else main_kos
        make_tar_gz([("./" + name, data) for name, data in noks.items()],
                    os.path.join(root, "modules-rstrip-noks.tar.gz"))
    if with_raw:
        raw = raw_kos if raw_kos is not None else main_kos
        make_tar_gz([("./" + name, data) for name, data in raw.items()],
                    os.path.join(root, "modules.tar.gz"))
    if with_ko_list:
        write_file(os.path.join(root, "ko-list.txt"),
                   ("\n".join(sorted(main_kos)) + "\n").encode("utf-8"))


def build_archive_fixture(root, image=b"synthetic archive kernel image\x00",
                          kos=None, config_text=None):
    """制造一套合成 --archive 目录（kernel-config 两件 + 5.4.213 模块目录）。"""
    kc = os.path.join(root, "kernel-config")
    write_file(os.path.join(kc, "kernel-config.txt"),
               (config_text if config_text is not None
                else DEFAULT_ARCHIVE_CONFIG).encode("utf-8"))
    write_file(os.path.join(kc, "kernel-mtd22.bin"), make_synthetic_fit(image))
    mod_dir = os.path.join(root, "rom-tree", "extracted", "lib", "modules",
                           "5.4.213")
    for name, data in (kos or {}).items():
        write_file(os.path.join(mod_dir, name), data)


def run_main(argv):
    """跑 cb.main 并捕获 stdout/stderr，返回 (退出码, stdout, stderr)。"""
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = cb.main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


BASE_BANNER = (b"Linux version 5.4.213 (mosheng@mosheng) "
               b"(gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b)) "
               b"#0 SMP PREEMPT Thu Apr 11 10:42:12 2024")


# --------------------------------------------------------------------------
# 3.1 夹具自检：手拼 ELF32 能被 pyelftools 读出
# --------------------------------------------------------------------------

class TestFixtureElf32(unittest.TestCase):
    def test_fixture_elf32(self):
        sections = {
            ".text": b"\x00\x01\x02\x03" * 4,
            ".modinfo": b"license=GPL\x00",
            ".data": b"AB",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "fake.ko")
            write_fake_elf32ko(path, sections)
            from elftools.elf.elffile import ELFFile
            with open(path, "rb") as fh:
                elf = ELFFile(fh)
                self.assertEqual(elf.header["e_type"], "ET_REL")
                self.assertEqual(elf.header["e_machine"], "EM_ARM")
                found = {}
                for sec in elf.iter_sections():
                    if sec["sh_type"] == "SHT_NULL":
                        continue
                    found[sec.name] = sec
                for name, data in sections.items():
                    self.assertIn(name, found)
                    with open(path, "rb") as fh2:
                        fh2.seek(found[name]["sh_offset"])
                        self.assertEqual(fh2.read(found[name]["sh_size"]), data)
            # 工具自身的节字节读取函数与 pyelftools 口径一致
            blob_map = cb.elf_section_bytes(path)
            for name, data in sections.items():
                self.assertEqual(blob_map.get(name), [data])


# --------------------------------------------------------------------------
# 3.2 config 五类分类
# --------------------------------------------------------------------------

class TestConfigCategories(unittest.TestCase):
    def test_config_categories(self):
        archive_text = "\n".join([
            "CONFIG_ARM=y",
            "CONFIG_MTD=y",
            "CONFIG_BLK_DEV_LOOP=m",
            "CONFIG_CC_HAS_ASM_GOTO=y",
            "CONFIG_TOOLS_SUPPORT_SYMBOLIC=y",
            "CONFIG_UNUSED_OLD=y",
            "# CONFIG_FOO is not set",
            "this line is garbage and must be ignored",
        ])
        rebuilt_text = "\n".join([
            "CONFIG_ARM=y",
            "CONFIG_MTD=n",
            "CONFIG_BLK_DEV_LOOP=m",
            "CONFIG_CC_HAS_ASM_GOTO=n",
            "CONFIG_TOOLS_SUPPORT_SYMBOLIC=y",
            "# CONFIG_FOO is not set",
            "CONFIG_NEW_SYM=y",
        ])
        report = cb.compare_config_maps(cb.parse_config(archive_text),
                                        cb.parse_config(rebuilt_text))
        self.assertEqual(report["same"],
                         ["CONFIG_ARM", "CONFIG_BLK_DEV_LOOP", "CONFIG_FOO"])
        self.assertEqual(report["value_diff"], ["CONFIG_MTD: y -> n"])
        self.assertEqual(report["archive_only"], ["CONFIG_UNUSED_OLD"])
        self.assertEqual(report["rebuilt_only"], ["CONFIG_NEW_SYM"])
        self.assertEqual(report["probe_list"],
                         ["CONFIG_CC_HAS_ASM_GOTO: y -> n",
                          "CONFIG_TOOLS_SUPPORT_SYMBOLIC: y -> y"])
        # 探测型符号只进 probe_list，不进其它清单
        for probe in ("CONFIG_CC_HAS_ASM_GOTO", "CONFIG_TOOLS_SUPPORT_SYMBOLIC"):
            self.assertNotIn(probe, report["same"])
            self.assertNotIn(probe, report["archive_only"])
            self.assertNotIn(probe, report["rebuilt_only"])
            self.assertFalse(any(entry.startswith(probe + ":")
                                 for entry in report["value_diff"]))
        # 并集 8 个符号，same 3 个 → 0.375
        self.assertEqual(report["same_ratio"], 0.375)
        # 值为等号后原样字符串 / not set 记 "n"
        symbols = cb.parse_config(archive_text)
        self.assertEqual(symbols["CONFIG_MTD"], "y")
        self.assertEqual(symbols["CONFIG_FOO"], "n")


# --------------------------------------------------------------------------
# 3.3 banner 白名单：段③永不记违约
# --------------------------------------------------------------------------

class TestBannerWhitelist(unittest.TestCase):
    def test_banner_whitelist(self):
        # 仅段③的 REVISION 变 → 无违约，判定为 true
        rev_alt = BASE_BANNER.replace(b"r0-76823685b", b"r0-fa6134e5")
        banner_rev = cb.compare_banners(BASE_BANNER, rev_alt)
        self.assertEqual(banner_rev["violations"], [])
        self.assertTrue(cb.banner_three_segments_equal(banner_rev))
        self.assertEqual(banner_rev["seg3_archive"],
                         "(gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b))")
        self.assertEqual(banner_rev["seg3_rebuilt"],
                         "(gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-fa6134e5))")
        # 段③超出白名单（编译器版本不同）→ 记 seg3 违约、判定为 false；段①②④仍 equal
        seg3_alt = (b"Linux version 5.4.213 (mosheng@mosheng) "
                    b"(gcc version 9.2.1 (OpenWrt GCC 9.2.1 r123abcd)) "
                    b"#0 SMP PREEMPT Thu Apr 11 10:42:12 2024")
        banner = cb.compare_banners(BASE_BANNER, seg3_alt)
        self.assertEqual(banner["violations"], ["seg3"])
        self.assertFalse(cb.banner_three_segments_equal(banner))
        self.assertEqual(banner["seg1"], {
            "archive": "Linux version 5.4.213",
            "rebuilt": "Linux version 5.4.213",
            "equal": True})
        self.assertEqual(banner["seg3_archive"],
                         "(gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b))")
        self.assertEqual(banner["seg3_rebuilt"],
                         "(gcc version 9.2.1 (OpenWrt GCC 9.2.1 r123abcd))")
        # REVISION 形态不符（r1- 前缀）同样记 seg3
        bad_rev = BASE_BANNER.replace(b"r0-76823685b", b"r1-76823685b")
        self.assertEqual(cb.compare_banners(BASE_BANNER, bad_rev)["violations"],
                         ["seg3"])
        self.assertEqual(banner["seg4"], {
            "archive": "#0 SMP PREEMPT Thu Apr 11 10:42:12 2024",
            "rebuilt": "#0 SMP PREEMPT Thu Apr 11 10:42:12 2024",
            "equal": True})
        # 段②变 → 违约 seg2，三段相等判定为 false
        seg2_alt = (b"Linux version 5.4.213 (builder@ci-host) "
                    b"(gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b)) "
                    b"#0 SMP PREEMPT Thu Apr 11 10:42:12 2024")
        banner2 = cb.compare_banners(BASE_BANNER, seg2_alt)
        self.assertEqual(banner2["violations"], ["seg2"])
        self.assertFalse(cb.banner_three_segments_equal(banner2))
        # 解析不出 banner → banner_unparsed
        banner3 = cb.compare_banners(BASE_BANNER, b"no banner here at all\x00")
        self.assertEqual(banner3["violations"], ["banner_unparsed"])
        self.assertFalse(cb.banner_three_segments_equal(banner3))


# --------------------------------------------------------------------------
# 3.4 / 3.4b 模块三分类与分母下限
# --------------------------------------------------------------------------

class TestModuleThreeClasses(unittest.TestCase):
    def test_module_three_classes(self):
        with tempfile.TemporaryDirectory() as tmp:
            arch_dir = os.path.join(tmp, "arch")
            reb_dir = os.path.join(tmp, "reb")
            os.makedirs(arch_dir)
            os.makedirs(reb_dir)
            # 全等
            same_sections = {".text": b"\x01\x02\x03\x04",
                             ".modinfo": b"a=1\x00"}
            write_fake_elf32ko(os.path.join(arch_dir, "same.ko"), same_sections)
            write_fake_elf32ko(os.path.join(reb_dir, "same.ko"), same_sections)
            # 仅 .modinfo 不等 → non_code_only
            write_fake_elf32ko(os.path.join(arch_dir, "mod.ko"),
                               {".text": b"\x0a\x0b", ".modinfo": b"a=1\x00"})
            write_fake_elf32ko(os.path.join(reb_dir, "mod.ko"),
                               {".text": b"\x0a\x0b", ".modinfo": b"a=2\x00"})
            # .text 不等 → code_diff
            write_fake_elf32ko(os.path.join(arch_dir, "code.ko"),
                               {".text": b"\x01\x02\x03\x04", ".modinfo": b"a=1\x00"})
            write_fake_elf32ko(os.path.join(reb_dir, "code.ko"),
                               {".text": b"\x09\x08\x07\x06", ".modinfo": b"a=1\x00"})
            report = cb.compare_module_sets(cb.map_archive_modules(arch_dir),
                                            cb.map_archive_modules(reb_dir))
            self.assertEqual(report["matched"], 3)
            # denominator_low = matched < 100，3 个匹配时必为 true
            self.assertTrue(report["denominator_low"])
            self.assertEqual(report["all_equal"], ["same.ko"])
            self.assertEqual(report["non_code_only"],
                             [{"name": "mod.ko", "sections": [".modinfo"]}])
            self.assertEqual(report["code_diff"],
                             [{"name": "code.ko", "sections": [".text"]}])
            self.assertEqual(report["archive_only"], [])
            self.assertEqual(report["rebuilt_only"], [])
            # 任一侧 ELF 解析失败 → code_diff + ["<unparseable>"]
            junk1 = os.path.join(tmp, "junk1.ko")
            junk2 = os.path.join(tmp, "junk2.ko")
            write_file(junk1, b"not an elf at all\x00")
            write_file(junk2, b"not an elf either\x00")
            res = cb.compare_module_pair(junk1, junk2)
            self.assertEqual(res, {"category": "code_diff",
                                   "sections": ["<unparseable>"]})
            res2 = cb.compare_module_pair(os.path.join(arch_dir, "code.ko"), junk1)
            self.assertEqual(res2, {"category": "code_diff",
                                    "sections": ["<unparseable>"]})


class TestDenominatorLow(unittest.TestCase):
    def test_denominator_low(self):
        with tempfile.TemporaryDirectory() as tmp:
            arch_dir = os.path.join(tmp, "arch")
            reb_dir = os.path.join(tmp, "reb")
            os.makedirs(arch_dir)
            os.makedirs(reb_dir)
            payload = b"identical module payload\x00"
            for i in range(60):
                name = "mod%02d.ko" % i
                write_file(os.path.join(arch_dir, name), payload)
                write_file(os.path.join(reb_dir, name), payload)
            report = cb.compare_module_sets(cb.map_archive_modules(arch_dir),
                                            cb.map_archive_modules(reb_dir))
            self.assertEqual(report["matched"], 60)
            self.assertTrue(report["denominator_low"])
            self.assertEqual(len(report["all_equal"]), 60)
            # 七项中 module_rate_ge_95 在 matched<100 时必须为 false
            cfg = {"value_diff": [], "archive_only": [], "rebuilt_only": []}
            image = {
                "size_archive": 100, "size_rebuilt": 100,
                "banner": {"seg1": {"equal": True}, "seg2": {"equal": True},
                           "seg4": {"equal": True}, "violations": []},
                "strings_diff": {"unknown": {"archive_only": 0,
                                             "rebuilt_only": 0}},
            }
            tier = cb.build_g0_tier_check(cfg, image, report)
            self.assertFalse(tier["matched_ge_100"])
            self.assertFalse(tier["module_rate_ge_95"])
            # 经 tar 解包路径复核（重建侧夹具写成 modules-rstrip.tar.gz）
            tar_path = os.path.join(tmp, "modules-rstrip.tar.gz")
            make_tar_gz([("./mod%02d.ko" % i, payload) for i in range(60)], tar_path)
            with tempfile.TemporaryDirectory() as ext:
                reb_map = cb.extract_modules_tar(tar_path, ext)
                report_tar = cb.compare_module_sets(
                    cb.map_archive_modules(arch_dir), reb_map)
            self.assertEqual(report_tar["matched"], 60)
            self.assertTrue(report_tar["denominator_low"])
            self.assertEqual(len(report_tar["all_equal"]), 60)


# --------------------------------------------------------------------------
# 3.5 字符串差集：known/unknown 分类、样例上限、nonbanner 只看 unknown
# --------------------------------------------------------------------------

class TestStringsDiff(unittest.TestCase):
    def test_strings_diff(self):
        known_str = b"toolchain OpenWrt GCC 7.5.0 r0-76823685b build stamp"
        unknown_str = b"MYSTERY_UNKNOWN_TOKEN_ABC"
        empty_reb = b"\x00\x01\x02"  # 无可打印串（<6 字符）

        # 场景 A：仅 known 差异 → unknown 两向为 0 → nonbanner_string_diff_eq_0 为 true
        arch_a = b"\x00" + known_str + b"\x00"
        diff_a = cb.strings_diff(arch_a, empty_reb)
        self.assertEqual(diff_a["known"]["archive_only"], 1)
        self.assertEqual(diff_a["known"]["rebuilt_only"], 0)
        self.assertEqual(diff_a["unknown"]["archive_only"], 0)
        self.assertEqual(diff_a["unknown"]["rebuilt_only"], 0)
        self.assertEqual(diff_a["samples"]["known"]["archive_only"],
                         [known_str.decode("ascii")])

        # 场景 B：加入 unknown 串 → unknown archive_only=1
        arch_b = b"\x00" + known_str + b"\x00" + unknown_str + b"\x00"
        diff_b = cb.strings_diff(arch_b, empty_reb)
        self.assertEqual(diff_b["known"]["archive_only"], 1)
        self.assertEqual(diff_b["unknown"]["archive_only"], 1)
        self.assertEqual(diff_b["samples"]["unknown"]["archive_only"],
                         [unknown_str.decode("ascii")])

        cfg = {"value_diff": [], "archive_only": [], "rebuilt_only": []}
        modules = {"matched": 0, "all_equal": []}
        banner = {"seg1": {"equal": True}, "seg2": {"equal": True},
                  "seg4": {"equal": True}, "violations": []}
        tier_a = cb.build_g0_tier_check(
            cfg, {"size_archive": 0, "size_rebuilt": 0, "banner": banner,
                  "strings_diff": diff_a}, modules)
        tier_b = cb.build_g0_tier_check(
            cfg, {"size_archive": 0, "size_rebuilt": 0, "banner": banner,
                  "strings_diff": diff_b}, modules)
        self.assertTrue(tier_a["nonbanner_string_diff_eq_0"])
        self.assertFalse(tier_b["nonbanner_string_diff_eq_0"])

        # 样例上限 50：60 个 unknown 串 → 计数 60、样例恰 50 条（排序前 50）
        many_unknown = b"".join(
            b"UNK%03d_padding_string\x00" % i for i in range(60))
        diff_c = cb.strings_diff(many_unknown, empty_reb)
        self.assertEqual(diff_c["unknown"]["archive_only"], 60)
        expected_samples = sorted(
            ("UNK%03d_padding_string" % i) for i in range(60))[:50]
        self.assertEqual(diff_c["samples"]["unknown"]["archive_only"],
                         expected_samples)
        self.assertEqual(len(diff_c["samples"]["unknown"]["archive_only"]), 50)


# --------------------------------------------------------------------------
# 3.6 vmlinux.gz 与 summary 一致性（integrity）
# --------------------------------------------------------------------------

class TestVmlinuxConsistency(unittest.TestCase):
    def test_vmlinux_consistency(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload = b"fake vmlinux payload\x00" * 100
            gz_path = os.path.join(tmp, "vmlinux.gz")
            with gzip.open(gz_path, "wb") as fh:
                fh.write(payload)
            good_sha = hashlib.sha256(payload).hexdigest()

            # sha 不符 → violations 含 vmlinux_sha_mismatch
            summary_bad = cb.parse_summary(
                "vmlinux_sha256=%s\nvmlinux_size=%d\n"
                % ("0" * 64, len(payload)))
            integ = cb.check_integrity(summary_bad, gz_path)
            self.assertFalse(integ["vmlinux_sha_ok"])
            self.assertTrue(integ["vmlinux_size_ok"])
            self.assertIn("vmlinux_sha_mismatch", integ["violations"])

            # sha 与 size 均相符 → violations 为空
            summary_good = cb.parse_summary(
                "vmlinux_sha256=%s\nvmlinux_size=%d\n"
                % (good_sha, len(payload)))
            integ2 = cb.check_integrity(summary_good, gz_path)
            self.assertTrue(integ2["vmlinux_sha_ok"])
            self.assertTrue(integ2["vmlinux_size_ok"])
            self.assertEqual(integ2["violations"], [])

            # 值后还有空格与其它内容 → 只取第一段
            summary_junk = cb.parse_summary(
                "vmlinux_sha256=%s trailing junk here\nvmlinux_size=%d\n"
                % (good_sha, len(payload)))
            self.assertEqual(summary_junk["vmlinux_sha256"], good_sha)
            integ3 = cb.check_integrity(summary_junk, gz_path)
            self.assertEqual(integ3["violations"], [])

            # size 不符 → vmlinux_size_mismatch
            summary_bad_size = cb.parse_summary(
                "vmlinux_sha256=%s\nvmlinux_size=%d\n"
                % (good_sha, len(payload) + 1))
            integ4 = cb.check_integrity(summary_bad_size, gz_path)
            self.assertTrue(integ4["vmlinux_sha_ok"])
            self.assertFalse(integ4["vmlinux_size_ok"])
            self.assertIn("vmlinux_size_mismatch", integ4["violations"])

            # ko-list.txt 行数与主变体 tar 成员数核对
            ko_path = os.path.join(tmp, "ko-list.txt")
            write_file(ko_path, b"a.ko\nb.ko\n")
            integ5 = cb.check_integrity(summary_good, gz_path,
                                        ko_list_path=ko_path,
                                        main_member_count=5)
            self.assertIn("ko_list_count_mismatch", integ5["violations"])
            integ6 = cb.check_integrity(summary_good, gz_path,
                                        ko_list_path=ko_path,
                                        main_member_count=2)
            self.assertNotIn("ko_list_count_mismatch", integ6["violations"])


# --------------------------------------------------------------------------
# 3.7 / 3.7b 缺失输入退出码 2 与可选输入缺失
# --------------------------------------------------------------------------

class TestMissingInputs(unittest.TestCase):
    def _argv(self, rebuilt, archive, out, tree="unittest"):
        return ["--rebuilt", rebuilt, "--archive", archive,
                "--tree", tree, "--out", out]

    def test_missing_inputs_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            # 情形 1：--rebuilt 缺 Image
            rb = os.path.join(tmp, "rebuilt1")
            ar = os.path.join(tmp, "archive1")
            build_rebuilt_fixture(rb)
            build_archive_fixture(ar, kos={"tun.ko": b"module payload tun\x00"})
            os.remove(os.path.join(rb, "Image"))
            code, so, se = run_main(self._argv(rb, ar, os.path.join(tmp, "out1")))
            self.assertEqual(code, 2)
            self.assertIn("Image", so + se)
            self.assertNotIn("Traceback", so + se)

            # 情形 2：--rebuilt 缺 modules-rstrip.tar.gz
            rb2 = os.path.join(tmp, "rebuilt2")
            ar2 = os.path.join(tmp, "archive2")
            build_rebuilt_fixture(rb2)
            build_archive_fixture(ar2, kos={"tun.ko": b"module payload tun\x00"})
            os.remove(os.path.join(rb2, "modules-rstrip.tar.gz"))
            code, so, se = run_main(self._argv(rb2, ar2, os.path.join(tmp, "out2")))
            self.assertEqual(code, 2)
            self.assertIn("modules-rstrip.tar.gz", so + se)
            self.assertNotIn("Traceback", so + se)

            # 情形 3：--archive 缺 kernel-config.txt
            rb3 = os.path.join(tmp, "rebuilt3")
            ar3 = os.path.join(tmp, "archive3")
            build_rebuilt_fixture(rb3)
            build_archive_fixture(ar3, kos={"tun.ko": b"module payload tun\x00"})
            os.remove(os.path.join(ar3, "kernel-config", "kernel-config.txt"))
            code, so, se = run_main(self._argv(rb3, ar3, os.path.join(tmp, "out3")))
            self.assertEqual(code, 2)
            self.assertIn("kernel-config.txt", so + se)
            self.assertNotIn("Traceback", so + se)

    def test_argparse_error_exit_2(self):
        # 缺必填参数 / --tree 非法：同样走 ERROR: 通道，退出码 2、无 traceback
        code, so, se = run_main([])
        self.assertEqual(code, 2)
        self.assertTrue(se.startswith("ERROR:"), "stderr 须以 ERROR: 开头：%r" % se[:80])
        self.assertNotIn("Traceback", so + se)
        with tempfile.TemporaryDirectory() as tmp:
            code, so, se = run_main(["--rebuilt", tmp, "--archive", tmp,
                                     "--tree", "bad tree!", "--out",
                                     os.path.join(tmp, "o")])
            self.assertEqual(code, 2)
            self.assertTrue(se.startswith("ERROR:"), "stderr 须以 ERROR: 开头：%r" % se[:80])
            self.assertEqual(so, "")
            self.assertFalse(os.path.exists(os.path.join(tmp, "o")))

    def test_optional_inputs_missing_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            rb = os.path.join(tmp, "rebuilt")
            ar = os.path.join(tmp, "archive")
            build_rebuilt_fixture(rb, with_noks=False, with_raw=False,
                                  with_ko_list=False)
            build_archive_fixture(ar, kos={"tun.ko": b"module payload tun\x00"})
            out = os.path.join(tmp, "out")
            code, so, se = run_main(self._argv(rb, ar, out))
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", so + se)
            json_path = os.path.join(out, "compare-unittest.json")
            self.assertTrue(os.path.isfile(json_path))
            with open(json_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertIsNone(data["modules"]["noks_compare"])
            self.assertEqual(data["modules"]["raw_inventory"],
                             {"archive_only_sections": {},
                              "rebuilt_only_sections": {}})
            self.assertIn("REPORT_OK", so)


# --------------------------------------------------------------------------
# 3.8 端到端合成重放（完整 CLI 路径 + 全部 JSON 键）
# --------------------------------------------------------------------------

class TestEndToEndSynthetic(unittest.TestCase):
    def test_end_to_end_synthetic(self):
        with tempfile.TemporaryDirectory() as tmp:
            rb = os.path.join(tmp, "rebuilt")
            ar = os.path.join(tmp, "archive")
            out = os.path.join(tmp, "out")

            def ko_bytes(sections):
                scratch = os.path.join(tmp, "scratch.ko")
                write_fake_elf32ko(scratch, sections)
                with open(scratch, "rb") as fh:
                    return fh.read()

            same_sec = {".text": b"\x01\x02\x03\x04", ".modinfo": b"a=1\x00"}
            arch_kos = {
                "same.ko": ko_bytes(same_sec),
                "mod.ko": ko_bytes({".text": b"\x0a\x0b",
                                    ".modinfo": b"a=1\x00"}),
                "code.ko": ko_bytes({".text": b"\x01\x02\x03\x04",
                                     ".modinfo": b"a=1\x00"}),
            }
            main_kos = {
                "same.ko": ko_bytes(same_sec),
                "mod.ko": ko_bytes({".text": b"\x0a\x0b",
                                    ".modinfo": b"a=2\x00"}),
                "code.ko": ko_bytes({".text": b"\x09\x08\x07\x06",
                                     ".modinfo": b"a=1\x00"}),
            }
            noks_kos = {
                "same.ko": ko_bytes(same_sec),
                "mod.ko": ko_bytes({".text": b"\x0a\x0b",
                                    ".modinfo": b"a=9\x00"}),
            }
            raw_kos = {
                "same.ko": ko_bytes({".text": b"\x01\x02\x03\x04",
                                     ".modinfo": b"a=1\x00",
                                     ".comment": b"GCC\x00"}),
                "mod.ko": ko_bytes({".text": b"\x0a\x0b",
                                    ".modinfo": b"a=2\x00",
                                    ".comment": b"GCC\x00"}),
                "code.ko": ko_bytes({".text": b"\x09\x08\x07\x06",
                                     ".modinfo": b"a=1\x00",
                                     ".comment": b"GCC\x00"}),
            }
            rebuilt_image = (b"\x00" + BASE_BANNER
                             + b"\x00synthetic rebuild trailing filler\x00")
            archive_image = b"\x00" + BASE_BANNER + b"\x00"

            build_rebuilt_fixture(rb, image=rebuilt_image, main_kos=main_kos,
                                  noks_kos=noks_kos, raw_kos=raw_kos,
                                  with_noks=True, with_raw=True,
                                  with_ko_list=True)
            build_archive_fixture(ar, image=archive_image, kos=arch_kos)
            code, so, se = run_main(["--rebuilt", rb, "--archive", ar,
                                     "--tree", "e2e", "--out", out])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", so + se)
            self.assertIn("REPORT_OK", so)

            md_path = os.path.join(out, "compare-e2e.md")
            json_path = os.path.join(out, "compare-e2e.json")
            self.assertTrue(os.path.isfile(md_path))
            self.assertTrue(os.path.isfile(json_path))
            with open(json_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)

            # 顶层与分节键齐全
            for key in ("tree", "config", "image", "modules", "g0_summary",
                        "g0_tier_check", "integrity"):
                self.assertIn(key, data)
            self.assertEqual(data["tree"], "e2e")
            for key in ("same", "value_diff", "archive_only", "rebuilt_only",
                        "probe_list", "same_ratio"):
                self.assertIn(key, data["config"])
            for key in ("size_archive", "size_rebuilt", "sha_equal", "banner",
                        "strings_diff"):
                self.assertIn(key, data["image"])
            for key in ("seg1", "seg2", "seg3_archive", "seg3_rebuilt",
                        "seg4", "violations"):
                self.assertIn(key, data["image"]["banner"])
            for key in ("known", "unknown", "samples"):
                self.assertIn(key, data["image"]["strings_diff"])
            for key in ("matched", "denominator_low", "all_equal",
                        "non_code_only", "code_diff", "archive_only",
                        "rebuilt_only", "noks_compare", "raw_inventory"):
                self.assertIn(key, data["modules"])
            for key in ("config_same_ratio", "module_all_equal_ratio",
                        "image_equal"):
                self.assertIn(key, data["g0_summary"])
            for key in ("vmlinux_sha_ok", "vmlinux_size_ok", "violations"):
                self.assertIn(key, data["integrity"])

            # 七项布尔齐全且类型正确
            tier = data["g0_tier_check"]
            for key in ("module_rate_ge_95", "matched_ge_100",
                        "config_diff_le_20", "only_sets_le_10",
                        "image_size_diff_le_8", "nonbanner_string_diff_eq_0",
                        "banner_three_segments_equal"):
                self.assertIn(key, tier)
                self.assertIsInstance(tier[key], bool)
            self.assertTrue(tier["banner_three_segments_equal"])

            # 端到端路径下模块三分类复现
            self.assertEqual(data["modules"]["matched"], 3)
            self.assertEqual(data["modules"]["all_equal"], ["same.ko"])
            self.assertEqual([e["name"] for e in data["modules"]["non_code_only"]],
                             ["mod.ko"])
            self.assertEqual(data["modules"]["non_code_only"][0]["sections"],
                             [".modinfo"])
            self.assertEqual([e["name"] for e in data["modules"]["code_diff"]],
                             ["code.ko"])
            self.assertEqual(data["modules"]["code_diff"][0]["sections"],
                             [".text"])
            # noks 对照三计数
            self.assertEqual(data["modules"]["noks_compare"],
                             {"all_equal": 1, "non_code_only": 1,
                              "code_diff": 0})
            # raw_inventory 两张表存在且统计到 .comment 多出
            inv = data["modules"]["raw_inventory"]
            self.assertIn("archive_only_sections", inv)
            self.assertIn("rebuilt_only_sections", inv)
            self.assertEqual(inv["rebuilt_only_sections"].get(".comment"), 3)

            # vmlinux.gz 与 summary 自洽 → integrity 无违约
            self.assertTrue(data["integrity"]["vmlinux_sha_ok"])
            self.assertTrue(data["integrity"]["vmlinux_size_ok"])
            self.assertEqual(data["integrity"]["violations"], [])
            self.assertEqual(data["g0_summary"]["image_equal"],
                             data["image"]["sha_equal"])

            # Markdown 报告与 JSON 同源：含 G0 七行判定与关键节标题
            with open(md_path, "r", encoding="utf-8") as fh:
                md = fh.read()
            for key in tier:
                self.assertIn(key, md)
            for section in ("## G0 分项判定", "## g0_summary", "## config 比对",
                            "## Image 比对", "## 模块比对", "## 对照段",
                            "## 数据一致性"):
                self.assertIn(section, md)


# --------------------------------------------------------------------------
# 3.9 真实归档重放（需 V20_ARCHIVE_DIR）
# --------------------------------------------------------------------------

class TestRealArchiveReplay(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("V20_ARCHIVE_DIR"), "需要 V20_ARCHIVE_DIR")
    def test_real_archive_replay(self):
        arc = os.environ["V20_ARCHIVE_DIR"]
        fit_path = os.path.join(arc, "kernel-config", "kernel-mtd22.bin")
        cfg_path = os.path.join(arc, "kernel-config", "kernel-config.txt")
        mod_dir = os.path.join(arc, "rom-tree", "extracted", "lib", "modules",
                               "5.4.213")
        # 归档 Image 字节数
        image = cb.extract_archive_image(fit_path)
        self.assertEqual(len(image), 7935488)
        # banner 四段
        banner = cb.parse_banner(image)
        self.assertIsNotNone(banner)
        self.assertEqual(banner["seg1"], "Linux version 5.4.213")
        self.assertEqual(banner["seg2"], "(mosheng@mosheng)")
        self.assertEqual(banner["seg3"],
                         "(gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b))")
        self.assertEqual(banner["seg4"],
                         "#0 SMP PREEMPT Thu Apr 11 10:42:12 2024")
        # config：总行数与值为 m 的符号数
        text = cb.read_text(cfg_path)
        self.assertEqual(len(text.splitlines()), 4730)
        symbols = cb.parse_config(text)
        self.assertEqual(sum(1 for v in symbols.values() if v == "m"), 147)
        # 归档 .ko 数
        ko_map = cb.map_archive_modules(mod_dir)
        self.assertEqual(len(ko_map), 154)


# --------------------------------------------------------------------------
# 3.10 tar 路径穿越拒绝
# --------------------------------------------------------------------------

class TestTarPathTraversal(unittest.TestCase):
    def test_tar_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            rb = os.path.join(tmp, "rebuilt")
            ar = os.path.join(tmp, "archive")
            build_rebuilt_fixture(rb)
            build_archive_fixture(ar, kos={"tun.ko": b"module payload tun\x00"})
            # 主变体 tar 换成含 ../ 穿越成员的
            make_tar_gz([("./ok.ko", b"ok payload\x00"),
                         ("../evil.ko", b"evil\x00")],
                        os.path.join(rb, "modules-rstrip.tar.gz"))
            before = set(os.listdir(tmp))
            out = os.path.join(tmp, "out")
            code, so, se = run_main(["--rebuilt", rb, "--archive", ar,
                                     "--tree", "trav", "--out", out])
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", so + se)
            first_line = (so + se).strip().splitlines()[0]
            self.assertTrue(first_line.startswith("ERROR:"),
                            "首行应以 ERROR: 开头：%r" % first_line)
            # 不在临时目录之外留下任何文件
            self.assertEqual(set(os.listdir(tmp)), before)
            self.assertFalse(os.path.exists(os.path.join(tmp, "evil.ko")))
            self.assertFalse(os.path.exists(os.path.join(tmp, "out")))


# --------------------------------------------------------------------------
# 3.12 损坏输入与输出路径错误一律 fail-closed（code-review 规范轴缺陷回归）
# --------------------------------------------------------------------------

class TestFailClosed(unittest.TestCase):
    def _argv(self, rebuilt, archive, out):
        return ["--rebuilt", rebuilt, "--archive", archive, "--tree", "fc",
                "--out", out]

    def _fixtures(self, tmp):
        rb = os.path.join(tmp, "rebuilt")
        ar = os.path.join(tmp, "archive")
        build_rebuilt_fixture(rb)
        build_archive_fixture(ar, kos={"tun.ko": b"module payload tun\x00"})
        return rb, ar

    @staticmethod
    def _flip_mid(path):
        with open(path, "rb") as fh:
            data = fh.read()
        mid = len(data) // 2
        write_file(path, data[:mid] + bytes([data[mid] ^ 0xFF]) + data[mid + 1:])
        return data

    def test_corrupt_modules_tar_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            rb, ar = self._fixtures(tmp)
            tar_path = os.path.join(rb, "modules-rstrip.tar.gz")
            data = self._flip_mid(tar_path)
            out = os.path.join(tmp, "out1")
            code, so, se = run_main(self._argv(rb, ar, out))
            self.assertEqual(code, 2)
            self.assertTrue(se.startswith("ERROR:"), "stderr 须以 ERROR: 开头：%r" % se[:120])
            self.assertNotIn("Traceback", so + se)
            self.assertNotIn("REPORT_OK", so)
            self.assertFalse(os.path.exists(out))
            # 截断（下载不完整）：同样 exit 2
            write_file(tar_path, data[:len(data) - 20])
            code, so, se = run_main(self._argv(rb, ar, os.path.join(tmp, "out2")))
            self.assertEqual(code, 2)
            self.assertTrue(se.startswith("ERROR:"))
            self.assertNotIn("Traceback", so + se)

    def test_corrupt_vmlinux_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            rb, ar = self._fixtures(tmp)
            self._flip_mid(os.path.join(rb, "vmlinux.gz"))
            code, so, se = run_main(self._argv(rb, ar, os.path.join(tmp, "out")))
            self.assertEqual(code, 2)
            self.assertTrue(se.startswith("ERROR:"), "stderr 须以 ERROR: 开头：%r" % se[:120])
            self.assertNotIn("Traceback", so + se)

    def test_out_path_errors_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            rb, ar = self._fixtures(tmp)
            # --out 是已存在的普通文件
            as_file = os.path.join(tmp, "i-am-a-file")
            write_file(as_file, b"x")
            code, so, se = run_main(self._argv(rb, ar, as_file))
            self.assertEqual(code, 2)
            self.assertTrue(se.startswith("ERROR:"))
            self.assertNotIn("Traceback", so + se)
            # --out 的父路径是普通文件
            code, so, se = run_main(self._argv(rb, ar, os.path.join(as_file, "sub")))
            self.assertEqual(code, 2)
            self.assertTrue(se.startswith("ERROR:"))
            self.assertNotIn("Traceback", so + se)
            self.assertEqual(so, "")


if __name__ == "__main__":
    unittest.main()
