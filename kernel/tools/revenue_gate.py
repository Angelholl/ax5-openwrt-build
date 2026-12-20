"""AX5 v20 收益内核——PC 端四门判定工具（revenue-kernel-plan.md §五 / R3.2–R3.4）。

两种模式（--help 即接口冻结段）：

A) 重算模式 --recompute-required（§5.2 [INFO_GAP] 重建路径，R3.2）
   输入 = 只读 rom-tree.tar.gz（157 个 .ko；pyelftools）。
   - undefined = .symtab 中 binding=STB_GLOBAL 且 st_shndx=SHN_UNDEF 的符号名；
   - exports   = __ksymtab_strings 节 NUL 分隔名（decode ascii；规避 PREL32 结构差异）；
   - 锚子集 = 154 = 157 − 3 个大小写冲突族的大写成员 {xt_DSCP.ko, xt_HL.ko,
     xt_TCPMSS.ko}（Windows 合并伪影：存活名承载小写内容；DEC-06 仪器口径——
     与 ko-symbol-inventory.txt 全名单/TOP-60 逐位吻合；探针证据固化于
     ax5-tools/probe/revenue-recalc-calibration/）；
   - required = undefined − prod 模块 exports（DEC-06 口径：2768 − 1400 互供 = 1368）；
   - 四硬锚：unique=2768 / refs=7297 / required=1368 / required_refs=5154，
     任一不吻合 → RECAL_BAD 停火上报（退出 1，零写盘，不得带病出报告）；
   - 可选 --inventory：与清单 FULL UNIQUE LIST 做逐位集合对照（加强校准）；
   - 全中 → 写冻结件（默认 kernel/phase0/revenue-required-symbols.txt）：
     头部注释（源 sha256 / 子集规则 / 锚值）+ 1368 符号字节序排序逐行。
     输出确定性：重跑字节一致（无时间戳）。

B) 门模式（默认）：--rev DIR --ctl DIR --out DIR [可选输入覆盖]
   ① 加法门：rev vs ctl config-final 符号面对比——既有集合符号零翻转/零改值
     （硬规则，与冻结无关，§3.3）；delta 11 符号按预登记落位（6 翻转 not-set→y、
     1 值行追加、3 钉 n 追加）；rev 新增符号 ⊆ expected-diff 冻结名单；
     expected-diff 未冻结 → 拒判（MISSING 退出 2，执行规则 10 双保险）。
   ② 符号门：冻结 1368 ⊆ rev Module.symvers source=vmlinux 行导出集；
     157 树外+树内全量逐模块 undefined ⊆ rev vmlinux 行 ∪ rev 模块行 ∪
     树外 blob 导出面（树外 23 = prod basename − rev ko-list basename，
     预登记计数 23；树内模块永不以 prod 导出当满足方 = 反掩蔽，§5.2 勘误 2 口径）；
     vmlinux 行 ∩ 模块行 = ∅（同名导出冲突 = 载入期风险）。
   ③ vermagic 门：rev modules.tar.gz 全部模块 .modinfo vermagic ==
     "5.4.213 SMP preempt mod_unload ARMv7 p2v8 "（含尾空格，run 2 勘误实证）。
   ④ 尺寸门：rev summary image_gz_bytes / image_lzma_bytes vs blob 预算
     3,881,136（= totalsize 口径 3,936,256 − 结构开销 55,120〔fdt 53,246 +
     FIT 结构 1,874〕）；仅双超才红（SIZE_BOTH_BAD，§5.1）；可选 --fit：
     FIT 头 totalsize ≤ 3,936,256 核验。
   ⑤ 报告 md+json：五布尔（四门 + parity）+ ko/config_m 对等复核
     （rev==ctl==148/147）+ ctl 稳定性段 vs run-3 tree-b 锚（信息段，
     不参与退出码；same_ratio 参考 0.9964 见 compare_build 报告）+ 输入指纹。

退出码：0 = 五布尔全绿（GATE_OK）；1 = 任一门红（GATE_RED，报告仍产出）；
2 = 缺输入 / 参数错误 / 冻结件计数漂移（MISSING / ERROR）。
重算模式：0 = RECAL_OK；1 = RECAL_BAD（停火上报）。

依赖：标准库 + pyelftools（compare_build.py 同款）。归档红线：rom-tar 只读零写入。
运行（项目根）：python -I kernel/tools/revenue_gate.py --help
"""
import argparse
import hashlib
import io
import json
import os
import re
import struct
import sys
import tarfile
import tempfile

from elftools.elf.elffile import ELFFile

# --------------------------------------------------------------------------
# 预登记常量（全部溯源；改动 = 仪器变更，须 owner）
# --------------------------------------------------------------------------

# §5.2 四硬锚（DEC-06 仪器口径；probe 系列已逐位复现）
ANCHOR_UNIQUE = 2768
ANCHOR_REFS = 7297
ANCHOR_REQUIRED = 1368
ANCHOR_REQUIRED_REFS = 5154
ANCHOR_SUPPLIED = 1400  # DEC-06「厂商模块互供」= undefined ∩ prod exports

# 锚子集规则：157 − 3 个大写成员（小写内容存活于解包树 = DEC-06 仪器实读口径）
FULL_MODULE_COUNT = 157
SUBSET_MODULE_COUNT = 154
ANCHOR_DROP_BASENAMES = {"xt_DSCP.ko", "xt_HL.ko", "xt_TCPMSS.ko"}

