"""revenue_gate.py 回归测试（revenue-kernel-plan.md R3.4）。

合成夹具走五功能正反例（纯逻辑函数）+ CLI 退出码通道；重算模式的全量四锚
核验属真归档执行（R3.2 验证步），不在单测内跑（157 个 ELF 解析过慢）。
项目根目录运行：
    python -I -B -m unittest discover -s kernel/tools -p "test_revenue_gate.py" -v
"""
import contextlib
import io
import json
import os
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import revenue_gate as rg

VM_TARGET = rg.VERMAGIC_TARGET


# --------------------------------------------------------------------------
# 合成夹具构造器
# --------------------------------------------------------------------------

def mk_additive():
    """加法门夹具：delta 3 符号（翻转/值行/钉 n）+ 派生白名单。"""
    delta = [("flip", "CONFIG_SWAP", None),
             ("value", "CONFIG_FOO_TIMEOUT", "300"),
             ("pinn", "CONFIG_BAR_ALL", None)]
    ctl = {"CONFIG_SWAP": "n", "CONFIG_MODULES": "y", "CONFIG_BAR": "m",
           "CONFIG_HOSTNAME": "y"}
    rev = {"CONFIG_SWAP": "y", "CONFIG_MODULES": "y", "CONFIG_BAR": "m",
           "CONFIG_HOSTNAME": "y", "CONFIG_FOO_TIMEOUT": "300",
           "CONFIG_BAR_ALL": "n", "CONFIG_ZSWAP": "y"}
    return delta, ctl, rev, {"CONFIG_ZSWAP"}


def mk_symbol():
    """符号门夹具：134 树内 + 23 树外（预登记计数）；满足方三口径。"""
    in_tree = ["mod%03d.ko" % i for i in range(134)]
    oot = ["oot%02d.ko" % i for i in range(23)]
    vmlinux = {"vmlinux_sym_%03d" % i for i in range(50)}
    vmlinux |= {"req_%03d" % i for i in range(20)}
    module_exports = {"mod_sym_%03d" % i for i in range(30)}
    rom = {}
    for b in in_tree:
        rom[b] = ({"vmlinux_sym_000", "mod_sym_000"}, set())
    for i, b in enumerate(oot):
        rom[b] = ({"oot_sym_%03d" % i, "vmlinux_sym_001"},
                  {"oot_sym_%03d" % i})
    required = ["req_%03d" % i for i in range(20)]
    return rom, required, set(in_tree), vmlinux, module_exports


def mk_ctl_summary():
    """ctl 稳定性夹具：逐字段对齐 run-3 tree-b 锚。"""
    a = rg.RUN3_TREEB_ANCHORS
    return {
        "Image": "%d %s" % (a["Image_bytes"], a["Image_sha256"]),
        "vmlinux_size": str(a["vmlinux_size"]),
        "vmlinux_sha256": a["vmlinux_sha256"],
        "config-final.txt": "121974 %s" % a["config_final_sha256"],
        "Module.symvers": "495932 %s" % a["module_symvers_sha256"],
        "ko_count": str(a["ko_count"]),
        "config_m_count": str(a["config_m_count"]),
    }


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = rg.main(argv)
    return rc, out.getvalue(), err.getvalue()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


# --------------------------------------------------------------------------
# CLI 通道
# --------------------------------------------------------------------------

