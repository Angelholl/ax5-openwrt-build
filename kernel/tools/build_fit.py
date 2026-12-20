"""AX5 v20 确定性 FIT（Flattened Image Tree）重建工具（v20 计划任务 4 / T4）。

用内核 Image blob 与 DTB blob 重建 FIT 镜像，输出与归档原厂 FIT
（kernel-mtd22.bin 前 3926612 字节）逐字节一致。只许标准库
（struct / hashlib / zlib / argparse）；FDT 二进制序列化用 struct.pack
手工打 token，不调用 dtc、mkimage 或任何外部程序；无网络；除 --out
指定的文件外不写任何东西。

冻结布局 / 默认值 = 2026-12-19 对原厂 FIT 的实测值（见 docs/plans/ 下的 v20
计划"任务 4 冻结布局"节）。

收益内核扩展（revenue-kernel-plan.md §5.1 / R3.1，owner 2026-12-20 放行）：
- --compression {gzip,lzma,none} → kernel@1 compression 属性值；默认 gzip =
  与归档原厂 FIT 逐字节兼容（4.4 回填测试即回归证）。lzma = LZMA_Alone blob
  （编码口径钉死在 CI 侧 xz --format=lzma -c preset 6，本工具只打包不压缩）；
  none = zImage(XZ) 备选路线（data = zImage 原样，预登记，复议后启用）。
- --fix-lzma-header IN --uncompressed-size N --out OUT → 把 IN 的 LZMA_Alone
  头部 uncompressed size 字段（第 6–13 字节，1-based；0-based 5..12，u64 LE）
  改写为 N：8 字节合法赋值、流本体不变，消除 unknown-size（0xFF..FF）路径在
  QCA 定制 U-Boot 上的不确定性。
"""
import argparse
import hashlib
import struct
import sys
import zlib

# --- FDT token 常量（全部大端 u32） ---
FDT_BEGIN_NODE = 1
FDT_END_NODE = 2
FDT_PROP = 3
FDT_END = 9
FDT_MAGIC = 0xd00dfeed

# --- 冻结默认值（2026-12-19 归档实测） ---
DEFAULT_TIMESTAMP = 1712832132
DEFAULT_TOTAL_SIZE = 3926612
DEFAULT_LOAD = 0x41008000
DEFAULT_ENTRY = 0x41008000
DEFAULT_CONFIG_NAME = "config@cp03-c1"
DEFAULT_DESCRIPTION_FIT = "ARM OpenWrt FIT (Flattened Image Tree)"
DEFAULT_DESCRIPTION_KERNEL = "ARM OpenWrt Linux-5.4.213"
DEFAULT_DESCRIPTION_FDT = "ARM OpenWrt redmi_ax5 device tree blob"
DEFAULT_DESCRIPTION_CONFIG = "OpenWrt"

U32_MAX = 0xFFFFFFFF

# --- 冻结字符串表：108 字节，与归档实测逐字一致。
# nameoff 按这张表里的偏移取（不是按首次出现顺序分配）。 ---
STRING_TABLE = (
    b"description\0"       #   0
    b"#address-cells\0"    #  12
    b"data\0"              #  27
    b"type\0"              #  32
    b"arch\0"              #  37
    b"os\0"                #  42
    b"compression\0"       #  45
    b"load\0"              #  57
    b"entry\0"             #  62
    b"algo\0"              #  68
    b"default\0"           #  73
    b"kernel\0"            #  81
    b"fdt\0"               #  88
    b"timestamp\0"         #  92
    b"value\0"             # 102 -> 表总长 108
)


def _build_name_offsets(table):
    offsets = {}
    off = 0
    while off < len(table):
        end = table.index(b"\0", off)
        offsets[table[off:end].decode("ascii")] = off
        off = end + 1
    return offsets


NAMEOFF = _build_name_offsets(STRING_TABLE)

# CRC-32 哈希字节序：大端（big-endian）。
# 依据：只读复核脚本 fit_parse.py（ax5-tools/probe/kernel-rebuild-ref/scripts/
# fit_parse.py）的复算口径 `stored = struct.unpack('>I', v)[0] if len(v) == 4`；
# 并对归档原厂 FIT 实测复核：/images/kernel@1/hash@1 存值 0f0d1aba 等于
# zlib.crc32(kernel_blob) 按大端打包，/images/fdt@1/hash@1 存值 572f2c67 同理。


