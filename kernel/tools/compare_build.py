#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PC 端保真比对工具（v20 计划任务 3 / T3）。

把 CI 上重建出来的内核产物（--rebuilt）与原厂归档（--archive，只读）逐项比对，
在 --out 下写 compare-<tree>.md 与 compare-<tree>.json，并打印
``REPORT_OK <json 路径>``。

退出码语义（冻结，不得调整）：
  0 = 正常出报告（有差异也是数据，不判红）；
  2 = 输入缺失或解析失败——逐行向 stderr 打印以 ``MISSING: `` 或 ``ERROR:`` 开头的
      说明，不抛 traceback。损坏的输入（tar.gz / vmlinux.gz 校验不过）一律归此类。

只依赖标准库 + pyelftools；``main(argv) -> int`` 返回退出码，不 sys.exit。
"""

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import zlib
from collections import Counter

from elftools.elf.elffile import ELFFile

# ---- 归档 FIT 的已知布局（2026-12-19 对原厂 FIT 实测，冻结） ----
FIT_MAGIC = b"\xd0\x0d\xfe\xed"
KERNEL1_OFFSET = 228
KERNEL1_SIZE = 3871492

CONFIG_SET_RE = re.compile(r"^CONFIG_([A-Za-z0-9_]+)=(.*)$")
CONFIG_UNSET_RE = re.compile(r"^# CONFIG_([A-Za-z0-9_]+) is not set$")
PROBE_RE = re.compile(r"^CONFIG_(CC_HAS_|CC_CAN_LINK|TOOLS_SUPPORT_)")
BANNER_SEARCH_RE = re.compile(rb"Linux version [\x20-\x7e]*")
BANNER_PARSE_RE = re.compile(
    rb"Linux version (\S+) \(([^()\s]+)\) \((.*)\) #(\d+) (.*)", re.DOTALL)
PRINTABLE_RUN_RE = re.compile(rb"[\x20-\x7e]{6,}")
R0_RE = re.compile(r"r0-[0-9a-f]+")
# 段③白名单形态：编译器版本与 pkgversion 前缀必须逐字相符，只有 REVISION（r0-<hex>）允许不同
SEG3_WHITELIST_RE = re.compile(
    r"^\(gcc version 7\.5\.0 \(OpenWrt GCC 7\.5\.0 r0-[0-9a-f]+\)\)$")
KNOWN_MARK = "OpenWrt GCC 7.5.0"
MISSING_MARK = "<缺>"


class InputMissing(Exception):
    """必需输入缺失 → 退出码 2，打印 MISSING: <路径>。"""


class ToolError(Exception):
    """解析失败 → 退出码 2，打印 ERROR: <说明>。"""


# --------------------------------------------------------------------------
# 3.4 (a) config 逐符号比对
# --------------------------------------------------------------------------

def is_probe_symbol(name):
    """探测型符号：名字匹配 ^CONFIG_(CC_HAS_|CC_CAN_LINK|TOOLS_SUPPORT_)。"""
    return bool(PROBE_RE.match(name))


def parse_config(text):
    """解析内核 config 文本 → {符号全名: 值}。

    ``CONFIG_X=值`` → 值为等号后原样字符串；``# CONFIG_X is not set`` → "n"；
    其它行忽略。
    """
    symbols = {}
    for line in text.splitlines():
        m = CONFIG_SET_RE.match(line)
        if m:
            symbols["CONFIG_" + m.group(1)] = m.group(2)
            continue
        m = CONFIG_UNSET_RE.match(line)
        if m:
            symbols["CONFIG_" + m.group(1)] = "n"
    return symbols


def compare_config_maps(archive_symbols, rebuilt_symbols):
    """对两侧符号并集逐个分类，返回 config 报告字典（键名冻结）。"""
    same, value_diff, archive_only, rebuilt_only, probe_list = [], [], [], [], []
    for name in sorted(set(archive_symbols) | set(rebuilt_symbols)):
        if is_probe_symbol(name):
            probe_list.append("%s: %s -> %s" % (
                name,
                archive_symbols.get(name, MISSING_MARK),
                rebuilt_symbols.get(name, MISSING_MARK)))
            continue
        in_archive = name in archive_symbols
        in_rebuilt = name in rebuilt_symbols
        if in_archive and in_rebuilt:
            if archive_symbols[name] == rebuilt_symbols[name]:
                same.append(name)
            else:
                value_diff.append("%s: %s -> %s" % (
                    name, archive_symbols[name], rebuilt_symbols[name]))
        elif in_archive:
            archive_only.append(name)
        else:
            rebuilt_only.append(name)
    union_size = len(set(archive_symbols) | set(rebuilt_symbols))
    same_ratio = round(len(same) / union_size, 4) if union_size else 0.0
    return {
        "same": same,
        "value_diff": value_diff,
        "archive_only": archive_only,
        "rebuilt_only": rebuilt_only,
        "probe_list": probe_list,
        "same_ratio": same_ratio,
    }


# --------------------------------------------------------------------------
# 3.5 (b) banner 四段与可打印字符串集
# --------------------------------------------------------------------------

def parse_banner(image_bytes):
    """在 Image 字节里找第一段 Linux version 可打印串并解析成四段。

    返回 {"seg1","seg2","seg3","seg4"}；任一步解析不出 → None。
    段① = ``Linux version <ver>``；段② = ``(<user>@<host>)``（含括号）；
    段③ = 第二层括号内的 gcc 标识（含括号）；段④ = ``#<n> <flags> <时间戳>``。
    """
    m = BANNER_SEARCH_RE.search(image_bytes)
    if not m:
        return None
    m2 = BANNER_PARSE_RE.match(m.group(0))
    if not m2:
        return None
    ver, userhost, gcc, num, rest = m2.groups()
    return {
        "seg1": "Linux version %s" % ver.decode("ascii"),
        "seg2": "(%s)" % userhost.decode("ascii"),
        "seg3": "(%s)" % gcc.decode("ascii"),
        "seg4": "#%d %s" % (int(num), rest.decode("ascii")),
    }


def compare_banners(archive_image, rebuilt_image):
    """banner 四段对照。段①②④逐字相等断言；段③只有 REVISION 允许不同。

    段③两侧都必须落在白名单形态 ``gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-<hex>)``
    内——编译器版本或 pkgversion 前缀不同即记 ``seg3`` 违约。
    """
    arch = parse_banner(archive_image)
    reb = parse_banner(rebuilt_image)
    segs = {}
    for key in ("seg1", "seg2", "seg4"):
        a = arch[key] if arch else ""
        b = reb[key] if reb else ""
        equal = bool(arch) and bool(reb) and a == b
        segs[key] = {"archive": a, "rebuilt": b, "equal": equal}
    if arch is None or reb is None:
        # 任一侧解析不出 banner → 只记 banner_unparsed，三段相等判 false
        violations = ["banner_unparsed"]
    else:
        violations = [key for key in ("seg1", "seg2", "seg4")
                      if not segs[key]["equal"]]
        if not (SEG3_WHITELIST_RE.match(arch["seg3"])
                and SEG3_WHITELIST_RE.match(reb["seg3"])):
            violations.append("seg3")
    return {
        "seg1": segs["seg1"],
        "seg2": segs["seg2"],
        "seg3_archive": arch["seg3"] if arch else "",
        "seg3_rebuilt": reb["seg3"] if reb else "",
        "seg4": segs["seg4"],
        "violations": violations,
    }


def banner_three_segments_equal(banner):
    """banner 判定：段①②④都 equal，且段③无白名单外差异（无 seg3 违约）。"""
    return (all(banner["seg%d" % i]["equal"] for i in (1, 2, 4))
            and "seg3" not in banner["violations"])


def classify_string(s):
    """known：含 ``OpenWrt GCC 7.5.0`` 或匹配 ``r0-[0-9a-f]+``；否则 unknown。"""
    if KNOWN_MARK in s or R0_RE.search(s):
        return "known"
    return "unknown"


def strings_diff(archive_image, rebuilt_image):
    """可打印字符串集（>=6 字符）差集，按 known/unknown 分类计数与取样。"""
    arch_set = {s.decode("ascii") for s in PRINTABLE_RUN_RE.findall(archive_image)}
    reb_set = {s.decode("ascii") for s in PRINTABLE_RUN_RE.findall(rebuilt_image)}
    counts = {cls: {"archive_only": 0, "rebuilt_only": 0}
              for cls in ("known", "unknown")}
    samples = {cls: {"archive_only": [], "rebuilt_only": []}
               for cls in ("known", "unknown")}
    for direction, diff_set in (("archive_only", arch_set - reb_set),
                                ("rebuilt_only", reb_set - arch_set)):
        buckets = {"known": [], "unknown": []}
        for s in diff_set:
            buckets[classify_string(s)].append(s)
        for cls in ("known", "unknown"):
            counts[cls][direction] = len(buckets[cls])
            samples[cls][direction] = sorted(buckets[cls])[:50]
    return {"known": counts["known"], "unknown": counts["unknown"],
            "samples": samples}


# --------------------------------------------------------------------------
# 3.6 (c) 模块比对
# --------------------------------------------------------------------------

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def elf_section_bytes(path):
    """ELF 中"有文件映像的节"→ {节名: [原始字节, …]}。

    跳过第 0 节（SHT_NULL）与 SHT_NOBITS 节；按 sh_offset/sh_size 从文件读
    原始字节；同名节可能出现多次，按文件序收成列表。
    """
    result = {}
    with open(path, "rb") as fh:
        elf = ELFFile(fh)
        for sec in elf.iter_sections():
            sh_type = sec["sh_type"]
            if sh_type in ("SHT_NULL", "SHT_NOBITS"):
                continue
            fh.seek(sec["sh_offset"])
            blob = fh.read(sec["sh_size"])
            result.setdefault(sec.name, []).append(blob)
    return result


def elf_section_triples(path):
    """(节名, 节类型, 节大小) 三元组集合（跳过第 0 节），供 raw_inventory 用。"""
    triples = set()
    with open(path, "rb") as fh:
        elf = ELFFile(fh)
        for sec in elf.iter_sections():
            sh_type = sec["sh_type"]
            if sh_type == "SHT_NULL":
                continue
            triples.add((sec.name, sh_type, sec["sh_size"]))
    return triples


def diff_elf_section_bytes(arch_map, reb_map):
    """两节名并集里，任一侧缺该名或字节列表不等 → 该节"不等"。"""
    diff = []
    for name in sorted(set(arch_map) | set(reb_map)):
        a = arch_map.get(name)
        b = reb_map.get(name)
        if a is None or b is None or a != b:
            diff.append(name)
    return diff


def compare_module_pair(archive_path, rebuilt_path):
    """单个 matched 模块的三分类。

    返回 {"category": "all_equal"|"non_code_only"|"code_diff", "sections": […]}。
    任一侧 ELF 解析失败 → code_diff 且 sections 记 ["<unparseable>"]。
    """
    if sha256_file(archive_path) == sha256_file(rebuilt_path):
        return {"category": "all_equal", "sections": []}
    try:
        arch_map = elf_section_bytes(archive_path)
        reb_map = elf_section_bytes(rebuilt_path)
    except Exception:
        return {"category": "code_diff", "sections": ["<unparseable>"]}
    diff = diff_elf_section_bytes(arch_map, reb_map)
    if any(name.startswith(".text") for name in diff):
        category = "code_diff"
    else:
        category = "non_code_only"
    return {"category": category, "sections": diff}


def _ko_basename_map(root):
    """递归找 *.ko，按 basename 建映射（大小写敏感；重名时后者覆盖）。"""
    result = {}
    for dirpath, _dirs, files in os.walk(root):
        for fname in files:
            if fname.endswith(".ko"):
                result[fname] = os.path.join(dirpath, fname)
    return result


def map_archive_modules(module_dir):
    """归档侧：按 basename 建映射。"""
    return _ko_basename_map(module_dir)


def extract_modules_tar(tar_path, dest_dir):
    """重建侧：校验整包后解 tar（filter="data" 防路径穿越），收 .ko 成员。

    fail-closed：先把 gzip 流读到 EOF 校验 CRC 与长度（中段损坏的 tar 会被
    tarfile 在坏头处静默收尾，不校验就会带着缺失/被改的成员出报告）；任何解压、
    解包失败（含路径穿越、截断）→ ToolError（退出码 2）。
    """
    label = os.path.basename(tar_path)
    try:
        with open(tar_path, "rb") as fh:
            raw = gzip.decompress(fh.read())
    except (OSError, EOFError, zlib.error) as exc:
        raise ToolError("modules tar 的 gzip 校验失败（%s）：%s" % (label, exc))
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tf:
            members = tf.getmembers()
            for member in members:
                # 逐成员读到 EOF：数据区截断在此暴露
                src = tf.extractfile(member)
                if src is not None:
                    while src.read(1024 * 1024):
                        pass
            tf.extractall(dest_dir, members=members, filter="data")
    except (tarfile.TarError, OSError, EOFError, ValueError) as exc:
        raise ToolError("modules tar 解包失败（%s）：%s" % (label, exc))
    return _ko_basename_map(dest_dir)


def compare_module_sets(archive_map, rebuilt_map):
    """两侧 basename 映射比对 → matched 及三分类、两侧独有清单。"""
    arch_names = set(archive_map)
    reb_names = set(rebuilt_map)
    matched = sorted(arch_names & reb_names)
    all_equal, non_code_only, code_diff = [], [], []
    for name in matched:
        res = compare_module_pair(archive_map[name], rebuilt_map[name])
        if res["category"] == "all_equal":
            all_equal.append(name)
        elif res["category"] == "non_code_only":
            non_code_only.append({"name": name, "sections": res["sections"]})
        else:
            code_diff.append({"name": name, "sections": res["sections"]})
    return {
        "matched": len(matched),
        "denominator_low": len(matched) < 100,
        "all_equal": all_equal,
        "non_code_only": non_code_only,
        "code_diff": code_diff,
        "archive_only": sorted(arch_names - reb_names),
        "rebuilt_only": sorted(reb_names - arch_names),
    }


def count_module_classes(module_set):
    """noks 对照只出三个计数（不进判定）。"""
    return {
        "all_equal": len(module_set["all_equal"]),
        "non_code_only": len(module_set["non_code_only"]),
        "code_diff": len(module_set["code_diff"]),
    }


def build_raw_inventory(archive_map, raw_map, matched_names):
    """modules.tar.gz 存在时的信息段：matched 模块的节三元组差异统计。"""
    arch_only = Counter()
    reb_only = Counter()
    for name in matched_names:
        arch_path = archive_map.get(name)
        raw_path = raw_map.get(name)
        if arch_path is None or raw_path is None:
            continue
        try:
            arch_triples = elf_section_triples(arch_path)
            raw_triples = elf_section_triples(raw_path)
        except Exception:
            continue
        for sec_name, _sec_type, _sec_size in arch_triples - raw_triples:
            arch_only[sec_name] += 1
        for sec_name, _sec_type, _sec_size in raw_triples - arch_triples:
            reb_only[sec_name] += 1
    return {"archive_only_sections": dict(arch_only),
            "rebuilt_only_sections": dict(reb_only)}


def build_module_report(archive_map, rebuilt_dir, tmp_root):
    """组装 modules 报告（含 noks_compare / raw_inventory 对照）。

    返回 (report, main_map)；main_map 供 ko-list 成员数核对。
    """
    main_map = extract_modules_tar(
        os.path.join(rebuilt_dir, "modules-rstrip.tar.gz"),
        os.path.join(tmp_root, "main"))
    report = compare_module_sets(archive_map, main_map)

    noks_path = os.path.join(rebuilt_dir, "modules-rstrip-noks.tar.gz")
    if os.path.isfile(noks_path):
        noks_map = extract_modules_tar(noks_path, os.path.join(tmp_root, "noks"))
        report["noks_compare"] = count_module_classes(
            compare_module_sets(archive_map, noks_map))
    else:
        report["noks_compare"] = None

    raw_path = os.path.join(rebuilt_dir, "modules.tar.gz")
    if os.path.isfile(raw_path):
        raw_map = extract_modules_tar(raw_path, os.path.join(tmp_root, "raw"))
        matched_names = sorted(set(archive_map) & set(main_map))
        report["raw_inventory"] = build_raw_inventory(
            archive_map, raw_map, matched_names)
    else:
        report["raw_inventory"] = {"archive_only_sections": {},
                                   "rebuilt_only_sections": {}}
    return report, main_map


# --------------------------------------------------------------------------
# 3.7 vmlinux.gz 一致性（进 integrity，不进 G0 判定）
# --------------------------------------------------------------------------

def parse_summary(text):
    """summary.txt 的 key=value 解析；值取等号后第一段（空格截断）。"""
    summary = {}
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, _sep, rest = line.partition("=")
        parts = rest.split()
        summary[key.strip()] = parts[0] if parts else ""
    return summary


def compute_vmlinux_digest(gz_path):
    """流式解压 vmlinux.gz，返回 (sha256, 字节数)。"""
    digest = hashlib.sha256()
    size = 0
    with gzip.GzipFile(gz_path, "rb") as gz:
        while True:
            chunk = gz.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def check_integrity(summary, vmlinux_gz_path, ko_list_path=None,
                    main_member_count=None):
    """vmlinux.gz 与 summary 核对；ko-list.txt 存在时核对行数与主变体成员数。"""
    violations = []
    sha_actual, size_actual = compute_vmlinux_digest(vmlinux_gz_path)

    sha_expected = summary.get("vmlinux_sha256", "")
    sha_ok = sha_actual == sha_expected
    if not sha_ok:
        violations.append("vmlinux_sha_mismatch")

    try:
        size_expected = int(summary.get("vmlinux_size", ""))
    except ValueError:
        size_expected = None
    size_ok = size_expected is not None and size_actual == size_expected
    if not size_ok:
        violations.append("vmlinux_size_mismatch")

    if ko_list_path is not None and os.path.isfile(ko_list_path):
        with open(ko_list_path, "r", encoding="utf-8", errors="replace") as fh:
            ko_lines = len(fh.read().splitlines())
        if main_member_count is not None and ko_lines != main_member_count:
            violations.append("ko_list_count_mismatch")

    return {"vmlinux_sha_ok": sha_ok, "vmlinux_size_ok": size_ok,
            "violations": violations}


# --------------------------------------------------------------------------
# 归档侧读取
# --------------------------------------------------------------------------

def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def validate_archive_dir(archive_dir):
    config_path = os.path.join(archive_dir, "kernel-config", "kernel-config.txt")
    fit_path = os.path.join(archive_dir, "kernel-config", "kernel-mtd22.bin")
    module_dir = os.path.join(archive_dir, "rom-tree", "extracted", "lib",
                              "modules", "5.4.213")
    for path in (config_path, fit_path):
        if not os.path.isfile(path):
            raise InputMissing(path)
    if not os.path.isdir(module_dir):
        raise InputMissing(module_dir)
    return config_path, fit_path, module_dir


def extract_archive_image(fit_path):
    """读 kernel-mtd22.bin，验 FIT magic，取 [228:228+3871492] gunzip 得归档 Image。"""
    with open(fit_path, "rb") as fh:
        fit = fh.read()
    if fit[:4] != FIT_MAGIC:
        raise ToolError("FIT magic")
    try:
        return gzip.decompress(fit[KERNEL1_OFFSET:KERNEL1_OFFSET + KERNEL1_SIZE])
    except Exception as exc:
        raise ToolError("kernel@1 gzip：%s" % exc)


# --------------------------------------------------------------------------
# 3.8 判定与输出
# --------------------------------------------------------------------------

def build_g0_tier_check(config_report, image_report, modules_report):
    """七项阈值（预登记，冻结）：各键的判定条件见下方 TIER_CONDITIONS 表。"""
    matched = modules_report["matched"]
    all_equal_count = len(modules_report["all_equal"])
    unknown = image_report["strings_diff"]["unknown"]
    return {
        "module_rate_ge_95": matched >= 100 and (all_equal_count / matched) >= 0.95,
        "matched_ge_100": matched >= 100,
        "config_diff_le_20": len(config_report["value_diff"]) <= 20,
        "only_sets_le_10": (len(config_report["archive_only"]) <= 10
                            and len(config_report["rebuilt_only"]) <= 10),
        "image_size_diff_le_8": abs(image_report["size_archive"]
                                    - image_report["size_rebuilt"]) <= 8,
        "nonbanner_string_diff_eq_0": (unknown["archive_only"] == 0
                                       and unknown["rebuilt_only"] == 0),
        "banner_three_segments_equal": banner_three_segments_equal(
            image_report["banner"]),
    }


def build_report(rebuilt_dir, archive_dir, tree):
    """执行全部比对，返回完整报告字典（JSON 键名冻结）。"""
    required_rebuilt = ("Image", "config-final.txt", "modules-rstrip.tar.gz",
                        "summary.txt", "vmlinux.gz")
    for name in required_rebuilt:
        path = os.path.join(rebuilt_dir, name)
        if not os.path.isfile(path):
            raise InputMissing(path)
    config_path, fit_path, module_dir = validate_archive_dir(archive_dir)

    archive_symbols = parse_config(read_text(config_path))
    rebuilt_symbols = parse_config(
        read_text(os.path.join(rebuilt_dir, "config-final.txt")))
    config_report = compare_config_maps(archive_symbols, rebuilt_symbols)

    archive_image = extract_archive_image(fit_path)
    with open(os.path.join(rebuilt_dir, "Image"), "rb") as fh:
        rebuilt_image = fh.read()
    image_report = {
        "size_archive": len(archive_image),
        "size_rebuilt": len(rebuilt_image),
        "sha_equal": (hashlib.sha256(archive_image).hexdigest()
                      == hashlib.sha256(rebuilt_image).hexdigest()),
        "banner": compare_banners(archive_image, rebuilt_image),
        "strings_diff": strings_diff(archive_image, rebuilt_image),
    }

    archive_map = map_archive_modules(module_dir)
    tmp_root = tempfile.mkdtemp(prefix="compare_build_")
    try:
        modules_report, main_map = build_module_report(
            archive_map, rebuilt_dir, tmp_root)
        integrity = check_integrity(
            parse_summary(read_text(os.path.join(rebuilt_dir, "summary.txt"))),
            os.path.join(rebuilt_dir, "vmlinux.gz"),
            ko_list_path=os.path.join(rebuilt_dir, "ko-list.txt"),
            main_member_count=len(main_map))
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    matched = modules_report["matched"]
    module_ratio = (len(modules_report["all_equal"]) / matched) if matched else 0.0
    return {
        "tree": tree,
        "config": config_report,
        "image": image_report,
        "modules": modules_report,
        "g0_summary": {
            "config_same_ratio": config_report["same_ratio"],
            "module_all_equal_ratio": module_ratio,
            "image_equal": image_report["sha_equal"],
        },
        "g0_tier_check": build_g0_tier_check(config_report, image_report,
                                             modules_report),
        "integrity": integrity,
    }


TIER_CONDITIONS = {
    "module_rate_ge_95": "matched ≥ 100 且 len(all_equal)/matched ≥ 0.95",
    "matched_ge_100": "matched ≥ 100",
    "config_diff_le_20": "len(value_diff) ≤ 20（已剔除探测型）",
    "only_sets_le_10": "len(archive_only) ≤ 10 且 len(rebuilt_only) ≤ 10",
    "image_size_diff_le_8": "|size_archive − size_rebuilt| ≤ 8",
    "nonbanner_string_diff_eq_0": "unknown 字符串差集两向计数都为 0",
    "banner_three_segments_equal": "段①②④逐字相等，且段③两侧均为白名单形态 OpenWrt GCC 7.5.0 r0-[0-9a-f]+（仅 REVISION 允许不同）",
}


def _fmt_bool(value):
    return "true" if value else "false"


def render_markdown(report, rebuilt_dir, archive_dir):
    """与 JSON 同源的 Markdown 报告（UTF-8、LF）；清单全量不截断（样例除外）。"""
    lines = []
    lines.append("# AX5 内核重编保真比对报告（tree: %s）" % report["tree"])
    lines.append("")
    lines.append("- 重建产物目录：`%s`" % rebuilt_dir)
    lines.append("- 原厂归档目录：`%s`" % archive_dir)
    lines.append("")

    lines.append("## G0 分项判定")
    lines.append("")
    lines.append("| 判定项 | 结果 | 判定条件 |")
    lines.append("|---|---|---|")
    for key, value in report["g0_tier_check"].items():
        lines.append("| %s | %s | %s |" % (key, _fmt_bool(value),
                                           TIER_CONDITIONS[key]))
    lines.append("")

    summary = report["g0_summary"]
    lines.append("## g0_summary")
    lines.append("")
    lines.append("- config_same_ratio = %s" % summary["config_same_ratio"])
    lines.append("- module_all_equal_ratio = %s" % summary["module_all_equal_ratio"])
    lines.append("- image_equal = %s" % _fmt_bool(summary["image_equal"]))
    lines.append("")

    cfg = report["config"]
    lines.append("## config 比对")
    lines.append("")
    lines.append("| 类别 | 数量 |")
    lines.append("|---|---|")
    for key in ("same", "value_diff", "archive_only", "rebuilt_only",
                "probe_list"):
        lines.append("| %s | %d |" % (key, len(cfg[key])))
    lines.append("| same_ratio | %s |" % cfg["same_ratio"])
    lines.append("")
    for key, title in (("value_diff", "value_diff（值不等，含探测型之外的差异）"),
                       ("archive_only", "archive_only（仅归档有）"),
                       ("rebuilt_only", "rebuilt_only（仅重建有）"),
                       ("probe_list", "probe_list（探测型符号，SYM: archive -> rebuilt）")):
        lines.append("### %s" % title)
        lines.append("")
        for item in cfg[key]:
            lines.append("- %s" % item)
        lines.append("")

    img = report["image"]
    lines.append("## Image 比对")
    lines.append("")
    lines.append("- size_archive = %d" % img["size_archive"])
    lines.append("- size_rebuilt = %d" % img["size_rebuilt"])
    lines.append("- sha_equal = %s" % _fmt_bool(img["sha_equal"]))
    lines.append("")
    banner = img["banner"]
    lines.append("### banner 四段对照")
    lines.append("")
    lines.append("| 段 | 归档 | 重建 | equal |")
    lines.append("|---|---|---|---|")
    for key in ("seg1", "seg2", "seg4"):
        seg = banner[key]
        lines.append("| %s | %s | %s | %s |" % (key, seg["archive"],
                                                seg["rebuilt"],
                                                _fmt_bool(seg["equal"])))
    lines.append("| seg3_archive | %s |  |  |" % banner["seg3_archive"])
    lines.append("| seg3_rebuilt |  | %s |  |" % banner["seg3_rebuilt"])
    lines.append("")
    lines.append("banner violations：%s" % (", ".join(banner["violations"])
                                            if banner["violations"] else "无"))
    lines.append("")

    sd = img["strings_diff"]
    lines.append("### 可打印字符串差集（known/unknown 两向计数与样例）")
    lines.append("")
    lines.append("| 类别 | 方向 | 计数 | 样例（最多 50） |")
    lines.append("|---|---|---|---|")
    for cls in ("known", "unknown"):
        for direction in ("archive_only", "rebuilt_only"):
            lines.append("| %s | %s | %d | %s |" % (
                cls, direction, sd[cls][direction],
                "; ".join(sd["samples"][cls][direction]) or "（空）"))
    lines.append("")

    mod = report["modules"]
    lines.append("## 模块比对")
    lines.append("")
    lines.append("| 项 | 值 |")
    lines.append("|---|---|")
    lines.append("| matched | %d |" % mod["matched"])
    lines.append("| denominator_low | %s |" % _fmt_bool(mod["denominator_low"]))
    lines.append("| all_equal | %d |" % len(mod["all_equal"]))
    lines.append("| non_code_only | %d |" % len(mod["non_code_only"]))
    lines.append("| code_diff | %d |" % len(mod["code_diff"]))
    lines.append("| archive_only | %d |" % len(mod["archive_only"]))
    lines.append("| rebuilt_only | %d |" % len(mod["rebuilt_only"]))
    lines.append("")
    lines.append("### all_equal")
    lines.append("")
    for item in mod["all_equal"]:
        lines.append("- %s" % item)
    lines.append("")
    lines.append("### non_code_only（仅非代码节不等）")
    lines.append("")
    for entry in mod["non_code_only"]:
        lines.append("- %s：不等节 %s" % (entry["name"], ", ".join(entry["sections"])))
    lines.append("")
    lines.append("### code_diff（含 .text* 节不等）")
    lines.append("")
    for entry in mod["code_diff"]:
        lines.append("- %s：不等节 %s" % (entry["name"], ", ".join(entry["sections"])))
    lines.append("")
    lines.append("### archive_only")
    lines.append("")
    for item in mod["archive_only"]:
        lines.append("- %s" % item)
    lines.append("")
    lines.append("### rebuilt_only")
    lines.append("")
    for item in mod["rebuilt_only"]:
        lines.append("- %s" % item)
    lines.append("")

    lines.append("## 对照段（不进判定）")
    lines.append("")
    if mod["noks_compare"] is None:
        lines.append("- noks_compare：未提供 modules-rstrip-noks.tar.gz")
    else:
        noks = mod["noks_compare"]
        lines.append("- noks_compare：all_equal=%d，non_code_only=%d，code_diff=%d"
                     % (noks["all_equal"], noks["non_code_only"], noks["code_diff"]))
    inv = mod["raw_inventory"]
    lines.append("- raw_inventory.archive_only_sections：%s"
                 % (json.dumps(inv["archive_only_sections"], ensure_ascii=False)
                    if inv["archive_only_sections"] else "（空）"))
    lines.append("- raw_inventory.rebuilt_only_sections：%s"
                 % (json.dumps(inv["rebuilt_only_sections"], ensure_ascii=False)
                    if inv["rebuilt_only_sections"] else "（空）"))
    lines.append("")

    integ = report["integrity"]
    lines.append("## 数据一致性（integrity）")
    lines.append("")
    lines.append("- vmlinux_sha_ok = %s" % _fmt_bool(integ["vmlinux_sha_ok"]))
    lines.append("- vmlinux_size_ok = %s" % _fmt_bool(integ["vmlinux_size_ok"]))
    lines.append("- violations：%s" % (", ".join(integ["violations"])
                                      if integ["violations"] else "无"))
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

class _ToolArgumentParser(argparse.ArgumentParser):
    """参数错误统一走 ERROR: 通道：stderr 一行、退出码 2、不抛 traceback。"""

    def error(self, message):
        print("ERROR: %s" % message, file=sys.stderr)
        sys.exit(2)


def build_parser():
    parser = _ToolArgumentParser(
        prog="compare_build.py",
        description="AX5 内核重编保真比对（v20 T3）：把 CI 重建产物与原厂归档"
                    "逐项比对，输出 Markdown + JSON 报告与七项布尔判定。")
    parser.add_argument("--rebuilt", required=True,
                        help="CI 产物目录（必需）")
    parser.add_argument("--archive", required=True,
                        help="原厂归档目录（必需，只读）")
    parser.add_argument("--tree", required=True,
                        help="树名，仅接受 [A-Za-z0-9_-]{1,16}")
    parser.add_argument("--out", required=True,
                        help="报告输出目录（不存在则创建）")
    return parser


def main(argv=None):
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        # argparse 自身报错（缺参数/非法选项）已打印说明 → 归入退出码 2
        return 2 if exc.code else 0
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,16}", args.tree):
        print("ERROR: --tree 只接受 [A-Za-z0-9_-]{1,16}", file=sys.stderr)
        return 2
    try:
        report = build_report(args.rebuilt, args.archive, args.tree)
    except InputMissing as exc:
        print("MISSING: %s" % exc, file=sys.stderr)
        return 2
    except ToolError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    except (OSError, EOFError, ValueError, zlib.error, tarfile.TarError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    json_path = os.path.join(args.out, "compare-%s.json" % args.tree)
    md_path = os.path.join(args.out, "compare-%s.md" % args.tree)
    try:
        os.makedirs(args.out, exist_ok=True)
        with open(json_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        with open(md_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render_markdown(report, args.rebuilt, args.archive))
    except OSError as exc:
        print("ERROR: 无法写出报告（%s）：%s" % (args.out, exc), file=sys.stderr)
        return 2
    print("REPORT_OK %s" % json_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