class RevenueGateCliTest(unittest.TestCase):

    def test_help(self):
        rc, out, _ = run_main(["--help"])
        self.assertEqual(rc, 0)
        self.assertIn("--recompute-required", out)

    def test_missing_gate_args_exit2(self):
        rc, _, err = run_main([])
        self.assertEqual(rc, 2)
        self.assertTrue(err.startswith("ERROR:"), err)

    def test_missing_inputs_exit2(self):
        with tempfile.TemporaryDirectory() as tmp:
            rev = os.path.join(tmp, "rev")
            ctl = os.path.join(tmp, "ctl")
            os.makedirs(rev)
            os.makedirs(ctl)
            write(os.path.join(rev, "config-final.txt"), "CONFIG_MODULES=y\n")
            # ctl/rev 其余产物缺失 → MISSING 退出 2
            rc, _, err = run_main(["--rev", rev, "--ctl", ctl,
                                   "--out", os.path.join(tmp, "out"),
                                   "--rom-tar", os.path.join(tmp, "none.tar")])
            self.assertEqual(rc, 2)
            self.assertTrue(err.startswith("MISSING:"), err)

    def test_expected_unfrozen_exit2(self):
        """expected-diff 未冻结 → 拒判（执行规则 10 双保险）。"""
        with tempfile.TemporaryDirectory() as tmp:
            rev = os.path.join(tmp, "rev")
            ctl = os.path.join(tmp, "ctl")
            os.makedirs(rev)
            os.makedirs(ctl)
            for name in ("config-final.txt", "summary.txt", "ko-list.txt",
                         "Module.symvers"):
                write(os.path.join(rev, name), "")
            with tarfile.open(os.path.join(rev, "modules.tar.gz"), "w:gz"):
                pass
            for name in ("config-final.txt", "summary.txt"):
                write(os.path.join(ctl, name), "")
            required = os.path.join(tmp, "required.txt")
            write(required, "# frozen\n" + "".join(
                "CONFIG_SYM_%04d\n" % i for i in range(1368)))
            delta = os.path.join(tmp, "delta.txt")
            write(delta, "CONFIG_SWAP=y\n")
            expected = os.path.join(tmp, "expected.txt")  # 不存在 = 未冻结
            rc, _, err = run_main(["--rev", rev, "--ctl", ctl,
                                   "--out", os.path.join(tmp, "out"),
                                   "--rom-tar", os.path.join(tmp, "none.tar"),
                                   "--required-file", required,
                                   "--delta-file", delta,
                                   "--expected-file", expected])
            self.assertEqual(rc, 2)
            self.assertIn("未冻结", err)

    def test_frozen_count_drift_exit2(self):
        """冻结件计数漂移（!= 1368）→ MISSING 退出 2（仪器校准漂移）。"""
        with tempfile.TemporaryDirectory() as tmp:
            rev = os.path.join(tmp, "rev")
            ctl = os.path.join(tmp, "ctl")
            os.makedirs(rev)
            os.makedirs(ctl)
            for name in ("config-final.txt", "summary.txt", "ko-list.txt",
                         "Module.symvers"):
                write(os.path.join(rev, name), "")
            with tarfile.open(os.path.join(rev, "modules.tar.gz"), "w:gz"):
                pass
            for name in ("config-final.txt", "summary.txt"):
                write(os.path.join(ctl, name), "")
            required = os.path.join(tmp, "required.txt")
            write(required, "CONFIG_TOO_FEW\n")
            delta = os.path.join(tmp, "delta.txt")
            write(delta, "CONFIG_SWAP=y\n")
            expected = os.path.join(tmp, "expected.txt")
            write(expected, "")
            rom_dummy = os.path.join(tmp, "rom.tar")  # 存在性占位（计数核验在后）
            with open(rom_dummy, "wb"):
                pass
            rc, _, err = run_main(["--rev", rev, "--ctl", ctl,
                                   "--out", os.path.join(tmp, "out"),
                                   "--rom-tar", rom_dummy,
                                   "--required-file", required,
                                   "--delta-file", delta,
                                   "--expected-file", expected])
            self.assertEqual(rc, 2)
            self.assertIn("1368", err)


# --------------------------------------------------------------------------
# ① 加法门
# --------------------------------------------------------------------------