def _node_token(name):
    """FDT_BEGIN_NODE + NUL 结尾节点名，补 0 到 4 字节对齐。"""
    payload = name.encode("utf-8") + b"\0"
    payload += b"\0" * (-len(payload) % 4)
    return struct.pack(">I", FDT_BEGIN_NODE) + payload


def _end_node_token():
    return struct.pack(">I", FDT_END_NODE)


def _prop(name, value):
    """FDT_PROP token + 8 字节头（len、nameoff，均大端 u32）+ 值，值后补 0 到
    4 字节对齐才到下一个 token。"""
    out = struct.pack(">III", FDT_PROP, len(value), NAMEOFF[name]) + value
    out += b"\0" * (-len(value) % 4)
    return out


def _prop_str(name, text):
    return _prop(name, text.encode("utf-8") + b"\0")


def _prop_cell(name, value):
    if not 0 <= value <= U32_MAX:
        raise ValueError("cell property %r out of u32 range: %d" % (name, value))
    return _prop(name, struct.pack(">I", value))


def build_fit(kernel_blob: bytes, dtb_blob: bytes, *, timestamp: int,
              total_size: int, load: int, entry: int, config_name: str,
              description_fit: str, description_kernel: str,
              description_fdt: str, description_config: str,
              compression: str = "gzip") -> bytes:
    """重建 FIT 镜像，返回字节流（长度 == total_size）。

    compression = kernel@1 compression 属性值（gzip/lzma/none；默认 gzip = 原厂兼容）。
    参数越界（timestamp/load/entry 不在 0..2^32-1、total_size 为负、compression
    不在口径内）或内容长度超过 total_size 时抛 ValueError。
    """
    if compression not in ("gzip", "lzma", "none"):
        raise ValueError("compression must be one of gzip/lzma/none, got %r"
                         % (compression,))
    if not 0 <= timestamp <= U32_MAX:
        raise ValueError("timestamp out of 0..2^32-1: %d" % timestamp)
    if total_size < 0:
        raise ValueError("total_size must be >= 0, got %d" % total_size)
    if len(kernel_blob) > total_size:
        raise ValueError("kernel blob length %d exceeds total_size %d"
                         % (len(kernel_blob), total_size))
    if len(dtb_blob) > total_size:
        raise ValueError("dtb blob length %d exceeds total_size %d"
                         % (len(dtb_blob), total_size))

    s = b""
    # 根节点 /（属性序逐字实测：timestamp、description、#address-cells）
    s += _node_token("")
    s += _prop_cell("timestamp", timestamp)
    s += _prop_str("description", description_fit)
    s += _prop_cell("#address-cells", 1)
    # images 节点
    s += _node_token("images")
    # images/kernel@1（data 紧跟 description 排在第二位）
    s += _node_token("kernel@1")
    s += _prop_str("description", description_kernel)
    s += _prop("data", kernel_blob)
    s += _prop_str("type", "kernel")
    s += _prop_str("arch", "arm")
    s += _prop_str("os", "linux")
    s += _prop_str("compression", compression)
    s += _prop_cell("load", load)
    s += _prop_cell("entry", entry)
    # hash 子节点在标量属性之后
    s += _node_token("hash@1")
    s += _prop("value", struct.pack(">I", zlib.crc32(kernel_blob) & U32_MAX))
    s += _prop_str("algo", "crc32")
    s += _end_node_token()
    s += _node_token("hash@2")
    s += _prop("value", hashlib.sha1(kernel_blob).digest())
    s += _prop_str("algo", "sha1")
    s += _end_node_token()
    s += _end_node_token()  # end kernel@1
    # images/fdt@1
    s += _node_token("fdt@1")
    s += _prop_str("description", description_fdt)
    s += _prop("data", dtb_blob)
    s += _prop_str("type", "flat_dt")
    s += _prop_str("arch", "arm")
    s += _prop_str("compression", "none")
    s += _node_token("hash@1")
    s += _prop("value", struct.pack(">I", zlib.crc32(dtb_blob) & U32_MAX))
    s += _prop_str("algo", "crc32")
    s += _end_node_token()
    s += _node_token("hash@2")
    s += _prop("value", hashlib.sha1(dtb_blob).digest())
    s += _prop_str("algo", "sha1")
    s += _end_node_token()
    s += _end_node_token()  # end fdt@1
    s += _end_node_token()  # end images
    # configurations 节点
    s += _node_token("configurations")
    s += _prop_str("default", config_name)
    s += _node_token(config_name)
    s += _prop_str("description", description_config)
    s += _prop_str("kernel", "kernel@1")
    s += _prop_str("fdt", "fdt@1")
    s += _end_node_token()
    s += _end_node_token()
    s += _end_node_token()  # end root
    s += struct.pack(">I", FDT_END)

    size_dt_struct = len(s)
    size_dt_strings = len(STRING_TABLE)
    # 头 40 字节（全部大端 u32）：magic、totalsize、off_dt_struct=56、
    # off_dt_strings、off_mem_rsvmap=40、version=17、last_comp_version=16、
    # boot_cpuid_phys=0、size_dt_strings、size_dt_struct。
    header = struct.pack(
        ">10I",
        FDT_MAGIC,
        total_size,
        56,
        56 + size_dt_struct,
        40,
        17,
        16,
        0,
        size_dt_strings,
        size_dt_struct,
    )
    # 物理排布：头(40B) + 保留映射表 16x0x00（@40，一条全零终止项）
    #          + 结构块(@56) + 字符串表（紧接结构块末尾）
    #          + 尾部 0x00 填充到 total_size。
    image = header + b"\0" * 16 + s + STRING_TABLE
    if len(image) > total_size:
        raise ValueError("serialized FIT length %d exceeds total_size %d"
                         % (len(image), total_size))
    return image.ljust(total_size, b"\0")