# §5.2 / R2.5 预登记硬值
OOT_COUNT = 23           # 树外预编译模块数 = prod 157 − rebuild ko-list 148
KO_COUNT_EXPECT = 148
CONFIG_M_COUNT_EXPECT = 147

# §5.2 vermagic 目标串（含尾空格，run 2 勘误实证；inventory 154/154 全等）
VERMAGIC_TARGET = "5.4.213 SMP preempt mod_unload ARMv7 p2v8 "

# §5.1 尺寸门预算（全部实测锚）
BLOB_BUDGET = 3881136        # kernel blob 预算（压缩字节口径）
TOTALSIZE_BUDGET = 3936256   # FIT totalsize 硬顶（kernel 卷）
STRUCT_OVERHEAD = 55120      # fdt 53,246 + FIT 结构 1,874（恒差换算在案）

# 只读归档默认路径（可用 --rom-tar 覆盖；缺失 → MISSING 退出 2）
DEFAULT_ROM_TAR = r"G:/dev/ax5-tools/phase0-extract-20261219/rom-tree/rom-tree.tar.gz"

# run-3 tree-b ctl 稳定性锚（信息段；源 = v20-rebuild/2026-12-19/tree-b/summary.txt，
# owner 2026-12-20 择 tree-b 后母本切换，锚随树）
RUN3_TREEB_ANCHORS = {
    "Image_bytes": 7932288,
    "Image_sha256": "a2dd177753d2877abbe8a5e8c6a27cc41cc079b81fb282c8492c946a48ffebbd",
    "ko_count": 148,
    "config_m_count": 147,
    "vmlinux_size": 124275128,
    "vmlinux_sha256": "30b80948f93cbb3cb77084c328d451d38ba4d13e38c6ae989ddd2a1fb9d3f228",
    "config_final_sha256": "81806e7e11a1188e3857f878582cc0da0d5064ee3a71a79467e550f2062399ae",
    "module_symvers_sha256": "42d1a9761e08193a59b801173f630846e3f1dff2c57af5d442cd1989318a2d15",
}
CONFIG_SAME_RATIO_REFERENCE = 0.9964  # run-3 tree-b（信息参考，见 compare_build 报告）

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(TOOLS_DIR))
DEFAULT_REQUIRED_FILE = os.path.join(REPO_ROOT, "kernel", "phase0",
                                     "revenue-required-symbols.txt")
DEFAULT_DELTA_FILE = os.path.join(REPO_ROOT, "kernel", "phase0",
                                  "revenue-delta.txt")
DEFAULT_EXPECTED_FILE = os.path.join(REPO_ROOT, "kernel", "phase0",
                                     "revenue-delta-expected.txt")

CONFIG_SET_RE = re.compile(r"^CONFIG_([A-Za-z0-9_]+)=(.*)$")
CONFIG_UNSET_RE = re.compile(r"^# CONFIG_([A-Za-z0-9_]+) is not set$")
DELTA_FLIP_RE = re.compile(r"^CONFIG_(\w+)=y$")
DELTA_VALUE_RE = re.compile(r"^CONFIG_(\w+)=(\d+)$")
DELTA_PINN_RE = re.compile(r"^# CONFIG_(\w+) is not set$")


class InputMissing(Exception):
    """缺输入 / 冻结件缺失（退出码 2，MISSING 通道）。"""


class ToolError(Exception):
    """工具级错误（退出码 2，ERROR 通道）。"""


class RecalBad(Exception):
    """四锚不吻合 = 停火上报（退出码 1，RECAL_BAD 通道，零写盘）。"""


# --------------------------------------------------------------------------
# 通用读取工具
# --------------------------------------------------------------------------

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", newline="") as fh:
            return fh.read()
    except OSError as exc:
        raise InputMissing("cannot read %r: %s" % (path, exc))


def parse_summary(text):
    """summary.txt（k=v 或 k=v w）→ dict；与 compare_build.parse_summary 同口径。"""
    summary = {}
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        summary[key.strip()] = value.strip()
    return summary


def parse_config_map(text):
    """config 文本 → {符号全名: 值}；"is not set" → "n"（compare_build 同口径）。"""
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


def parse_delta_file(text):
    """revenue-delta.txt → [(kind, sym_full, payload)]；违形态 → ToolError。"""
    entries = []
    for line in text.splitlines():
        if not line:
            raise ToolError("delta 文件含空行: %r" % line)
        m = DELTA_FLIP_RE.match(line)
        if m:
            entries.append(("flip", "CONFIG_" + m.group(1), None))
            continue
        m = DELTA_VALUE_RE.match(line)
        if m:
            entries.append(("value", "CONFIG_" + m.group(1), m.group(2)))
            continue
        m = DELTA_PINN_RE.match(line)
        if m:
            entries.append(("pinn", "CONFIG_" + m.group(1), None))
            continue
        raise ToolError("delta 行超出三形态: %r" % line)
    return entries


def parse_expected_names(text):
    """expected-diff 冻结件 → 符号名集合（# 行 = 注释；逐行一个符号全名）。"""
    names = set()
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        names.add(s)
    return names