class AdditiveGateTest(unittest.TestCase):

    def test_green(self):
        delta, ctl, rev, expected = mk_additive()
        ok, violations, details = rg.gate_additive(rev, ctl, delta, expected)
        self.assertTrue(ok, violations)
        self.assertEqual(details["delta_symbols"], 3)

    def test_unexpected_addition_red(self):
        delta, ctl, rev, expected = mk_additive()
        rev = dict(rev)
        rev["CONFIG_UNEXPECTED"] = "y"
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)
        self.assertTrue(any("UNEXPECTED_ADDITION" in v for v in violations))

    def test_value_change_hard_rule_red(self):
        """既有 =y 改值 = 硬规则，与 expected 冻结无关。"""
        delta, ctl, rev, expected = mk_additive()
        rev = dict(rev)
        rev["CONFIG_MODULES"] = "n"
        expected = expected | {"CONFIG_MODULES"}  # 白名单也救不了硬规则
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)
        self.assertTrue(any("改值" in v or "硬规则" in v for v in violations))

    def test_m_flip_red(self):
        delta, ctl, rev, expected = mk_additive()
        rev = dict(rev)
        rev["CONFIG_BAR"] = "y"
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)

    def test_delta_misplacement_red(self):
        """delta 符号落位不符（翻转未生效）→ 红。"""
        delta, ctl, rev, expected = mk_additive()
        rev = dict(rev)
        rev["CONFIG_SWAP"] = "n"  # 翻转未落位
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)
        self.assertTrue(any("delta 翻转" in v for v in violations))

    def test_pinn_present_in_ctl_red(self):
        """钉 n 符号不应在 ctl 侧出现。"""
        delta, ctl, rev, expected = mk_additive()
        ctl = dict(ctl)
        ctl["CONFIG_BAR_ALL"] = "n"
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)
        self.assertTrue(any("ctl 侧已存在" in v for v in violations))

    def test_flip_absent_ctl_green(self):
        """§3.2 追加形态：delta =y 行基线缺席（非 not-set）→ 文末追加，合法落位。

        出处：run 50648405582 首跑校准——CONFIG_ZRAM 在 ctl 侧 config-final 无
        任何符号行（Kconfig 可见性依赖未满足），delta 追加后 olddefconfig 物化
        =y；原检查仅接受 ctl "n" 致误红（GATE_RED 唯一违规项）。
        """
        delta, ctl, rev, expected = mk_additive()
        delta = delta + [("flip", "CONFIG_ZRAM_APPEND", None)]
        rev = dict(rev)
        rev["CONFIG_ZRAM_APPEND"] = "y"
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertTrue(ok, violations)

    def test_flip_ctl_y_red(self):
        """重复加法守护不放宽：ctl 已 =y + delta =y → 红。"""
        delta, ctl, rev, expected = mk_additive()
        delta = delta + [("flip", "CONFIG_DUP", None)]
        ctl = dict(ctl)
        ctl["CONFIG_DUP"] = "y"
        rev = dict(rev)
        rev["CONFIG_DUP"] = "y"
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)
        self.assertTrue(any("delta 翻转 CONFIG_DUP" in v for v in violations))

    def test_flip_ctl_m_red(self):
        """=m 不变式：delta =y 行撞 ctl =m → 红。"""
        delta, ctl, rev, expected = mk_additive()
        delta = delta + [("flip", "CONFIG_BAR_M", None)]
        ctl = dict(ctl)
        ctl["CONFIG_BAR_M"] = "m"
        rev = dict(rev)
        rev["CONFIG_BAR_M"] = "y"
        ok, violations, _ = rg.gate_additive(rev, ctl, delta, expected)
        self.assertFalse(ok)
        self.assertTrue(any("delta 翻转 CONFIG_BAR_M" in v for v in violations))


# --------------------------------------------------------------------------
# ② 符号门
# --------------------------------------------------------------------------