def fix_lzma_header(data: bytes, uncompressed_size: int) -> bytes:
    """改写 LZMA_Alone 头部 uncompressed size 字段（计划 §5.1 口径钉死）。

    头部布局：byte 0 = properties，bytes 1–4 = dict size（u32 LE），
    bytes 5–12 = uncompressed size（u64 LE）——即「头部第 6–13 字节」（1-based）。
    8 字节合法赋值、流本体不变；U-Boot LzmaDecode 只读该 size 定长解码，
    消除 unknown-size 路径（0xFF..FF）在 QCA 定制 U-Boot 上的不确定性。
    """
    if len(data) < 13:
        raise ValueError("LZMA_Alone input shorter than 13-byte header: %d"
                         % len(data))
    if not 0 <= uncompressed_size <= 0xFFFFFFFFFFFFFFFF:
        raise ValueError("uncompressed_size out of u64 range: %d"
                         % uncompressed_size)
    return data[:5] + struct.pack("<Q", uncompressed_size) + data[13:]


class _FitArgumentParser(argparse.ArgumentParser):
    """参数错误统一走 FIT_BAD 通道：stderr 一行、退出码 2、不抛 traceback。"""

    def error(self, message):
        sys.stderr.write("FIT_BAD %s\n" % message)
        sys.exit(2)