def read_required_file(path):
    """冻结件 → (符号列表, 头部注释行)。非注释行计数 != 1368 → InputMissing。"""
    text = read_text(path)
    symbols, comments = [], []
    for line in text.splitlines():
        if line.startswith("#"):
            comments.append(line)
            continue
        s = line.strip()
        if s:
            symbols.append(s)
    if len(symbols) != ANCHOR_REQUIRED:
        raise InputMissing("冻结件 %r 符号计数 %d != 预登记 %d（仪器校准漂移）"
                           % (path, len(symbols), ANCHOR_REQUIRED))
    if len(set(symbols)) != len(symbols):
        raise InputMissing("冻结件 %r 含重复符号" % path)
    return symbols, comments


# --------------------------------------------------------------------------
# ELF / 归档解析（重算模式 + 符号门 + vermagic 门共用）
# --------------------------------------------------------------------------

def scan_ko(data):
    """单个 .ko 字节 → (undefined 集合, exports 集合)。口径见模块 docstring。"""
    elf = ELFFile(io.BytesIO(data))
    undef = set()
    sec = elf.get_section_by_name(".symtab")
    if sec is not None:
        for sym in sec.iter_symbols():
            if not sym.name:
                continue
            info = sym["st_info"]
            bind = info.get("bind") if isinstance(info, dict) else getattr(info, "bind", None)
            if bind != "STB_GLOBAL":
                continue
            sh = sym["st_shndx"]
            if sh == "SHN_UNDEF" or sh == 0:
                undef.add(sym.name)
    exports = set()
    sec = elf.get_section_by_name("__ksymtab_strings")
    if sec is not None:
        for n in sec.data().split(b"\0"):
            if n:
                exports.add(n.decode("ascii"))
    return undef, exports


