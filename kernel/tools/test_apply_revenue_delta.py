"""apply_revenue_delta.py 回归测试（revenue-kernel-plan.md R1.3 / R1.4）。

全部使用合成夹具、无网络；依赖归档的用例（delta 形态钉死 / 真归档重放）在
缺少对应文件时单独 skip。项目根目录运行：
    python -I -B -m unittest discover -s kernel/tools -p "test_apply_revenue_delta.py" -v
"""
import contextlib
import hashlib
import io
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import apply_revenue_delta

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(TOOLS_DIR))
DELTA_PATH = os.path.join(REPO_ROOT, "kernel", "phase0", "revenue-delta.txt")
BASE_CONFIG_PATH = os.path.join(REPO_ROOT, "kernel", "phase0", "kernel-config.txt")

# R1.1 核对口径：每行必须全行匹配三形态之一（无尾注释、无尾空白）
DELTA_SHAPE_RE = re.compile(r"^(CONFIG_\w+=(y|\d+)|# CONFIG_\w+ is not set)$")

# §3.1 预登记的 delta 符号序（11 行）
EXPECTED_DELTA_SEQUENCE = [
    ("flip", "SWAP", None),
    ("flip", "ZSMALLOC", None),
    ("flip", "ZRAM", None),
    ("flip", "SLUB_DEBUG", None),
    ("flip", "PROC_PAGE_MONITOR", None),
    ("flip", "DETECT_HUNG_TASK", None),
    ("value", "DEFAULT_HUNG_TASK_TIMEOUT", "300"),
    ("flip", "KALLSYMS", None),
    ("pinn", "KALLSYMS_ALL", None),
    ("pinn", "SLUB_DEBUG_ON", None),
    ("pinn", "BOOTPARAM_HUNG_TASK_PANIC", None),
]

# R1.4 真归档重放预登记：6 翻转符号 + 5 追加行（delta 序）
ARCHIVE_FLIP_SYMBOLS = ["SWAP", "ZSMALLOC", "SLUB_DEBUG",
                        "PROC_PAGE_MONITOR", "DETECT_HUNG_TASK", "KALLSYMS"]
ARCHIVE_APPENDS = [
    "CONFIG_ZRAM=y",
    "CONFIG_DEFAULT_HUNG_TASK_TIMEOUT=300",
    "# CONFIG_KALLSYMS_ALL is not set",
    "# CONFIG_SLUB_DEBUG_ON is not set",
    "# CONFIG_BOOTPARAM_HUNG_TASK_PANIC is not set",
]


def write_fixture(tmp, name, lines):
    path = os.path.join(tmp, name)
    data = ("\n".join(lines) + "\n").encode("ascii")
    with open(path, "wb") as fh:
        fh.write(data)
    return path, hashlib.md5(data).hexdigest()


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = apply_revenue_delta.main(argv)
    return rc, out.getvalue(), err.getvalue()


def run_apply(tmp, base_lines, delta_lines, expect_md5=None, check=False,
              with_out=True, out_name="out.config"):
    """合成夹具跑一次工具。返回 (rc, stdout, stderr, out_path)。"""
    base, md5 = write_fixture(tmp, "base.config", base_lines)
    delta, _ = write_fixture(tmp, "delta.txt", delta_lines)
    argv = ["--base", base, "--delta", delta,
            "--expect-md5", expect_md5 if expect_md5 is not None else md5]
    if check:
        argv.append("--check")
    elif with_out:
        argv += ["--out", os.path.join(tmp, out_name)]
    rc, stdout, stderr = run_main(argv)
    return rc, stdout, stderr, os.path.join(tmp, out_name)