def main(argv=None) -> int:
    parser = _FitArgumentParser(
        prog="build_fit.py",
        description="Rebuild an AX5 FIT image from a kernel blob and a DTB "
                    "(deterministic, stdlib only).",
    )
    parser.add_argument("--kernel-blob",
                        help="path of the kernel blob (required in FIT mode)")
    parser.add_argument("--dtb",
                        help="path of the DTB blob (required in FIT mode)")
    parser.add_argument("--out", help="output file path (required)")
    parser.add_argument("--compression", choices=("gzip", "lzma", "none"),
                        default="gzip",
                        help="kernel@1 compression property (default: gzip, "
                             "byte-compatible with the archived production FIT)")
    parser.add_argument("--fix-lzma-header", metavar="IN.lzma",
                        help="mode: rewrite the LZMA_Alone header size field "
                             "of IN (requires --uncompressed-size and --out; "
                             "writes nothing else)")
    parser.add_argument("--uncompressed-size", type=int,
                        help="actual uncompressed Image length in bytes "
                             "(required with --fix-lzma-header)")
    parser.add_argument("--timestamp", type=lambda s: int(s, 0),
                        default=DEFAULT_TIMESTAMP,
                        help="FIT timestamp, hex or decimal (default: %d)"
                             % DEFAULT_TIMESTAMP)
    parser.add_argument("--total-size", type=lambda s: int(s, 0),
                        default=DEFAULT_TOTAL_SIZE,
                        help="total FIT size in bytes (default: %d)"
                             % DEFAULT_TOTAL_SIZE)
    parser.add_argument("--load", type=lambda s: int(s, 0),
                        default=DEFAULT_LOAD,
                        help="kernel load address (default: 0x%x)" % DEFAULT_LOAD)
    parser.add_argument("--entry", type=lambda s: int(s, 0),
                        default=DEFAULT_ENTRY,
                        help="kernel entry address (default: 0x%x)" % DEFAULT_ENTRY)
    parser.add_argument("--config-name", default=DEFAULT_CONFIG_NAME,
                        help="config node name (default: %s)" % DEFAULT_CONFIG_NAME)
    parser.add_argument("--description-fit", default=DEFAULT_DESCRIPTION_FIT,
                        help="FIT description (default: %s)" % DEFAULT_DESCRIPTION_FIT)
    parser.add_argument("--description-kernel", default=DEFAULT_DESCRIPTION_KERNEL,
                        help="kernel image description (default: %s)"
                             % DEFAULT_DESCRIPTION_KERNEL)
    parser.add_argument("--description-fdt", default=DEFAULT_DESCRIPTION_FDT,
                        help="fdt image description (default: %s)"
                             % DEFAULT_DESCRIPTION_FDT)
    parser.add_argument("--description-config", default=DEFAULT_DESCRIPTION_CONFIG,
                        help="config description (default: %s)"
                             % DEFAULT_DESCRIPTION_CONFIG)
    args = parser.parse_args(argv)

    def bad(reason):
        sys.stderr.write("FIT_BAD %s\n" % reason)
        return 2

    if args.fix_lzma_header is not None:
        # --fix-lzma-header 模式：只改写 LZMA_Alone 头部 size 字段，不触碰 FIT 打包
        if args.uncompressed_size is None:
            return bad("--uncompressed-size is required with --fix-lzma-header")
        if not args.out:
            return bad("--out is required with --fix-lzma-header")
        try:
            with open(args.fix_lzma_header, "rb") as fh:
                lzma_data = fh.read()
        except OSError as exc:
            return bad("cannot read %r: %s" % (args.fix_lzma_header, exc))
        try:
            fixed = fix_lzma_header(lzma_data, args.uncompressed_size)
        except ValueError as exc:
            return bad(str(exc))
        try:
            with open(args.out, "wb") as fh:
                fh.write(fixed)
        except OSError as exc:
            return bad("cannot write output %r: %s" % (args.out, exc))
        sys.stdout.write("LZMA_HDR_FIXED bytes=%d size_field=%d sha256=%s\n"
                         % (len(fixed), args.uncompressed_size,
                            hashlib.sha256(fixed).hexdigest()))
        return 0

    missing = [flag for flag, value in (
        ("--kernel-blob", args.kernel_blob),
        ("--dtb", args.dtb),
        ("--out", args.out)) if not value]
    if missing:
        return bad("the following arguments are required: %s"
                   % ", ".join(missing))

    try:
        with open(args.kernel_blob, "rb") as fh:
            kernel_blob = fh.read()
    except OSError as exc:
        return bad("cannot read kernel blob %r: %s" % (args.kernel_blob, exc))
    try:
        with open(args.dtb, "rb") as fh:
            dtb_blob = fh.read()
    except OSError as exc:
        return bad("cannot read dtb %r: %s" % (args.dtb, exc))

    try:
        image = build_fit(
            kernel_blob,
            dtb_blob,
            timestamp=args.timestamp,
            total_size=args.total_size,
            load=args.load,
            entry=args.entry,
            config_name=args.config_name,
            description_fit=args.description_fit,
            description_kernel=args.description_kernel,
            description_fdt=args.description_fdt,
            description_config=args.description_config,
            compression=args.compression,
        )
    except (ValueError, struct.error) as exc:
        return bad(str(exc))

    try:
        with open(args.out, "wb") as fh:
            fh.write(image)
    except OSError as exc:
        return bad("cannot write output %r: %s" % (args.out, exc))

    sys.stdout.write("FIT_OK bytes=%d sha256=%s\n"
                     % (len(image), hashlib.sha256(image).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
