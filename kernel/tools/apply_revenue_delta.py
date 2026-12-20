"""AX5 v20 收益内核——加法配置注入工具（revenue-kernel-plan.md §3.2 规则硬编码）。

以归档生产 config 为基线（md5 守护），应用预登记加法 delta（revenue-delta.txt，
11 行 = 7 翻转 y + 1 值行 + 3 显式钉 n），生成新内核 .config。只许加法、不许改值
与翻转既有项（DEC-06 D1 加法冻结）。只用标准库；无网络；除 --out 指定的文件外
不写任何东西（--check 模式零写盘，只在 stdout 输出 unified diff）。

delta 三形态（其余任何行 → DELTA_BAD，含 =m/=n 字面量与混入注释行）：
  翻转行  CONFIG_X=y            基线 "# CONFIG_X is not set" → 原位替换；基线缺
                                → 文末追加；基线已 =y（重复加法）/=m/值行 → DELTA_BAD。
  值行    CONFIG_X=<十进制整数>  基线缺 → 文末追加；基线已有该符号（任何值形态）
                                → DELTA_BAD（防改值）。
  钉n行   # CONFIG_X is not set  基线缺 → 文末追加；基线已 not set → 幂等跳过；
                                基线 =y/=m/值行 → DELTA_BAD（钉 n 撞既有值）。

守护规则（任一命中 → stderr 单行 "DELTA_BAD <原因>" + 退出码 1）：
  基线 md5 与 --expect-md5（默认 = 生产归档 37109a0f…）不符；基线/delta 非 ASCII；
  delta 为空；delta 行超出三形态；同一符号在 delta 内重复出现。

kconfig 静默丢弃兜底不在本工具内：olddefconfig 之后由 CI 的 G-REV 22 锚断言
（11 delta 行 + 11 未动项，计划 §3.1/§3.2）负责，任何静默降级必红。

退出码：0 = 成功；1 = 守护/规则违例（DELTA_BAD）；2 = 参数错误。

用法：
  python3 apply_revenue_delta.py --base 归档config --delta revenue-delta.txt \
      --out 新config [--check] [--expect-md5 MD5]
"""
import argparse
import difflib
import hashlib
import re
import sys

# 生产归档 config 的 md5（kernel/phase0/kernel-config.txt，4730 行/121,955B）。
# 不符即守护拒绝——基线漂移（换归档/被改写）必须先走 owner 变更，不许工具静默吞。
DEFAULT_EXPECT_MD5 = "37109a0fd17168b53157baf1bf74c5cc"

RE_FLIP = re.compile(r"^CONFIG_(\w+)=y$")
RE_VALUE = re.compile(r"^CONFIG_(\w+)=(\d+)$")
RE_PINN = re.compile(r"^# CONFIG_(\w+) is not set$")
RE_BASE_SET = re.compile(r"^CONFIG_(\w+)=(.*)$")
RE_BASE_UNSET = re.compile(r"^# CONFIG_(\w+) is not set$")


class DeltaBad(Exception):
    """守护或规则违例（退出码 1）。"""


class _DeltaArgumentParser(argparse.ArgumentParser):
    """参数错误统一走 DELTA_BAD 通道：stderr 一行、退出码 2、不抛 traceback。"""

    def error(self, message):
        sys.stderr.write("DELTA_BAD %s\n" % message)
        sys.exit(2)


def _bad(reason):
    sys.stderr.write("DELTA_BAD %s\n" % reason)
    return 1


def _read_ascii(path):
    """读文件为 (bytes, ascii文本)；不可读/非 ASCII → DeltaBad。"""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        raise DeltaBad("cannot read %r: %s" % (path, exc))
    try:
        return data, data.decode("ascii")
    except UnicodeDecodeError:
        raise DeltaBad("%r is not ASCII" % path)