class SymbolGateTest(unittest.TestCase):

    def test_green(self):
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        ok, violations, details = rg.gate_symbol(required, rom, ko_names,
                                                 vmlinux, modules)
        self.assertTrue(ok, violations)
        self.assertEqual(details["oot_count"], 23)

    def test_missing_export_red(self):
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        vmlinux = set(vmlinux)
        vmlinux.discard("req_000")
        ok, violations, _ = rg.gate_symbol(required, rom, ko_names, vmlinux, modules)
        self.assertFalse(ok)
        self.assertTrue(any("REQUIRED_NOT_IN_VMLINUX req_000" == v
                            for v in violations))

    def test_collision_red(self):
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        vmlinux = set(vmlinux) | {"mod_sym_000"}  # 同名冲突
        ok, violations, _ = rg.gate_symbol(required, rom, ko_names, vmlinux, modules)
        self.assertFalse(ok)
        self.assertTrue(any(v.startswith("EXPORT_COLLISION") for v in violations))

    def test_oot_drift_red(self):
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        ko_names = set(ko_names) | {"oot00.ko"}  # 树外计数 22 ≠ 23
        ok, violations, _ = rg.gate_symbol(required, rom, ko_names, vmlinux, modules)
        self.assertFalse(ok)
        self.assertTrue(any("OOT_SET_DRIFT" in v for v in violations))

    def test_unresolved_red(self):
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        rom = {b: (u, e) for b, (u, e) in rom.items()}
        rom["mod000.ko"] = ({"nowhere_sym"}, set())
        ok, violations, details = rg.gate_symbol(required, rom, ko_names,
                                                 vmlinux, modules)
        self.assertFalse(ok)
        self.assertTrue(any("UNRESOLVED nowhere_sym" in v for v in violations))
        self.assertEqual(details["unresolved_total"], 1)

    def test_in_tree_not_satisfied_by_prod_exports_of_in_tree(self):
        """反掩蔽：树内模块的 prod 对导出面不进满足方（只有树外 blob 进）。"""
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        # 给一个树内 prod 模块加导出——它不在 oot 集合，不得当满足方
        rom["mod001.ko"] = ({"vmlinux_sym_000"}, {"mod001_export"})
        rom["mod002.ko"] = ({"mod001_export"}, set())  # 引用它 → 应红
        ok, violations, _ = rg.gate_symbol(required, rom, ko_names, vmlinux, modules)
        self.assertFalse(ok)
        self.assertTrue(any("UNRESOLVED mod001_export ← mod002.ko" in v
                            for v in violations))


# --------------------------------------------------------------------------
# ③ vermagic 门 / ④ 尺寸门 / ⑤ 对等与稳定性
# --------------------------------------------------------------------------

class VermagicGateTest(unittest.TestCase):

    def test_green(self):
        ok, violations, details = rg.gate_vermagic({"a.ko": VM_TARGET,
                                                    "b.ko": VM_TARGET}, 2)
        self.assertTrue(ok, violations)
        self.assertEqual(details["ok"], 2)

    def test_mismatch_red(self):
        ok, violations, _ = rg.gate_vermagic({"a.ko": VM_TARGET,
                                              "b.ko": "5.4.213 SMP preempt "
                                                        "mod_unload ARMv7 p2v8"}, 2)
        self.assertFalse(ok)  # 缺尾空格 = 红（run 2 勘误口径）
        self.assertTrue(any("VERMAGIC_MISMATCH b.ko" in v for v in violations))

    def test_count_mismatch_red(self):
        ok, violations, _ = rg.gate_vermagic({"a.ko": VM_TARGET}, 148)
        self.assertFalse(ok)
        self.assertTrue(any("VERMAGIC_COUNT" in v for v in violations))


class SizeGateTest(unittest.TestCase):

    def base_summary(self, gz, lzma):
        return {"image_gz_bytes": str(gz), "image_lzma_bytes": str(lzma),
                "xz_version": "xz (XZ Utils) 5.2.5", "revenue_anchor_pass": "1"}

    def test_green_both_within(self):
        ok, violations, details = rg.gate_size(self.base_summary(3871492, 2896317))
        self.assertTrue(ok, violations)
        self.assertEqual(details["projected_totalsize_lzma"],
                         2896317 + rg.STRUCT_OVERHEAD)

    def test_single_over_green_with_record(self):
        """仅 lzma 超 = 有路线（KALLSYMS 回退），不红；记录在案。"""
        ok, violations, details = rg.gate_size(
            self.base_summary(3871492, rg.BLOB_BUDGET + 1))
        self.assertTrue(ok, violations)
        self.assertFalse(details["lzma_within_budget"])
        self.assertTrue(details["gz_within_budget"])

    def test_both_over_red(self):
        ok, violations, _ = rg.gate_size(
            self.base_summary(rg.BLOB_BUDGET + 1, rg.BLOB_BUDGET + 1))
        self.assertFalse(ok)
        self.assertTrue(any("SIZE_BOTH_BAD" in v for v in violations))

    def test_fit_over_red(self):
        with tempfile.TemporaryDirectory() as tmp:
            import struct
            fit = os.path.join(tmp, "revenue.fit")
            with open(fit, "wb") as fh:
                fh.write(b"\xd0\x0d\xfe\xed"
                         + struct.pack(">I", rg.TOTALSIZE_BUDGET + 1) + b"\0" * 64)
            ok, violations, _ = rg.gate_size(self.base_summary(100, 200), fit)
            self.assertFalse(ok)
            self.assertTrue(any("SIZE_FIT_BAD" in v for v in violations))

    def test_missing_summary_key_raises(self):
        with self.assertRaises(rg.InputMissing):
            rg.gate_size({"image_gz_bytes": "1"})