def load_rom_modules(rom_tar):
    """只读 rom-tree.tar.gz → {basename: (undefined, exports)}，全量 157。"""
    if not os.path.exists(rom_tar):
        raise InputMissing("rom-tree.tar.gz 不存在: %r" % rom_tar)
    modules = {}
    with tarfile.open(rom_tar, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile() or not member.name.endswith(".ko"):
                continue
            base = member.name.rsplit("/", 1)[-1]
            if base in modules:
                raise ToolError("tarball 内重复 basename: %s" % base)
            modules[base] = scan_ko(tf.extractfile(member).read())
    if len(modules) != FULL_MODULE_COUNT:
        raise ToolError("tarball .ko 计数 %d != 预登记 %d（归档漂移）"
                        % (len(modules), FULL_MODULE_COUNT))
    return modules


def ko_vermagic(data):
    """单个 .ko → vermagic 串（.modinfo 内 "vermagic=" 项）；无则 None。"""
    elf = ELFFile(io.BytesIO(data))
    sec = elf.get_section_by_name(".modinfo")
    if sec is None:
        return None
    for entry in sec.data().split(b"\0"):
        if entry.startswith(b"vermagic="):
            return entry[len(b"vermagic="):].decode("utf-8", "replace")
    return None


def parse_symvers(text):
    """Module.symvers → (vmlinux 导出集, 模块导出集)。col3 = source 口径。"""
    vmlinux, modules = set(), set()
    for line in text.splitlines():
        cols = line.split("\t")
        if len(cols) >= 3 and cols[1]:
            if cols[2] == "vmlinux":
                vmlinux.add(cols[1])
            else:
                modules.add(cols[1])
    return vmlinux, modules


# --------------------------------------------------------------------------
# 重算模式（R3.2）
# --------------------------------------------------------------------------

def recompute_required(rom_tar, inventory_path=None):
    """四锚重算。全中 → (required 排序列表, 锚报告)；不中 → RecalBad。"""
    modules = load_rom_modules(rom_tar)
    dropped = ANCHOR_DROP_BASENAMES & set(modules)
    if dropped != ANCHOR_DROP_BASENAMES:
        raise RecalBad("大小写冲突族大写成员缺失: tarball 缺 %s"
                       % sorted(ANCHOR_DROP_BASENAMES - dropped))
    subset = {b: v for b, v in modules.items() if b not in ANCHOR_DROP_BASENAMES}
    if len(subset) != SUBSET_MODULE_COUNT:
        raise RecalBad("锚子集计数 %d != %d" % (len(subset), SUBSET_MODULE_COUNT))

    undefined = set()
    refs_total = 0
    for u, _ in subset.values():
        undefined |= u
        refs_total += len(u)
    prod_exports = set()
    for _, e in subset.values():
        prod_exports |= e
    supplied = undefined & prod_exports
    required = undefined - prod_exports
    required_refs = sum(1 for u, _ in subset.values() for s in u if s in required)

    report = {
        "unique_undefined": len(undefined),
        "references": refs_total,
        "supplied": len(supplied),
        "required": len(required),
        "required_references": required_refs,
        "subset_modules": len(subset),
        "full_modules": len(modules),
        "drop_basenames": sorted(ANCHOR_DROP_BASENAMES),
    }
    checks = [
        ("unique_undefined", len(undefined), ANCHOR_UNIQUE),
        ("references", refs_total, ANCHOR_REFS),
        ("supplied", len(supplied), ANCHOR_SUPPLIED),
        ("required", len(required), ANCHOR_REQUIRED),
        ("required_references", required_refs, ANCHOR_REQUIRED_REFS),
    ]
    bad = [(name, got, want) for name, got, want in checks if got != want]
    if bad:
        raise RecalBad("四锚不吻合（停火上报，仪器校准问题）: %s"
                       % ", ".join("%s got=%d want=%d" % b for b in bad))

    if inventory_path:
        inv_text = read_text(inventory_path)
        inv_names, in_section = set(), False
        for line in inv_text.splitlines():
            if line.startswith("=== FULL UNIQUE SYMBOL LIST"):
                in_section = True
                continue
            if in_section:
                if line.startswith("==="):
                    break
                s = line.strip()
                if s:
                    inv_names.add(s)
        if inv_names != undefined:
            raise RecalBad("与清单 FULL UNIQUE LIST 对照不符: extra=%d missing=%d"
                           % (len(undefined - inv_names), len(inv_names - undefined)))
        report["inventory_crosscheck"] = "EXACT(%d)" % len(inv_names)

    report["rom_tar_sha256"] = sha256_file(rom_tar)
    return sorted(required), report


def render_frozen_file(required, report):
    """冻结件文本（确定性：无时间戳；重跑字节一致）。"""
    lines = [
        "# AX5 v20 收益内核——1368 required-export 符号冻结件",
        "# 生成: kernel/tools/revenue_gate.py --recompute-required（R3.2；计划 §5.2）",
        "# 源（只读）: rom-tree.tar.gz  sha256=%s" % report["rom_tar_sha256"],
        "# 锚子集 = %d = %d − %s（大小写冲突族大写成员；Windows 合并伪影，"
        % (report["subset_modules"], report["full_modules"],
           ", ".join(report["drop_basenames"])),
        "#   存活名承载小写内容 = DEC-06 仪器口径；与 ko-symbol-inventory.txt 逐位吻合）",
        "# 口径: undefined = .symtab GLOBAL+SHN_UNDEF; exports = __ksymtab_strings NUL 分隔名",
        "# required = undefined − prod 模块 exports（DEC-06: %d − %d 互供 = %d）"
        % (ANCHOR_UNIQUE, ANCHOR_SUPPLIED, ANCHOR_REQUIRED),
        "# 四硬锚: unique_undefined=%d references=%d supplied=%d required=%d "
        "required_references=%d  [ALL HIT]"
        % (ANCHOR_UNIQUE, ANCHOR_REFS, ANCHOR_SUPPLIED, ANCHOR_REQUIRED,
           ANCHOR_REQUIRED_REFS),
        "# 符号面: %d 行，字节序排序，# 行 = 注释" % len(required),
    ]
    lines.extend(required)
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# 门模式五功能（R3.3；纯逻辑函数收数据，I/O 薄包装）
# --------------------------------------------------------------------------

def gate_additive(rev_map, ctl_map, delta_entries, expected_names):
    """① 加法门。返回 (ok, violations, details)。硬规则与 expected 冻结无关。"""
    delta_syms = {sym for _, sym, _ in delta_entries}
    delta_by_sym = {sym: (kind, payload) for kind, sym, payload in delta_entries}
    violations = []

    # 1) 既有符号零翻转/零改值（delta 符号除外，单独按预登记核对）
    for sym in sorted(ctl_map):
        if sym in delta_syms:
            continue
        val = ctl_map[sym]
        if val == "n":
            if sym not in rev_map:
                if sym not in expected_names:
                    violations.append("%s: ctl not-set 行在 rev 消失（非白名单）" % sym)
            elif rev_map[sym] != "n":
                violations.append("%s: not-set → %s（翻转）" % (sym, rev_map[sym]))
        else:
            if sym not in rev_map:
                if sym not in expected_names:
                    violations.append("%s: ctl 集合符号 %s 在 rev 消失（非白名单）"
                                      % (sym, val))
            elif rev_map[sym] != val:
                violations.append("%s: 改值 %s → %s（硬规则：与冻结无关）"
                                  % (sym, val, rev_map[sym]))

    # 2) delta 11 符号按预登记落位
    for kind, sym, payload in delta_entries:
        ctl_form = ctl_map.get(sym, "<absent>")
        rev_form = rev_map.get(sym, "<absent>")
        if kind == "flip":
            # §3.2 =y 行双形态：基线 "is not set" → 原位翻转；基线不存在 → 文末追加。
            # ctl 侧接受 n 或 <absent> 两形态（run 50648405582 首跑校准：CONFIG_ZRAM
            # 为追加形态——基线 config 无该符号行，原检查仅接受 n 致误红）。
            if ctl_form not in ("n", "<absent>"):
                violations.append("delta 翻转 %s: ctl 侧形态 %s != not-set/absent"
                                  % (sym, ctl_form))
            if rev_form != "y":
                violations.append("delta 翻转 %s: rev 侧 %s != y" % (sym, rev_form))
        elif kind == "value":
            if ctl_form != "<absent>":
                violations.append("delta 值行 %s=%s: ctl 侧已存在（%s）" % (sym, payload, ctl_form))
            if rev_form != payload:
                violations.append("delta 值行 %s: rev 侧 %s != %s" % (sym, rev_form, payload))
        else:  # pinn
            if ctl_form != "<absent>":
                violations.append("delta 钉 n %s: ctl 侧已存在（%s）" % (sym, ctl_form))
            if rev_form != "n":
                violations.append("delta 钉 n %s: rev 侧 %s != not-set" % (sym, rev_form))

    # 3) rev 新增符号 ⊆ delta ∪ expected 冻结名单
    for sym in sorted(set(rev_map) - set(ctl_map) - delta_syms):
        if sym not in expected_names:
            violations.append("UNEXPECTED_ADDITION %s=%s（不在 delta/expected 白名单）"
                              % (sym, rev_map[sym]))

    details = {
        "delta_symbols": len(delta_entries),
        "expected_names": len(expected_names),
        "ctl_symbols": len(ctl_map),
        "rev_symbols": len(rev_map),
    }
    return (not violations), violations, details


def gate_symbol(required_list, rom_modules, rev_ko_names, vmlinux_exports,
                module_exports):
    """② 符号门。返回 (ok, violations, details)。"""
    violations = []
    oot = sorted(set(rom_modules) - set(rev_ko_names))
    if len(oot) != OOT_COUNT:
        violations.append("OOT_SET_DRIFT: 树外模块计数 %d != 预登记 %d"
                          % (len(oot), OOT_COUNT))
    oot_exports = set()
    for base in oot:
        oot_exports |= rom_modules[base][1]

    # 判据①：冻结 1368 ⊆ rev vmlinux 行导出
    missing = sorted(set(required_list) - vmlinux_exports)
    for sym in missing:
        violations.append("REQUIRED_NOT_IN_VMLINUX %s" % sym)

    # 判据②：157 全量逐模块 undefined ⊆ vmlinux ∪ 模块 ∪ 树外 blob 导出
    satisfiers = vmlinux_exports | module_exports | oot_exports
    unresolved_total = 0
    unresolved_by_module = {}
    for base in sorted(rom_modules):
        miss = sorted(rom_modules[base][0] - satisfiers)
        if miss:
            unresolved_by_module[base] = miss
            unresolved_total += len(miss)
            for sym in miss[:5]:
                violations.append("UNRESOLVED %s ← %s" % (sym, base))
            if len(miss) > 5:
                violations.append("UNRESOLVED …(%s 共 %d 个，余见 details)"
                                  % (base, len(miss)))

    # 判据③：vmlinux 行 ∩ 模块行 = ∅（同名导出冲突）
    collisions = sorted(vmlinux_exports & module_exports)
    for sym in collisions:
        violations.append("EXPORT_COLLISION %s" % sym)

    details = {
        "required_count": len(required_list),
        "oot_count": len(oot),
        "oot_modules": oot,
        "oot_exports": len(oot_exports),
        "vmlinux_exports": len(vmlinux_exports),
        "module_exports": len(module_exports),
        "unresolved_total": unresolved_total,
        "unresolved_by_module": {b: m for b, m in unresolved_by_module.items()},
        "collisions": collisions,
    }
    return (not violations), violations, details


def gate_vermagic(vermagic_by_module, ko_count):
    """③ vermagic 门。vermagic_by_module = {basename: 串或 None}。"""
    violations = []
    ok = sum(1 for v in vermagic_by_module.values() if v == VERMAGIC_TARGET)
    total = len(vermagic_by_module)
    if total != ko_count:
        violations.append("VERMAGIC_COUNT: 解析模块数 %d != ko_count %d"
                          % (total, ko_count))
    for base in sorted(vermagic_by_module):
        v = vermagic_by_module[base]
        if v != VERMAGIC_TARGET:
            violations.append("VERMAGIC_MISMATCH %s: %r" % (base, v))
    details = {"target": VERMAGIC_TARGET, "ok": ok, "total": total}
    return (not violations), violations, details


def gate_size(summary, fit_path=None):
    """④ 尺寸门。summary = rev summary.txt dict。返回 (ok, violations, details)。"""
    violations = []
    try:
        gz = int(summary["image_gz_bytes"])
        lzma = int(summary["image_lzma_bytes"])
    except (KeyError, ValueError) as exc:
        raise InputMissing("summary 缺 image_gz_bytes/image_lzma_bytes 或非法整数: %s" % exc)
    both_bad = gz > BLOB_BUDGET and lzma > BLOB_BUDGET
    if both_bad:
        violations.append("SIZE_BOTH_BAD: gz=%d lzma=%d 双超 blob 预算 %d（无路线可走即停）"
                          % (gz, lzma, BLOB_BUDGET))
    details = {
        "blob_budget": BLOB_BUDGET,
        "totalsize_budget": TOTALSIZE_BUDGET,
        "struct_overhead": STRUCT_OVERHEAD,
        "image_gz_bytes": gz,
        "image_lzma_bytes": lzma,
        "gz_within_budget": gz <= BLOB_BUDGET,
        "lzma_within_budget": lzma <= BLOB_BUDGET,
        "size_both_bad": both_bad,
        "projected_totalsize_lzma": lzma + STRUCT_OVERHEAD,
        "xz_version": summary.get("xz_version", ""),
        "revenue_anchor_pass": summary.get("revenue_anchor_pass", ""),
    }
    if fit_path:
        try:
            with open(fit_path, "rb") as fh:
                head = fh.read(8)
            if len(head) < 8:
                raise InputMissing("FIT 文件短于 8 字节头: %r" % fit_path)
            totalsize = struct.unpack(">I", head[4:8])[0]
        except OSError as exc:
            raise InputMissing("cannot read FIT %r: %s" % (fit_path, exc))
        details["fit_totalsize"] = totalsize
        if totalsize > TOTALSIZE_BUDGET:
            violations.append("SIZE_FIT_BAD: FIT totalsize %d > %d"
                              % (totalsize, TOTALSIZE_BUDGET))
    return (not violations), violations, details


def check_parity(rev_summary, ctl_summary):
    """⑤ 对等复核：ko_count/config_m_count rev==ctl==148/147。"""
    violations = []
    try:
        rev_ko = int(rev_summary["ko_count"])
        rev_m = int(rev_summary["config_m_count"])
        ctl_ko = int(ctl_summary["ko_count"])
        ctl_m = int(ctl_summary["config_m_count"])
    except (KeyError, ValueError) as exc:
        raise InputMissing("summary 缺 ko_count/config_m_count 或非法整数: %s" % exc)
    if rev_ko != ctl_ko:
        violations.append("KO_PARITY: rev ko_count %d != ctl %d" % (rev_ko, ctl_ko))
    if rev_m != ctl_m:
        violations.append("M_PARITY: rev config_m_count %d != ctl %d" % (rev_m, ctl_m))
    if rev_ko != KO_COUNT_EXPECT:
        violations.append("KO_EXPECT: rev ko_count %d != 预登记 %d" % (rev_ko, KO_COUNT_EXPECT))
    if rev_m != CONFIG_M_COUNT_EXPECT:
        violations.append("M_EXPECT: rev config_m_count %d != 预登记 %d"
                          % (rev_m, CONFIG_M_COUNT_EXPECT))
    details = {
        "rev_ko_count": rev_ko, "rev_config_m_count": rev_m,
        "ctl_ko_count": ctl_ko, "ctl_config_m_count": ctl_m,
        "expected": [KO_COUNT_EXPECT, CONFIG_M_COUNT_EXPECT],
    }
    return (not violations), violations, details


def check_ctl_stability(ctl_summary):
    """ctl 稳定性段（信息，不参与退出码）：vs run-3 tree-b 锚。"""
    actual = {}
    mismatches = []
    image_line = ctl_summary.get("Image", "")
    image_parts = image_line.split()
    if len(image_parts) == 2:
        actual["Image_bytes"] = int(image_parts[0])
        actual["Image_sha256"] = image_parts[1]
    for key in ("vmlinux_size", "vmlinux_sha256"):
        if key in ctl_summary:
            actual[key] = int(ctl_summary[key]) if key == "vmlinux_size" else ctl_summary[key]
    for key, anchor_key in (("config-final.txt", "config_final_sha256"),
                            ("Module.symvers", "module_symvers_sha256")):
        line = ctl_summary.get(key, "")
        parts = line.split()
        if len(parts) == 2:
            actual[anchor_key] = parts[1]
    for key in ("ko_count", "config_m_count"):
        if key in ctl_summary:
            actual[key] = int(ctl_summary[key])
    for key, want in RUN3_TREEB_ANCHORS.items():
        got = actual.get(key)
        if got is None:
            mismatches.append("%s: ctl summary 缺字段" % key)
        elif got != want:
            mismatches.append("%s: got %s != run3-tree-b 锚 %s" % (key, got, want))
    return {
        "anchors_run3_treeb": RUN3_TREEB_ANCHORS,
        "actual": actual,
        "match": not mismatches,
        "mismatches": mismatches,
        "config_same_ratio_reference": CONFIG_SAME_RATIO_REFERENCE,
        "note": "信息段：ctl 应逐字节复现 run-3 tree-b（确定性构建）；"
                "不符 = 环境漂移信号，呈 owner，不参与退出码。",
    }


# --------------------------------------------------------------------------
# 门模式编排 + 报告
# --------------------------------------------------------------------------

def _fmt_bool(value):
    return "true" if value else "false"


def render_markdown(report):
    g = report["verdict"]
    lines = []
    lines.append("# 收益内核四门报告（revenue_gate.py）")
    lines.append("")
    lines.append("- 判定: additive=%s / symbol=%s / vermagic=%s / size=%s / parity=%s → **%s**"
                 % (_fmt_bool(g["additive"]), _fmt_bool(g["symbol"]),
                    _fmt_bool(g["vermagic"]), _fmt_bool(g["size"]),
                    _fmt_bool(g["parity"]),
                    "GATE_OK" if report["exit_ok"] else "GATE_RED"))
    lines.append("")
    add = report["additive"]
    lines.append("## ① 加法门（delta 11 符号 + expected 白名单 + 零翻转/零改值硬规则）")
    lines.append("- violations = %d" % len(add["violations"]))
    for v in add["violations"]:
        lines.append("  - %s" % v)
    lines.append("- delta_symbols=%d expected_names=%d ctl_symbols=%d rev_symbols=%d"
                 % (add["details"]["delta_symbols"], add["details"]["expected_names"],
                    add["details"]["ctl_symbols"], add["details"]["rev_symbols"]))
    lines.append("")
    sym = report["symbol"]
    lines.append("## ② 符号门（1368 ⊆ vmlinux 行；157 逐模块可解；同名冲突 = ∅）")
    lines.append("- violations = %d" % len(sym["violations"]))
    for v in sym["violations"][:40]:
        lines.append("  - %s" % v)
    if len(sym["violations"]) > 40:
        lines.append("  - …（余 %d 条见 JSON）" % (len(sym["violations"]) - 40))
    d = sym["details"]
    lines.append("- required=%d oot=%d oot_exports=%d vmlinux_exports=%d module_exports=%d unresolved=%d"
                 % (d["required_count"], d["oot_count"], d["oot_exports"],
                    d["vmlinux_exports"], d["module_exports"], d["unresolved_total"]))
    lines.append("")
    vm = report["vermagic"]
    lines.append("## ③ vermagic 门（目标串含尾空格）")
    lines.append("- violations = %d; ok=%d/%d; target=%r"
                 % (len(vm["violations"]), vm["details"]["ok"],
                    vm["details"]["total"], vm["details"]["target"]))
    for v in vm["violations"][:20]:
        lines.append("  - %s" % v)
    lines.append("")
    sz = report["size"]
    lines.append("## ④ 尺寸门（blob 预算 %d = totalsize %d − 结构 %d）"
                 % (BLOB_BUDGET, TOTALSIZE_BUDGET, STRUCT_OVERHEAD))
    lines.append("- violations = %d" % len(sz["violations"]))
    for v in sz["violations"]:
        lines.append("  - %s" % v)
    sd = sz["details"]
    lines.append("- image_gz=%d（%s）image_lzma=%d（%s）projected_totalsize_lzma=%d xz_version=%s revenue_anchor_pass=%s"
                 % (sd["image_gz_bytes"], _fmt_bool(sd["gz_within_budget"]),
                    sd["image_lzma_bytes"], _fmt_bool(sd["lzma_within_budget"]),
                    sd["projected_totalsize_lzma"], sd["xz_version"],
                    sd["revenue_anchor_pass"]))
    if "fit_totalsize" in sd:
        lines.append("- fit_totalsize=%d（预算 %d）" % (sd["fit_totalsize"], TOTALSIZE_BUDGET))
    lines.append("")
    par = report["parity"]
    lines.append("## ⑤ 对等复核与 ctl 稳定性（信息段）")
    lines.append("- parity violations = %d" % len(par["violations"]))
    for v in par["violations"]:
        lines.append("  - %s" % v)
    pd = par["details"]
    lines.append("- rev ko=%d m=%d; ctl ko=%d m=%d（预登记 %d/%d）"
                 % (pd["rev_ko_count"], pd["rev_config_m_count"],
                    pd["ctl_ko_count"], pd["ctl_config_m_count"],
                    pd["expected"][0], pd["expected"][1]))
    cs = report["ctl_stability"]
    lines.append("- ctl 稳定性 vs run-3 tree-b 锚: match=%s" % _fmt_bool(cs["match"]))
    for m in cs["mismatches"]:
        lines.append("  - %s" % m)
    lines.append("")
    lines.append("## 输入指纹")
    for k, v in sorted(report["inputs"].items()):
        lines.append("- %s = %s" % (k, v))
    return "\n".join(lines) + "\n"


def collect_gate_inputs(args):
    """门模式输入收集与存在性核验。缺失 → InputMissing（MISSING 退出 2）。"""
    need = {
        "rev": [os.path.join(args.rev, n) for n in
                ("config-final.txt", "summary.txt", "ko-list.txt",
                 "Module.symvers", "modules.tar.gz")],
        "ctl": [os.path.join(args.ctl, n) for n in ("config-final.txt", "summary.txt")],
    }
    for group, paths in need.items():
        for p in paths:
            if not os.path.exists(p):
                raise InputMissing("%s 缺必需产物: %s" % (group, p))
    for label, p in (("required-file", args.required_file),
                     ("delta-file", args.delta_file),
                     ("expected-file", args.expected_file)):
        if not os.path.exists(p):
            if label == "expected-file":
                raise InputMissing("expected-diff 未冻结（%s）→ 拒判（执行规则 10： "
                                   "首跑冻结前禁止第二次点火）" % p)
            raise InputMissing("%s 不存在: %s" % (label, p))
    if not os.path.exists(args.rom_tar):
        raise InputMissing("rom-tree.tar.gz 不存在: %r" % args.rom_tar)


def run_gate_mode(args):
    collect_gate_inputs(args)
    required_list, _ = read_required_file(args.required_file)
    delta_entries = parse_delta_file(read_text(args.delta_file))
    expected_names = parse_expected_names(read_text(args.expected_file))

    rev_config_text = read_text(os.path.join(args.rev, "config-final.txt"))
    ctl_config_text = read_text(os.path.join(args.ctl, "config-final.txt"))
    rev_summary = parse_summary(read_text(os.path.join(args.rev, "summary.txt")))
    ctl_summary = parse_summary(read_text(os.path.join(args.ctl, "summary.txt")))
    rev_symvers = parse_symvers(read_text(os.path.join(args.rev, "Module.symvers")))
    with open(os.path.join(args.rev, "ko-list.txt"), "r", encoding="utf-8") as fh:
        rev_ko_names = {ln.strip().rsplit("/", 1)[-1]
                        for ln in fh if ln.strip()}
    rom_modules = load_rom_modules(args.rom_tar)

    # ① 加法门
    ok_add, v_add, d_add = gate_additive(parse_config_map(rev_config_text),
                                         parse_config_map(ctl_config_text),
                                         delta_entries, expected_names)
    # ② 符号门
    ok_sym, v_sym, d_sym = gate_symbol(required_list, rom_modules, rev_ko_names,
                                       rev_symvers[0], rev_symvers[1])
    # ③ vermagic 门
    vermagic_by_module = {}
    with tarfile.open(os.path.join(args.rev, "modules.tar.gz"), "r:gz") as tf:
        for member in tf.getmembers():
            if member.isfile() and member.name.endswith(".ko"):
                base = member.name.rsplit("/", 1)[-1]
                vermagic_by_module[base] = ko_vermagic(tf.extractfile(member).read())
    try:
        ko_count = int(rev_summary["ko_count"])
    except (KeyError, ValueError):
        ko_count = -1
    ok_vm, v_vm, d_vm = gate_vermagic(vermagic_by_module, ko_count)
    # ④ 尺寸门
    ok_size, v_size, d_size = gate_size(rev_summary, args.fit)
    # ⑤ 对等复核 + ctl 稳定性
    ok_par, v_par, d_par = check_parity(rev_summary, ctl_summary)

    exit_ok = ok_add and ok_sym and ok_vm and ok_size and ok_par
    report = {
        "tool": "revenue_gate.py",
        "exit_ok": exit_ok,
        "verdict": {"additive": ok_add, "symbol": ok_sym, "vermagic": ok_vm,
                    "size": ok_size, "parity": ok_par},
        "additive": {"violations": v_add, "details": d_add},
        "symbol": {"violations": v_sym, "details": d_sym},
        "vermagic": {"violations": v_vm, "details": d_vm},
        "size": {"violations": v_size, "details": d_size},
        "parity": {"violations": v_par, "details": d_par},
        "ctl_stability": check_ctl_stability(ctl_summary),
        "inputs": {
            "rev_dir": args.rev,
            "ctl_dir": args.ctl,
            "rom_tar": args.rom_tar,
            "rom_tar_sha256": sha256_file(args.rom_tar),
            "required_file": args.required_file,
            "required_sha256": sha256_file(args.required_file),
            "delta_file": args.delta_file,
            "expected_file": args.expected_file,
            "rev_config_final_sha256": hashlib.sha256(
                rev_config_text.encode("utf-8")).hexdigest(),
            "ctl_config_final_sha256": hashlib.sha256(
                ctl_config_text.encode("utf-8")).hexdigest(),
        },
    }
    return report, exit_ok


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
        prog="revenue_gate.py",
        description="AX5 v20 收益内核 PC 端四门判定 + 1368 四锚重算（只读归档；"
                    "标准库 + pyelftools）。")
    parser.add_argument("--recompute-required", action="store_true",
                        help="重算模式：rom-tree.tar.gz 直读 157 .ko，四锚核验后"
                             "写冻结件（任一不中 = RECAL_BAD 停火，零写盘）")
    parser.add_argument("--recalc-out", default=DEFAULT_REQUIRED_FILE,
                        help="重算模式冻结件输出路径（默认 %(default)s）")
    parser.add_argument("--inventory", default=None,
                        help="重算模式可选：ko-symbol-inventory.txt 路径，做全名单"
                             "逐位对照（加强校准）")
    parser.add_argument("--rom-tar", default=DEFAULT_ROM_TAR,
                        help="rom-tree.tar.gz 路径（只读；默认 %(default)s）")
    parser.add_argument("--rev", help="门模式：rev 产物目录（11 件）")
    parser.add_argument("--ctl", help="门模式：ctl 产物目录（对照基线）")
    parser.add_argument("--out", help="门模式：报告输出目录（不存在则创建）")
    parser.add_argument("--required-file", default=DEFAULT_REQUIRED_FILE,
                        help="冻结件路径（默认 %(default)s）")
    parser.add_argument("--delta-file", default=DEFAULT_DELTA_FILE,
                        help="delta 文件路径（默认 %(default)s）")
    parser.add_argument("--expected-file", default=DEFAULT_EXPECTED_FILE,
                        help="expected-diff 冻结件路径（未冻结 = 拒判；默认 %(default)s）")
    parser.add_argument("--fit", default=None,
                        help="可选：已构建 FIT 路径，核验头 totalsize ≤ 3936256")
    return parser