class ApplyRevenueDeltaTest(unittest.TestCase):

    # ---- R1.2 ----
    def test_help(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                apply_revenue_delta.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)

    # ---- 翻转规则 ----
    def test_flip_inplace(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, stdout, stderr, out_path = run_apply(
                tmp,
                ["# fixture", "CONFIG_MODULES=y", "# CONFIG_SWAP is not set"],
                ["CONFIG_SWAP=y"])
            self.assertEqual(rc, 0, stderr)
            self.assertIn("DELTA_OK flipped=1 appended=0 pinn_skipped=0", stdout)
            with open(out_path, "rb") as fh:
                self.assertEqual(fh.read(),
                                 b"# fixture\nCONFIG_MODULES=y\nCONFIG_SWAP=y\n")

    def test_flip_append_when_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, stdout, stderr, out_path = run_apply(
                tmp,
                ["CONFIG_MODULES=y"],
                ["CONFIG_ZRAM=y"])
            self.assertEqual(rc, 0, stderr)
            self.assertIn("DELTA_OK flipped=0 appended=1", stdout)
            with open(out_path, "rb") as fh:
                self.assertEqual(fh.read(),
                                 b"CONFIG_MODULES=y\nCONFIG_ZRAM=y\n")

    def test_flip_conflict_already_set_rejects(self):
        for base_form in ("CONFIG_SWAP=y", "CONFIG_SWAP=m", "CONFIG_SWAP=7"):
            with tempfile.TemporaryDirectory() as tmp:
                rc, _, stderr, _ = run_apply(
                    tmp,
                    ["# fixture", base_form],
                    ["CONFIG_SWAP=y"])
                self.assertEqual(rc, 1, "%s: 期望 DELTA_BAD" % base_form)
                self.assertTrue(stderr.startswith("DELTA_BAD"), stderr)
                self.assertIn("flip conflict", stderr)

    # ---- 值行规则 ----
    def test_value_append_when_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, stdout, stderr, out_path = run_apply(
                tmp,
                ["CONFIG_MODULES=y"],
                ["CONFIG_DEFAULT_HUNG_TASK_TIMEOUT=300"])
            self.assertEqual(rc, 0, stderr)
            with open(out_path, "rb") as fh:
                self.assertEqual(fh.read(),
                                 b"CONFIG_MODULES=y\n"
                                 b"CONFIG_DEFAULT_HUNG_TASK_TIMEOUT=300\n")

    def test_value_conflict_rejects(self):
        for base_form in ("CONFIG_FOO_BAR=180", "CONFIG_FOO_BAR=y",
                          "CONFIG_FOO_BAR=m"):
            with tempfile.TemporaryDirectory() as tmp:
                rc, _, stderr, _ = run_apply(
                    tmp,
                    ["# fixture", base_form],
                    ["CONFIG_FOO_BAR=300"])
                self.assertEqual(rc, 1, "%s: 期望 DELTA_BAD" % base_form)
                self.assertTrue(stderr.startswith("DELTA_BAD"), stderr)
                self.assertIn("value-line conflict", stderr)

    # ---- 钉 n 规则 ----
    def test_pinn_idempotent_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = ["CONFIG_MODULES=y", "# CONFIG_KALLSYMS_ALL is not set"]
            rc, stdout, stderr, out_path = run_apply(
                tmp, base, ["# CONFIG_KALLSYMS_ALL is not set"])
            self.assertEqual(rc, 0, stderr)
            self.assertIn("DELTA_OK flipped=0 appended=0 pinn_skipped=1", stdout)
            with open(out_path, "rb") as fh:
                self.assertEqual(fh.read(),
                                 ("\n".join(base) + "\n").encode("ascii"))

    def test_pinn_conflict_rejects(self):
        for base_form in ("CONFIG_KALLSYMS_ALL=y", "CONFIG_KALLSYMS_ALL=m",
                          "CONFIG_KALLSYMS_ALL=1"):
            with tempfile.TemporaryDirectory() as tmp:
                rc, _, stderr, _ = run_apply(
                    tmp,
                    ["# fixture", base_form],
                    ["# CONFIG_KALLSYMS_ALL is not set"])
                self.assertEqual(rc, 1, "%s: 期望 DELTA_BAD" % base_form)
                self.assertTrue(stderr.startswith("DELTA_BAD"), stderr)
                self.assertIn("pinn conflict", stderr)

    def test_pinn_append_when_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, stdout, stderr, out_path = run_apply(
                tmp,
                ["CONFIG_MODULES=y"],
                ["# CONFIG_SLUB_DEBUG_ON is not set"])
            self.assertEqual(rc, 0, stderr)
            self.assertIn("DELTA_OK flipped=0 appended=1", stdout)
            with open(out_path, "rb") as fh:
                self.assertEqual(fh.read(),
                                 b"CONFIG_MODULES=y\n"
                                 b"# CONFIG_SLUB_DEBUG_ON is not set\n")

    # ---- 守护规则 ----
    def test_md5_mismatch_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, _, stderr, _ = run_apply(
                tmp,
                ["# CONFIG_SWAP is not set"],
                ["CONFIG_SWAP=y"],
                expect_md5="0" * 32)
            self.assertEqual(rc, 1)
            self.assertTrue(stderr.startswith("DELTA_BAD"), stderr)
            self.assertIn("md5 mismatch", stderr)

    def test_malformed_delta_lines_reject(self):
        bad_lines = [
            "CONFIG_X=m",                    # =m 字面量
            "CONFIG_X=n",                    # =n 字面量（钉 n 唯一形态是 # ... is not set）
            "CONFIG_X=0x10",                 # 非十进制值行
            "# stray comment line",          # 混入注释行
            "garbage",                       # 垃圾行
            "CONFIG_SWAP=y trailing junk",   # 尾随垃圾
            "  CONFIG_SWAP=y",               # 前导空白
        ]
        for bad in bad_lines:
            with tempfile.TemporaryDirectory() as tmp:
                rc, _, stderr, _ = run_apply(
                    tmp,
                    ["# CONFIG_SWAP is not set"],
                    ["CONFIG_ZRAM=y", bad])
                self.assertEqual(rc, 1, "%r: 期望 DELTA_BAD" % bad)
                self.assertTrue(stderr.startswith("DELTA_BAD"), stderr)
        # 内嵌空行同样拒绝
        with tempfile.TemporaryDirectory() as tmp:
            rc, _, stderr, _ = run_apply(
                tmp,
                ["# CONFIG_SWAP is not set"],
                ["CONFIG_ZRAM=y", "", "CONFIG_SLUB_DEBUG=y"])
            self.assertEqual(rc, 1)
            self.assertIn("DELTA_BAD", stderr)

    def test_empty_delta_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, md5 = write_fixture(tmp, "base.config", ["CONFIG_MODULES=y"])
            delta_path = os.path.join(tmp, "delta-empty.txt")
            with open(delta_path, "wb"):
                pass  # 0 字节 = 空 delta
            rc, _, stderr = run_main(["--base", base, "--delta", delta_path,
                                      "--expect-md5", md5])
            self.assertEqual(rc, 1)
            self.assertIn("delta file is empty", stderr)

    def test_duplicate_symbol_in_delta_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, _, stderr, _ = run_apply(
                tmp,
                ["# CONFIG_SWAP is not set"],
                ["CONFIG_SWAP=y", "CONFIG_SWAP=y"])
            self.assertEqual(rc, 1)
            self.assertIn("duplicate symbol", stderr)

    # ---- --check 模式 ----
    def test_check_mode_diff_and_no_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "should-not-exist.config")
            base, md5 = write_fixture(tmp, "base.config",
                                      ["# fixture", "# CONFIG_SWAP is not set"])
            delta, _ = write_fixture(tmp, "delta.txt",
                                     ["CONFIG_SWAP=y", "CONFIG_ZRAM=y"])
            rc, stdout, stderr = run_main([
                "--base", base, "--delta", delta,
                "--expect-md5", md5, "--check"])
            self.assertEqual(rc, 0, stderr)
            self.assertIn("-# CONFIG_SWAP is not set", stdout)
            self.assertIn("+CONFIG_SWAP=y", stdout)
            self.assertIn("+CONFIG_ZRAM=y", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertFalse(os.path.exists(out_path),
                             "--check 模式不得写盘")

    def test_missing_out_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, md5 = write_fixture(tmp, "base.config",
                                      ["# CONFIG_SWAP is not set"])
            delta, _ = write_fixture(tmp, "delta.txt", ["CONFIG_SWAP=y"])
            rc, _, stderr = run_main(["--base", base, "--delta", delta,
                                      "--expect-md5", md5])
            self.assertEqual(rc, 2)
            self.assertTrue(stderr.startswith("DELTA_BAD"), stderr)

    # ---- R1.1 delta 工件形态钉死 ----
    @unittest.skipUnless(os.path.exists(DELTA_PATH), "需要 revenue-delta.txt")
    def test_delta_file_shape(self):
        with open(DELTA_PATH, "rb") as fh:
            data = fh.read()
        self.assertEqual(data.count(b"\r\n"), 0, "delta 文件必须 LF")
        lines = data.decode("ascii").split("\n")
        self.assertEqual(lines[-1], "")
        lines = lines[:-1]
        self.assertEqual(len(lines), 11, "R1.1: wc -l 必须 = 11")
        for line in lines:
            self.assertRegex(line, DELTA_SHAPE_RE)
        sequence = [apply_revenue_delta.classify_delta_line(line)
                    for line in lines]
        self.assertEqual(sequence, EXPECTED_DELTA_SEQUENCE)
        n_flip = sum(1 for k, _, _ in sequence if k == "flip")
        n_value = sum(1 for k, _, _ in sequence if k == "value")
        n_pinn = sum(1 for k, _, _ in sequence if k == "pinn")
        self.assertEqual((n_flip, n_value, n_pinn), (7, 1, 3))

    # ---- R1.4 真归档重放 ----
    @unittest.skipUnless(os.path.exists(BASE_CONFIG_PATH), "需要归档 config")
    def test_archive_replay(self):
        with open(BASE_CONFIG_PATH, "rb") as fh:
            base_data = fh.read()
        # 默认 --expect-md5 = 生产归档 md5；归档漂移时本测试必红（正确行为）
        self.assertEqual(hashlib.md5(base_data).hexdigest(),
                         apply_revenue_delta.DEFAULT_EXPECT_MD5)
        base_lines = base_data.decode("ascii").split("\n")
        self.assertEqual(base_lines[-1], "")
        base_lines = base_lines[:-1]
        # 基线形态核对：6 翻转符号各恰一行 "is not set"；5 追加符号零出现
        expected = list(base_lines)
        for sym in ARCHIVE_FLIP_SYMBOLS:
            target = "# CONFIG_%s is not set" % sym
            hits = [i for i, l in enumerate(base_lines) if l == target]
            self.assertEqual(len(hits), 1,
                             "基线中 %s 的 not-set 行必须恰 1 处，实际 %d"
                             % (target, len(hits)))
            expected[hits[0]] = "CONFIG_%s=y" % sym
        for sym in ["ZRAM", "DEFAULT_HUNG_TASK_TIMEOUT", "KALLSYMS_ALL",
                    "SLUB_DEBUG_ON", "BOOTPARAM_HUNG_TASK_PANIC"]:
            for l in base_lines:
                self.assertFalse(l.startswith("CONFIG_%s=" % sym),
                                 "追加符号 %s 不应在基线中出现" % sym)
                self.assertFalse(l == "# CONFIG_%s is not set" % sym)
        # 跑工具（临时 out）
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "replay.config")
            rc, stdout, stderr = run_main([
                "--base", BASE_CONFIG_PATH, "--delta", DELTA_PATH,
                "--out", out_path])
            self.assertEqual(rc, 0, stderr)
            self.assertIn("DELTA_OK flipped=6 appended=5 pinn_skipped=0", stdout)
            with open(out_path, "rb") as fh:
                result_text = fh.read().decode("ascii")
        result_lines = result_text.split("\n")
        self.assertEqual(result_lines[-1], "")
        result_lines = result_lines[:-1]
        # 零多余行：结果 = 基线（6 处原位翻转）+ 5 追加（delta 序），别无变化
        self.assertEqual(len(result_lines), len(base_lines) + 5)
        self.assertEqual(result_lines[:len(base_lines)], expected)
        self.assertEqual(result_lines[len(base_lines):], ARCHIVE_APPENDS)


if __name__ == "__main__":
    unittest.main()