class ParityStabilityTest(unittest.TestCase):

    def test_parity_green(self):
        s = {"ko_count": "148", "config_m_count": "147"}
        ok, violations, _ = rg.check_parity(s, s)
        self.assertTrue(ok, violations)

    def test_parity_drift_red(self):
        rev = {"ko_count": "148", "config_m_count": "147"}
        ctl = {"ko_count": "148", "config_m_count": "146"}
        ok, violations, _ = rg.check_parity(rev, ctl)
        self.assertFalse(ok)
        self.assertTrue(any("M_PARITY" in v for v in violations))

    def test_ctl_stability_match(self):
        cs = rg.check_ctl_stability(mk_ctl_summary())
        self.assertTrue(cs["match"], cs["mismatches"])

    def test_ctl_stability_drift(self):
        s = mk_ctl_summary()
        s["Image"] = "7932288 " + "0" * 64
        cs = rg.check_ctl_stability(s)
        self.assertFalse(cs["match"])
        self.assertTrue(any("Image_sha256" in m for m in cs["mismatches"]))


# --------------------------------------------------------------------------
# 工具函数与冻结件
# --------------------------------------------------------------------------

class HelperTest(unittest.TestCase):

    def test_parse_delta_file_bad_line(self):
        with self.assertRaises(rg.ToolError):
            rg.parse_delta_file("CONFIG_X=m\n")

    def test_parse_config_map(self):
        m = rg.parse_config_map("CONFIG_FOO=y\n# CONFIG_BAR is not set\njunk\n")
        self.assertEqual(m, {"CONFIG_FOO": "y", "CONFIG_BAR": "n"})

    def test_read_required_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.txt")
            write(good, "# comment\n" + "".join(
                "CONFIG_SYM_%04d\n" % i for i in range(1368)))
            symbols, comments = rg.read_required_file(good)
            self.assertEqual(len(symbols), 1368)
            self.assertTrue(comments)
            bad = os.path.join(tmp, "bad.txt")
            write(bad, "CONFIG_ONLY_ONE\n")
            with self.assertRaises(rg.InputMissing):
                rg.read_required_file(bad)
            dup = os.path.join(tmp, "dup.txt")
            write(dup, "".join("CONFIG_SAME\n" for _ in range(1368)))
            with self.assertRaises(rg.InputMissing):
                rg.read_required_file(dup)

    def test_render_frozen_file_deterministic(self):
        report = {"rom_tar_sha256": "ab" * 32, "subset_modules": 154,
                  "full_modules": 157,
                  "drop_basenames": sorted(rg.ANCHOR_DROP_BASENAMES)}
        required = ["CONFIG_A", "CONFIG_B"]
        t1 = rg.render_frozen_file(required, report)
        t2 = rg.render_frozen_file(required, report)
        self.assertEqual(t1, t2)
        self.assertIn("ALL HIT", t1)
        self.assertIn("CONFIG_A", t1)

    def test_json_report_schema(self):
        """报告 schema 冻结段：五布尔 + 必需节齐全。"""
        rom, required, ko_names, vmlinux, modules = mk_symbol()
        ok, _, details = rg.gate_symbol(required, rom, ko_names, vmlinux, modules)
        self.assertTrue(ok)
        report = {"verdict": {"additive": ok, "symbol": ok, "vermagic": True,
                              "size": True, "parity": True},
                  "symbol": {"details": details}}
        dumped = json.dumps(report, ensure_ascii=False)
        self.assertEqual(json.loads(dumped)["verdict"]["symbol"], True)


if __name__ == "__main__":
    unittest.main()