def main(argv=None):
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0

    try:
        if args.recompute_required:
            required, report = recompute_required(args.rom_tar, args.inventory)
            text = render_frozen_file(required, report)
            out_dir = os.path.dirname(os.path.abspath(args.recalc_out))
            os.makedirs(out_dir, exist_ok=True)
            with open(args.recalc_out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print("RECAL_OK %s" % args.recalc_out)
            print("anchors: unique=%d refs=%d supplied=%d required=%d required_refs=%d"
                  % (report["unique_undefined"], report["references"],
                     report["supplied"], report["required"],
                     report["required_references"]))
            if "inventory_crosscheck" in report:
                print("inventory crosscheck: %s" % report["inventory_crosscheck"])
            return 0

        if not (args.rev and args.ctl and args.out):
            print("ERROR: 门模式需要 --rev/--ctl/--out（或用 --recompute-required）",
                  file=sys.stderr)
            return 2
        report, exit_ok = run_gate_mode(args)
        os.makedirs(args.out, exist_ok=True)
        json_path = os.path.join(args.out, "revenue-gate.json")
        md_path = os.path.join(args.out, "revenue-gate.md")
        with open(json_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        with open(md_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render_markdown(report))
        print("%s %s" % ("GATE_OK" if exit_ok else "GATE_RED", json_path))
        return 0 if exit_ok else 1
    except InputMissing as exc:
        print("MISSING: %s" % exc, file=sys.stderr)
        return 2
    except RecalBad as exc:
        print("RECAL_BAD %s" % exc, file=sys.stderr)
        return 1
    except ToolError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    except (OSError, EOFError, ValueError, tarfile.TarError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())