def _split_lines(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def classify_delta_line(line):
    """delta 行 → (kind, sym, payload)；kind ∈ {flip, value, pinn}。违例抛 DeltaBad。"""
    m = RE_FLIP.match(line)
    if m:
        return ("flip", m.group(1), None)
    m = RE_VALUE.match(line)
    if m:
        return ("value", m.group(1), m.group(2))
    m = RE_PINN.match(line)
    if m:
        return ("pinn", m.group(1), None)
    raise DeltaBad("delta line not in three forms: %r" % line)


def index_base(lines):
    """sym -> (行号, 形态)。形态 ∈ {y, m, value, unset}；首现为准。

    基线受 md5 守护（生产归档无重复符号族）；合成夹具按规范构造。
    """
    idx = {}
    for i, line in enumerate(lines):
        m = RE_BASE_UNSET.match(line)
        if m:
            idx.setdefault(m.group(1), (i, "unset"))
            continue
        m = RE_BASE_SET.match(line)
        if m:
            sym, val = m.group(1), m.group(2)
            form = "y" if val == "y" else ("m" if val == "m" else "value")
            idx.setdefault(sym, (i, form))
    return idx


def apply_delta(base_lines, entries):
    """按 §3.2 规则应用 delta。返回 (结果行表, flipped, appended, pinn_skipped)。"""
    out = list(base_lines)
    idx = index_base(base_lines)
    appended = []
    flipped = 0
    skipped = 0
    seen = set()
    for kind, sym, payload in entries:
        if sym in seen:
            raise DeltaBad("delta has duplicate symbol: CONFIG_%s" % sym)
        seen.add(sym)
        if sym in idx:
            i, form = idx[sym]
            if kind == "flip":
                if form != "unset":
                    raise DeltaBad("flip conflict: CONFIG_%s baseline already %s"
                                   " (addition-only freeze)" % (sym, form))
                out[i] = "CONFIG_%s=y" % sym
                flipped += 1
            elif kind == "value":
                raise DeltaBad("value-line conflict: CONFIG_%s baseline already"
                               " has this symbol (%s); value change forbidden"
                               % (sym, form))
            else:  # pinn
                if form == "unset":
                    skipped += 1  # 幂等跳过
                else:
                    raise DeltaBad("pinn conflict: CONFIG_%s baseline already %s"
                                   % (sym, form))
        else:
            if kind == "flip":
                appended.append("CONFIG_%s=y" % sym)
            elif kind == "value":
                appended.append("CONFIG_%s=%s" % (sym, payload))
            else:
                appended.append("# CONFIG_%s is not set" % sym)
    out.extend(appended)
    return out, flipped, len(appended), skipped


def main(argv=None):
    parser = _DeltaArgumentParser(
        prog="apply_revenue_delta.py",
        description="Apply the pre-registered additive revenue delta to the "
                    "archived production kernel config (additions only; "
                    "stdlib only; deterministic).",
    )
    parser.add_argument("--base", required=True,
                        help="archived production kernel config (baseline)")
    parser.add_argument("--delta", required=True,
                        help="revenue delta file (three-form lines only)")
    parser.add_argument("--out",
                        help="output config path (required unless --check)")
    parser.add_argument("--check", action="store_true",
                        help="dry-run: print unified diff to stdout, write nothing")
    parser.add_argument("--expect-md5", default=DEFAULT_EXPECT_MD5,
                        help="expected md5 of the baseline (default: production"
                             " archive 37109a0f...)")
    args = parser.parse_args(argv)

    try:
        base_data, base_text = _read_ascii(args.base)
    except DeltaBad as exc:
        return _bad(str(exc))
    got_md5 = hashlib.md5(base_data).hexdigest()
    if got_md5 != args.expect_md5:
        return _bad("baseline md5 mismatch: got %s, expected %s"
                    % (got_md5, args.expect_md5))

    try:
        _, delta_text = _read_ascii(args.delta)
    except DeltaBad as exc:
        return _bad(str(exc))

    base_lines = _split_lines(base_text)
    delta_lines = _split_lines(delta_text)
    if not delta_lines:
        return _bad("delta file is empty")

    try:
        entries = [classify_delta_line(line) for line in delta_lines]
        result, flipped, appended, skipped = apply_delta(base_lines, entries)
    except DeltaBad as exc:
        return _bad(str(exc))

    if args.check:
        diff = difflib.unified_diff(base_lines, result,
                                    fromfile=args.base,
                                    tofile=args.out or "revenue-delta-applied",
                                    lineterm="")
        diff_text = "\n".join(diff)
        if diff_text:
            sys.stdout.write(diff_text + "\n")
        return 0

    if not args.out:
        sys.stderr.write("DELTA_BAD --out is required (unless --check)\n")
        return 2

    try:
        with open(args.out, "wb") as fh:
            fh.write(("\n".join(result) + "\n").encode("ascii"))
    except OSError as exc:
        return _bad("cannot write out %r: %s" % (args.out, exc))

    sys.stdout.write("DELTA_OK flipped=%d appended=%d pinn_skipped=%d\n"
                     % (flipped, appended, skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())