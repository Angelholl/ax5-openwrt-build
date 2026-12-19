# V20 QSDK 内核零增量复刻（双树）实现计划

**目标：** 在 GitHub Actions 上用两棵候选源码树（树 A=xmb505/ax5-32bit-wrt、树 B=CodeLinaro-mirror qsdk 内核）分别以归档的生产 config 交叉编译 Linux 5.4.213 ARM32 内核（原样、零增量、不加任何收益项），产出可比对的构建产物；PC 端比对工具按**预登记的 G0 阈值档**输出保真判定数据。**本计划到"G0 保真数据报告"为止**；收益内核、FIT 上机、mtd20 测试属于后续计划。
**验收线：** 两 job 各产出 artifact（Image/vmlinux.gz/最终 .config/System.map/Module.symvers/全部 .ko/summary/构建日志）且门禁 G1–G6 全绿；PC 端对两树各出一份 Markdown+JSON 比对报告并对照预登记阈值档给出分项布尔判定，结论落 `docs/kernel-replication-v20-<tree>.md`。
**规格：** `G:\dev\ax5-tools\docs\decision-log.md` 的 DEC-20261219-06（含补记）与 DEC-20261219-07（owner 拍板：构建环境=GitHub Actions；两树并行复刻；U-Boot 不动；测试载体=mtd20 但上机不在本计划）。
**配套纪律：** [2026-12-15-v17-提效提准计划.md](2026-12-15-v17-提效提准计划.md) 全局铁律与门禁写法、[preflight-checklist.md](../preflight-checklist.md) §0 盯 run、[坑位百科](../坑位百科.md) 第六章、同机型配方实证 `G:\zcode\.zcode\workspace\draft-addee9fb-4b94-4a05-ac84-78bcf652e65f\dl\rmoyulong-qsdk-ax5\docs_troubleshooting.md` §28/§30/§36/§37。

## 架构

```
CI 仓库（Angelholl/ax5-openwrt-build，公开仓，main）
kernel/phase0/kernel-config.txt     ← 归档 config 逐字节入库（唯一配置源）
kernel/tools/compare_build.py       ← PC 端比对工具（T3，含 G0 阈值档分项判定）
kernel/tools/build_fit.py           ← FIT 重建工具（T4，PC 端验证）
kernel/tools/test_compare_build.py / test_build_fit.py
.github/workflows/kernel-replicate.yml   ← 双 job 并行（T2）
  job tree-a: checkout → 自检 → apt → 树 A clone 钉点 → version.date/version 钉点 → 种子 .config
              → make download → make tools/install → make toolchain/install
              → 权威直接注入（qca/src/linux-5.4 + 归档 config + olddefconfig）
              → make Image modules → 收集 out/tree-a/（含模块同口径归一化） → 门禁 G1–G6
              → 上传 v20-tree-a-<run_id>-<run_attempt>
  job tree-b: checkout → 自检 → apt → 树 A clone 钉点（工具链源）→ version.date/version 钉点 → 种子 .config
              → make download → make tools/install → make toolchain/install
              → 树 B clone 钉点（rm .git + touch .scmversion）→ 权威直接注入（归档 config + olddefconfig）
              → make Image modules → 收集 out/tree-b/（含模块同口径归一化） → 门禁 G1–G6
              → 上传 v20-tree-b-<run_id>-<run_attempt>
PC（owner 机，Python 3.13 + pyelftools 0.33，读归档件一律 python -I）
gh run download ×2 → python -I compare_build.py ×2 → 报告 md+json + 阈值档分项判定 → 结论落 CI 仓 docs/
```

**双 job 并行（决策）：** 两 job 互不依赖（无 `needs`），各自独立完成"工具链自建 + 单树内核构建 + 门禁 + 上传"。job B 也克隆树 A——工具链配方只存在于树 A，job B 用自己的树 A 克隆件跑 `tools/install` + `toolchain/install`，与 job A 无共享状态。理由：(a) 失败域彻底隔离——单树失败只红自己的 job，另一树数据照常产出（单 job 顺序方案里树 A 红会拦住树 B，且 `if: always()` 只救得了日志救不了未执行的构建步）；(b) 并行墙钟 ~60–95 分钟，与串行相当（gcc 双建发生在并行窗口内）；(c) 公开仓 Actions 免费额度内无额外成本。不再采用"单 job + 工具链就地复用"：该方案的三条旧理由（staging stamp 一致性 / 工具链 artifact 往返 / 盯 run 对象唯一）在权威直接注入路线下要么不成立、要么让位于失败域隔离。

**配置注入点（决策）：两树同构的"权威直接注入"。** 工具链就绪后，对内核源码树根（树 A=`openwrt-a/qca/src/linux-5.4`，树 B=`linux-b`）执行：`touch .scmversion`（5.4 setlocalversion 短路开关，与参考树 `target_linux_ipq60xx_Makefile` L24 行为一致）→ 归档 config 逐字节覆写为内核 `.config` → 用内核自己的 make（带 ARCH/CROSS_COMPILE/CC 与 flags 表）跑 `olddefconfig` → `Image modules`。**不经过 OpenWrt glue 的内核配置管线**（不跑 `make target/linux/compile`，不建 `env/kernel-config`）。依据（评议 HR1）：`make defconfig` 会把 `config/Config-kernel.in` 里默认 y 的 `CONFIG_KERNEL_*` 写入顶层 .config，`include/kernel-defaults.mk:93–95` 将其去前缀后**追加在 `.config.target` 之后、后行覆盖**——归档 config 中 `SWAP/KALLSYMS/ELF_CORE/CRASH_DUMP/KEXEC/STRICT_KERNEL_RWX/STRICT_MODULE_RWX/SKB_RECYCLER/I2C_COMPAT/DEBUG_INFO_REDUCED/DEBUG_BUGVERBOSE/DEBUG_OBJECTS=n` 会被全部翻成 y，`CGROUPS/MEMCG/MEMCG_KMEM=y` 会被压成 n，即任何走 glue 配置管线的方案都注入失真。两树落定结果与归档 config 的漂移（未知/值差符号数）就是 G0 要测的量，不做人工修正。

**双 job 依赖链依据（评议核实）：** `include/toplevel.mk` 的 `%::` 模式规则只跑 `prereq` 后即转交子 Makefile，`target/linux/compile` 在顶层无 tools/toolchain 前置；`toolchain/install: compile`，compile 依赖 `tools/stamp-compile`——因此工具链必须显式 `make tools/install` + `make toolchain/install` 分两步构建，并拆步归因失败（TC_TOOLS_BAD / TC_BAD）。

**可复现性钉点（两 job 相同，硬编码进工作流）：**
`SOURCE_DATE_EPOCH=1712832132`；`KBUILD_BUILD_USER=mosheng`；`KBUILD_BUILD_HOST=mosheng`；`KBUILD_BUILD_VERSION=0`；`KBUILD_BUILD_TIMESTAMP="Thu Apr 11 10:42:12 2024"`（= perl `gmtime(1712832132)` 格式，与归档 banner 逐字一致；**不能**让内核自己从 SOURCE_DATE_EPOCH 转换——GNU date 会带 "UTC" 后缀产生字节差）。另写 `<树A克隆>/version.date` 内容 `1712832132`：`include/toplevel.mk:17–20` 会用 `scripts/get_source_date_epoch.sh` 重算并 **export SOURCE_DATE_EPOCH**（无 `version.date` 时回退 git 提交时间——depth 1 克隆提交时间不等于原厂值），该脚本的 `try_version()` **优先读 `version.date`**（脚本原文已实证），glue 内部（工具链等）拿到的 SOURCE_DATE_EPOCH 也被钉死；手工内核 make 发生在 make 之外，shell export 直接生效。同理另写 `<树A克隆>/version` 内容 `r0-76823685b`：`include/toplevel.mk:18` 经 `scripts/getver.sh` 求 REVISION，该脚本 `try_version()` **优先读 `version` 文件**（原文已实证）；不钉时 depth-1 克隆无法复算 REBOOT 提交计数（`git rev-list ${REBOOT}..HEAD` 报错、`wc -l` 记 0），REVISION 退化为 `r0-<HEAD 短哈希>`，不等于原厂 `r0-76823685b`，经 `--with-pkgversion` 进入 banner 第③段。写入为无条件覆写（树 A 钉点 fa6134e5 树顶无 `version` 文件，2026-12-19 经 GitHub contents API 核实；覆写只防树内带提交态文件时取到旧值，理由同 A8 对顶层 `.config` 的覆写）。`KERNELRELEASE=5.4.213` 显式传参：依据更正——`include/kernel.mk:121–124` 仅在**非**外部内核树分支才强加 KERNELRELEASE，外部树（本计划形态）glue 不传；本计划两树显式传它是为防 setlocalversion 追加 `-g<sha>`/`+` 后缀（树 B 另加 `rm -rf .git` 双保险，退化为与解包 tarball 等价的纯源码目录）。

**KERNEL_MAKE_FLAGS 复刻表（两树 `olddefconfig` 与 `Image modules` 共用；依据参考树 include_kernel.mk L104–122 与 rules.mk L246–247）：**

| make 变量 | 值 | 说明 |
|---|---|---|
| ARCH | arm | ipq60xx_32 子目标（`target_linux_ipq60xx_ipq60xx_32_target.mk` L2） |
| CROSS_COMPILE | `<TC_BIN>/arm-openwrt-linux-muslgnueabi-` | musl 前缀实证自归档 config 头部编译器行；不给它则编译器探测符号按 host gcc 落定（rmoyulong §37） |
| CC | `<TC_BIN>/arm-openwrt-linux-muslgnueabi-gcc` | 显式给 CC，olddefconfig 的探测与编译同用交叉 gcc |
| KBUILD_BUILD_USER / HOST | mosheng / mosheng | 显式传参，不依赖 .config 符号 |
| KBUILD_BUILD_VERSION | 0 | → banner `#0` |
| KBUILD_BUILD_TIMESTAMP | `Thu Apr 11 10:42:12 2024` | 见钉点 |
| KERNELRELEASE | 5.4.213 | 见钉点（依据已更正：外部树 glue 本不传，此处为防后缀的主动选择） |
| KBUILD_HAVE_NLS | no | |
| CONFIG_SHELL | /bin/bash | |
| HOSTCFLAGS | `-O2 -I<WS>/openwrt-a/staging_dir/host/include -Wall -Wmissing-prototypes -Wstrict-prototypes`（树 B 无 staging include 时用 `-O2 -Wall -Wmissing-prototypes -Wstrict-prototypes`） | 只影响 host 工具，不影响内核字节 |
| HOST_LOADLIBES | `-L<WS>/openwrt-a/staging_dir/host/lib`（树 B 略） | 同上 |
| cmd_syscalls | （空值） | |
| 环境变量 | `SOURCE_DATE_EPOCH=1712832132` | 钉 __DATE__/__TIME__ 类宏 |

## 全局约束（铁律，违反即停）

1. 单变量：本计划**只新增文件**——不改 `build.yml`、`build-mainline.yml`、`seed-config`、`diy-part1.sh`；构建过程中**不改两棵候选树的任何源文件**。运行时输入位（对树文件的覆写/新增不算"改源码"，全部在此记账）：内核 `.config`、`.scmversion`、树 A 顶层 `.config`、`version.date`、`version`、归一化 scratch 目录 `rstrip-tree-<a|b>-<ks|noks>/`（工作区根，artifact 之外，不上传）、`env/`、`tmp/`；树 B 的 `rm -rf .git` 亦属可复现性操作在此记账。
2. 禁假绿三件套：关键步骤禁 `continue-on-error`、禁 `|| true` 吞错；每步 `run` 块以 `set -euo pipefail` 开头；取管道 rc 用变量或避免 `grep -q`/`grep -m1`/`head` 挂在管道尾（SIGPIPE+pipefail 误杀，rmoyulong §30）；日志收集步用 `if: always()` 不算吞错。
3. CI 仓库入仓的二进制**仅限 v20 重建产物**（owner 2026-12-19 新规「固件允许保留在公开仓留痕」，范围 = 仅 v20 产物）：每树产物 11 文件中，预计超过 GitHub 单文件 100MB 限制的 `vmlinux.gz` 与 `modules.tar.gz` 只入 sha256（已在 `summary.txt`）、文件留 PC；其余 9 件随 5.10 提交到 `artifacts/v20/<run_id>/tree-<a|b>/`，单文件 ≥50MB（GitHub 告警线）的不入仓、改记 sha256。原厂件、历次固件镜像仍全留 PC；含凭据的敏感件（如 `mtd20-full.bin`）永不入仓。归档目录 `G:\dev\ax5-tools\phase0-extract-20261219\` 只读，绝不写入。
4. v20 锚 commit message；提交 = Conventional 前缀 + 中文描述 + 正文 `verify:` 与 `Refs: D-…`（CI 仓 docs/decision-log.md 编号惯例 `D-YYYYMMDD-NN`）。push 前走五步（secret 扫描→提交→三查→push 前远程核对→push 后 ls-remote），**push 须 owner 明示**。
5. 盯 run 纪律（preflight §0）：点火后第一动作核实 run 实时状态；排队 >10min 查 `gh run view <id> --json jobs`，jobs 空=僵尸 run，取消重派；预计完成点 ±5min 必检；出结果先验 artifact 实体再谈结论。
6. 两连败即停：同一失败签名连续两跑红即停火尸检，尸检结论入 decision-log 后才允许第三跑；双 job 拓扑下"一树红一树绿"不算连败，红树尸检、绿树数据照收。
7. 门禁红=job 红：任何门禁判据不满足即非零退出，禁止降级为告警后继续。
8. 步骤粒度适配：writing-plans 的 2–5 分钟粒度针对人的操作步；CI 机器步骤（克隆/编译）以"一个动作 + 一个可核对判据"为粒度，预期时长单独标注供盯 run 换算。
9. **工作流各 `run:` 步为独立 shell，变量不跨步存活**：公共序言（P-A / P-B，见 T2 开头）在每个用到它的步骤 run 块开头原样展开。

## 任务 1（T1）：归档 config 入库

**文件：** 新增 `kernel/phase0/kernel-config.txt`；操作类型=新增（由归档件逐字节拷贝，不手写）。依赖：无。

**步骤：**

- [ ] **1.1 拷贝归档 config**：`mkdir -p kernel/phase0`，`cp 'G:\dev\ax5-tools\phase0-extract-20261219\kernel-config\kernel-config.txt' kernel/phase0/kernel-config.txt`。核对：`ls -l` 显示 121,955 字节。
- [ ] **1.2 逐字节断言**：`md5sum kernel/phase0/kernel-config.txt` = `37109a0fd17168b53157baf1bf74c5cc`；`wc -l` = 4730；`wc -c` = 121955。任一不符即删文件重拷，三次不符即停（归档件损坏，上报 owner）。核对：三条数值全等。
- [ ] **1.3 头部抽查**：`head -7 kernel/phase0/kernel-config.txt` 第 3 行含 `# Linux/arm 5.4.213 Kernel Configuration`；第 7 行编译器行含 `arm-openwrt-linux-muslgnueabi-gcc (OpenWrt GCC 7.5.0 r0-76823685b) 7.5.0`（第 5 行为空行；勘正：初稿误写第 5 行，code-review 规格轴报告、主审核实。此行是工具链前缀/版本与 G0 banner 白名单的规格出处）。核对：两行文本在案。

**测试证明：** T2 的门禁 G6（`CONFIG_GCC_VERSION=70500` 锚）与 T3 的 config 比对都以本文件为基准；1.2 的 md5 是唯一入库判据。

## 任务 2（T2）：CI 工作流 kernel-replicate.yml

**文件：** 新增 `.github/workflows/kernel-replicate.yml`；操作类型=新增（单变量：不触既有两工作流）。依赖：T1。

**工作流骨架：** `name: Kernel Replicate v20 (QSDK 5.4.213 dual-tree)`；触发仅 `workflow_dispatch`（不加 push 触发器——点火走 T5 显式 dispatch，避免 docs 提交误触发构建，与 build-mainline.yml 现行约定一致）；workflow 级 `permissions: contents: read`；两个 job `tree-a`、`tree-b` 均为 `runs-on: ubuntu-22.04`、`timeout-minutes: 240`，互不依赖（无 `needs`）；无 secrets；不设 inputs。上传用 `actions/upload-artifact@v4`，`retention-days: 30`，`if: always()`，name 含 run_id **与 run_attempt**：`v20-tree-a-${{ github.run_id }}-${{ github.run_attempt }}` / `v20-tree-b-…`（防重跑同名冲突）。第三方 action 用法沿用仓库现行写法（`actions/checkout@v4`、`actions/upload-artifact@v4`、`jlumbroso/free-disk-space@main`）——理由：与仓内现行两工作流完全一致（单仓库一致性优先），公开仓、job 无 secrets、权限面仅 `contents: read`；钉 SHA 列为后续加固项（开放项 6），不阻塞本计划。

**重建产物目录布局（T2 产出 = T3 输入契约 = T5 下载对账清单，两 job 同构，共 11 文件）：**

```
out/tree-<a|b>/
  Image            # 内核 arch/arm/boot/Image（裸 ARM，7,935,488B 量级）
  vmlinux.gz       # vmlinux 的 gzip -n 压缩件（summary 记原字节数与解压后 sha256）
  config-final.txt # 内核构建收尾的最终 .config
  System.map
  Module.symvers
  modules.tar.gz   # 内核树内全部 .ko（树内相对路径，原样留证）
  modules-rstrip.tar.gz      # 同口径归一化主变体：树 A scripts/strip-kmod.sh + KEEP_SYMBOLS=1（模块比对基准）
  modules-rstrip-noks.tar.gz # 同口径归一化副变体：不带 KEEP_SYMBOLS（只作对照）
  ko-list.txt      # ./.ko 相对路径清单，LC_ALL=C 排序
  summary.txt      # 元数据（格式见 A14/B15）
  build-log.tar.gz # 各步 tee 的完整构建日志 gzip
```

**公共序言（P-A 用于 job tree-a 的 A12 及之后各步；P-B 用于 job tree-b 的 B13 及之后各步；各步 run 块先 `set -euo pipefail` 再原样展开；KD 一律直取实体路径并用 Makefile SUBLEVEL 断言——评议核实外部内核树经 glue 时 LINUX_DIR 是软链，`find -type d` 不匹配软链；TC 用 `-type d` 同样天然排除软链）：**

```bash
# P-A（job tree-a：内核源码实体 = 外部内核树本身）
KD="$PWD/openwrt-a/qca/src/linux-5.4"
[ -f "$KD/Makefile" ] || { echo KD_BAD; exit 1; }
grep -q '^SUBLEVEL = 213' "$KD/Makefile" || { echo KD_BAD; exit 1; }
TC=$(find openwrt-a/staging_dir -maxdepth 1 -type d -name 'toolchain-*')
[ "$(find openwrt-a/staging_dir -maxdepth 1 -type d -name 'toolchain-*' | wc -l)" = "1" ] || { echo TC_BAD; exit 1; }
case "$TC" in *gcc-7.5.0_musl*) ;; *) echo TC_BAD; exit 1;; esac
TC_BIN="$TC/bin"; CROSS="$PWD/$TC_BIN/arm-openwrt-linux-muslgnueabi-"
export SOURCE_DATE_EPOCH=1712832132
GCC_ALL=$("$TC_BIN/arm-openwrt-linux-muslgnueabi-gcc" --version); GCC_LINE=${GCC_ALL%%$'\n'*}
case "$GCC_LINE" in arm-openwrt-linux-muslgnueabi-gcc\ *) ;; *) echo TC_BAD; exit 1;; esac
case "$GCC_LINE" in *"OpenWrt GCC 7.5.0 r0-76823685b"*) ;; *) echo REV_BAD; exit 1;; esac
KV=$(make -C "$KD" -s ARCH=arm CROSS_COMPILE="$CROSS" kernelversion)
# P-B（job tree-b）
KD="$PWD/linux-b"
[ -f "$KD/Makefile" ] || { echo KD_BAD; exit 1; }
grep -q '^SUBLEVEL = 213' "$KD/Makefile" || { echo KD_BAD; exit 1; }
TC=$(find openwrt-a/staging_dir -maxdepth 1 -type d -name 'toolchain-*')
[ "$(find openwrt-a/staging_dir -maxdepth 1 -type d -name 'toolchain-*' | wc -l)" = "1" ] || { echo TC_BAD; exit 1; }
case "$TC" in *gcc-7.5.0_musl*) ;; *) echo TC_BAD; exit 1;; esac
TC_BIN="$TC/bin"; CROSS="$PWD/$TC_BIN/arm-openwrt-linux-muslgnueabi-"
export SOURCE_DATE_EPOCH=1712832132
GCC_ALL=$("$TC_BIN/arm-openwrt-linux-muslgnueabi-gcc" --version); GCC_LINE=${GCC_ALL%%$'\n'*}
case "$GCC_LINE" in arm-openwrt-linux-muslgnueabi-gcc\ *) ;; *) echo TC_BAD; exit 1;; esac
case "$GCC_LINE" in *"OpenWrt GCC 7.5.0 r0-76823685b"*) ;; *) echo REV_BAD; exit 1;; esac
KV=$(make -C "$KD" -s ARCH=arm CROSS_COMPILE="$CROSS" kernelversion)
```

`TC_BAD` 的 `*gcc-7.5.0_musl*` 锁死 gcc 版本与 libc（目录名形如 `toolchain-arm_cortex-a7_gcc-7.5.0_musl_eabi`）；gcc 版本串断言锁前缀与 `OpenWrt GCC 7.5.0 r0-76823685b`（REVISION 段须等于原厂值——由 A7/B7 写入的 `version` 文件钉住，不等即 REV_BAD）。

### job tree-a 步骤

- [ ] **A1 Checkout**：`actions/checkout@v4`。核对：步骤绿。
- [ ] **A2 腾盘**（预期 ~2 分钟）：`jlumbroso/free-disk-space@main`，参数与 build-mainline.yml L15–24 完全一致（tool-cache: false；android/dotnet/haskell/large-packages/docker-images/swap-storage: true）。核对：步骤绿。
- [ ] **A3 静态自检**（步骤 name 含标记 `STATIC-SELF-CHECK-MARKER`）：
  ```bash
  # 模式与报错文案都不得出现连续字面量（否则被本自检命中必红）：
  if grep -nE 'continue-on''-error' .github/workflows/kernel-replicate.yml | grep -vF STATIC-SELF-CHECK-MARKER; then
    echo 'SELF_CHECK_BAD: forbidden key present'; exit 1
  fi
  ```
  核对：步骤绿（无输出即通过）。YAML 解析检查放在 A4 末尾（显式安装 `python3-yaml` 后执行，不依赖 runner 镜像预装假设）。
- [ ] **A4 宿主依赖**（预期 ~2 分钟）：
  ```bash
  sudo apt-get update
  DEBIAN_FRONTEND=noninteractive sudo apt-get -y install build-essential perl python3 python3-distutils \
    flex bison bc gawk gettext git rsync unzip zlib1g-dev libncurses5-dev libssl-dev libelf-dev \
    libxml-parser-perl sharutils subversion ocaml-nox libfdt-dev device-tree-compiler u-boot-tools \
    pkg-config curl wget file kmod python3-yaml
  python3 -c "import yaml; yaml.safe_load(open('.github/workflows/kernel-replicate.yml'))"
  ```
  依据 rmoyulong README 同机型实证清单 + `bc`（内核 timeconst）+ `kmod`（门禁 G4 用 modinfo）。核对：apt 无 error 行、`modinfo --version` 可运行、工作流 YAML 解析通过。
- [ ] **A5 时间戳自检**：`[ "$(perl -e 'print scalar gmtime(1712832132)')" = "Thu Apr 11 10:42:12 2024" ] || { echo TS_BAD; exit 1; }`。核对：绿（钉点格式成立）。
- [ ] **A6 克隆树 A**（预期 2–4 分钟）：
  ```bash
  git clone --depth 1 --single-branch --branch Redmi-AX5 \
    https://github.com/xmb505/ax5-32bit-wrt openwrt-a
  [ "$(git -C openwrt-a rev-parse HEAD)" = "fa6134e5c4a373a95e6da603adb35f34ae11b14e" ] \
    || { echo PIN_BAD; exit 1; }
  ```
  核对：PIN 断言通过。
- [ ] **A7 version.date 钉点**：
  ```bash
  echo 1712832132 > openwrt-a/version.date
  # 无条件覆写：getver.sh 的 try_version 优先读树顶 version，钉 REVISION = 原厂值
  echo r0-76823685b > openwrt-a/version
  [ "$(cat openwrt-a/version)" = "r0-76823685b" ] || { echo REV_BAD; exit 1; }
  [ "$(TOPDIR="$PWD/openwrt-a" bash openwrt-a/scripts/getver.sh)" = "r0-76823685b" ] || { echo REV_BAD; exit 1; }
  [ "$(cat openwrt-a/version.date)" = "1712832132" ] || { echo TS_BAD; exit 1; }
  [ "$(perl -e 'print scalar gmtime(shift)' "$(cat openwrt-a/version.date)")" = "Thu Apr 11 10:42:12 2024" ] || { echo TS_BAD; exit 1; }
  ```
  依据：`include/toplevel.mk:17–20` 经 `scripts/get_source_date_epoch.sh` 重算并 export SOURCE_DATE_EPOCH，该脚本 `try_version()` 优先读 `version.date`（两文件原文已实证）——钉住 glue 内部全部步骤的 SOURCE_DATE_EPOCH，防 depth-1 克隆的 git 提交时间混入。核对：四条断言绿（REVISION 两条 + 时间戳两条）。
- [ ] **A8 种子 .config + defconfig + 内容门禁**（预期 ~1 分钟）：
  ```bash
  cat > openwrt-a/.config <<'CONF'
  # v20 seed: target lock only; kernel config is injected directly into the kernel tree later
  CONFIG_TARGET_ipq60xx=y
  CONFIG_TARGET_ipq60xx_ipq60xx_32=y
  CONF
  rc=0; make -C openwrt-a defconfig || rc=$?
  [ "$rc" -eq 0 ] || echo "NOTE: make defconfig rc=$rc（QSDK 顶层 Kconfig 递归依赖已知告警，rmoyulong 实证可继续）；以下内容门禁为准"
  grep -qx 'CONFIG_TARGET_ipq60xx_ipq60xx_32=y' openwrt-a/.config || { echo DEFCONF_BAD; exit 1; }
  grep -q '^CONFIG_TARGET_SUBTARGET="ipq60xx_32"' openwrt-a/.config || { echo DEFCONF_BAD; exit 1; }
  grep -qx 'CONFIG_USE_MUSL=y' openwrt-a/.config || { echo DEFCONF_BAD; exit 1; }
  grep -qx 'CONFIG_GCC_VERSION="7\.5\.0"' openwrt-a/.config || { echo DEFCONF_BAD; exit 1; }
  grep -qx 'CONFIG_ARCH="arm"' openwrt-a/.config || { echo DEFCONF_BAD; exit 1; }
  ```
  依据：QSDK 空 defconfig 默认落 64 位 generic 子目标，种子必须显式锁 ipq60xx_32（rmoyulong scripts_build.sh L148–163 实证）；libc=musl 与 gcc 7.5.0 为树默认，故种子不写而以断言验证（地面真值 .config 符号形态：CONFIG_USE_MUSL=y 布尔与 CONFIG_GCC_VERSION="7.5.0" 字符串——初稿「GCC_USE_VERSION_7」系把内核层数字形态 CONFIG_GCC_VERSION=70500 误推成顶层布尔符号，run 1 DEFCONF_BAD 根因修正，见 D-20261219-01 补记）；树内可能自带提交态 .config，本步无条件覆写。`rc` 记录+内容门禁=不吞错。**顶层 .config 严禁出现任何 `CONFIG_KERNEL_*`**——它们只被 glue 内核配置管线消费，本路线根本不跑该管线，写了也无效且误导后人。核对：DEFCONF 断言全过。
- [ ] **A9 下载源码包**（预期 5–10 分钟）：
  ```bash
  make -C openwrt-a download -j8
  find openwrt-a/dl -size -1024c -exec ls -l {} \;
  find openwrt-a/dl -size -1024c -exec rm -f {} \;
  # glob 循环判非空（不用 ls|head：head 提前退出会让 ls 吃 SIGPIPE，pipefail 下误触 DL_BAD）
  DL_OK=0; for f in openwrt-a/dl/gcc-7.5.0.tar.*; do [ -s "$f" ] && { DL_OK=1; break; }; done
  [ "$DL_OK" = "1" ] || { echo DL_BAD; exit 1; }
  DL_OK=0; for f in openwrt-a/dl/binutils-*.tar.*; do [ -s "$f" ] && { DL_OK=1; break; }; done
  [ "$DL_OK" = "1" ] || { echo DL_BAD; exit 1; }
  ```
  半截文件清理惯例照 build-mainline.yml L136–141（列出可见，不吞错；rm 只作用于 <1KB 坏件）。gcc/binutils 源码包非空断言在下载后立刻钉住工具链原料。核对：`make download` 退出 0 + DL 断言绿。
- [ ] **A10 构建宿主工具**（预期 5–8 分钟）：
  ```bash
  export SOURCE_DATE_EPOCH=1712832132
  make -C openwrt-a tools/install -j"$(nproc)" 2>&1 | tee log-a-tools.txt
  ```
  依据（评议核实）：toplevel 的 `%::` 只跑 prereq 后转交子 Makefile，`target/linux/compile` 无 tools 前置——宿主工具必须显式建。拆步归因失败族：`TC_TOOLS_BAD`。核对：退出 0。
- [ ] **A11 构建交叉工具链**（预期 25–40 分钟，gcc 7.5.0 编译）：
  ```bash
  export SOURCE_DATE_EPOCH=1712832132
  make -C openwrt-a toolchain/install -j"$(nproc)" 2>&1 | tee log-a-toolchain.txt
  ```
  依据：`toolchain/install: compile`、compile 依赖 `tools/stamp-compile`（评议核实）。失败族：`TC_BAD`。核对：退出 0。
- [ ] **A12 内核源权威直接注入 + olddefconfig**（预期 ~1 分钟）：展开 **P-A**，然后：
  ```bash
  [ "$(md5sum kernel/phase0/kernel-config.txt | cut -d' ' -f1)" = "37109a0fd17168b53157baf1bf74c5cc" ] || { echo CFG_MD5_BAD; exit 1; }
  touch "$KD/.scmversion"
  cp kernel/phase0/kernel-config.txt "$KD/.config"
  make -C "$KD" ARCH=arm CROSS_COMPILE="$CROSS" \
    CC="$PWD/$TC_BIN/arm-openwrt-linux-muslgnueabi-gcc" \
    KBUILD_HAVE_NLS=no KBUILD_BUILD_USER=mosheng KBUILD_BUILD_HOST=mosheng \
    KBUILD_BUILD_VERSION=0 KBUILD_BUILD_TIMESTAMP="Thu Apr 11 10:42:12 2024" \
    KERNELRELEASE=5.4.213 CONFIG_SHELL=/bin/bash cmd_syscalls= \
    olddefconfig 2>&1 | tee log-a-olddefconfig.txt
  grep -qx 'CONFIG_GCC_VERSION=70500' "$KD/.config" || { echo G6_BAD; exit 1; }
  ```
  必须经内核 make 跑 olddefconfig（rmoyulong §36：禁直连 `scripts/kconfig/conf`）；CROSS_COMPILE 必须给出（§37 探测符号环境边界）。工具链内核头步骤若已在内核树留下宿主配置残迹，本步覆写 `.config` 后的 syncconfig 会重生成 `include/config/auto.conf`、`include/generated/*`。核对：退出 0 + G6 锚在。
- [ ] **A13 手工 Image + modules**（预期 15–25 分钟）：展开 **P-A**，然后：
  ```bash
  make -C "$KD" ARCH=arm CROSS_COMPILE="$CROSS" \
    CC="$PWD/$TC_BIN/arm-openwrt-linux-muslgnueabi-gcc" \
    KBUILD_HAVE_NLS=no KBUILD_BUILD_USER=mosheng KBUILD_BUILD_HOST=mosheng \
    KBUILD_BUILD_VERSION=0 KBUILD_BUILD_TIMESTAMP="Thu Apr 11 10:42:12 2024" \
    KERNELRELEASE=5.4.213 CONFIG_SHELL=/bin/bash cmd_syscalls= \
    HOSTCFLAGS="-O2 -I$PWD/openwrt-a/staging_dir/host/include -Wall -Wmissing-prototypes -Wstrict-prototypes" \
    HOST_LOADLIBES="-L$PWD/openwrt-a/staging_dir/host/lib" \
    Image modules -j"$(nproc)" 2>&1 | tee log-a-image.txt
  ```
  **必须 in-tree（`make -C "$KD"`，禁 `O=`）**——5.4 的 WARN/BUG 宏把 `__FILE__` 相对路径编进内核字节，out-of-tree 构建路径不同即字节差。核对：退出 0 且 `$KD/arch/arm/boot/Image`、`$KD/vmlinux`、`$KD/System.map`、`$KD/Module.symvers` 均非空。
- [ ] **A14 收集 + summary.txt**：展开 **P-A**，然后：
  ```bash
  OUT=out/tree-a; mkdir -p "$OUT"
  cp "$KD/arch/arm/boot/Image" "$KD/System.map" "$KD/Module.symvers" "$OUT/"
  gzip -n -c "$KD/vmlinux" > "$OUT/vmlinux.gz"
  VM_SIZE=$(stat -c %s "$KD/vmlinux")
  VM_SHA=$(gzip -dc "$OUT/vmlinux.gz" | sha256sum | cut -d' ' -f1)
  cp "$KD/.config" "$OUT/config-final.txt"
  ( cd "$KD" && find . -name '*.ko' | LC_ALL=C sort ) > "$OUT/ko-list.txt"
  tar -C "$KD" -czf "$OUT/modules.tar.gz" -T "$PWD/$OUT/ko-list.txt"
  # 同口径归一化（E9）：原厂 /lib/modules 下是 OpenWrt rstrip（scripts/strip-kmod.sh）处理过的安装态模块，
  # 逐字节比对须用树 A 自带的同一脚本处理副本；原样 .ko 已留在 modules.tar.gz 作证据。
  # scratch 放工作区根（artifact 目录之外，不上传）；两变体各用一份从内核树重新复制的独立拷贝，保留层级，原地改写。
  SKS="$PWD/openwrt-a/scripts/strip-kmod.sh"; KL="$PWD/$OUT/ko-list.txt"
  for VARIANT in ks noks; do
    RD="$PWD/rstrip-tree-a-$VARIANT"; rm -rf "$RD"; mkdir -p "$RD"
    tar -C "$KD" -cf - -T "$KL" | tar -C "$RD" -xf -
    while IFS= read -r f; do
      if [ "$VARIANT" = "ks" ]; then env -u NO_RENAME -u KEEP_BUILD_ID CROSS="$CROSS" KEEP_SYMBOLS=1 bash "$SKS" "$RD/${f#./}" </dev/null
      else env -u KEEP_SYMBOLS -u NO_RENAME -u KEEP_BUILD_ID CROSS="$CROSS" bash "$SKS" "$RD/${f#./}" </dev/null; fi || { echo "RSTRIP_BAD $VARIANT $f"; exit 1; }
      # strip-kmod.sh 无 set -e（失败会被末行 rm -f 掩盖）：逐模块正向校验 .comment 与 .debug_* 节确已不在
      SECS=$("$CROSS"readelf -SW "$RD/${f#./}") || { echo "RSTRIP_BAD $VARIANT $f"; exit 1; }
      case "$SECS" in *.comment*|*.debug_*) echo "RSTRIP_BAD $VARIANT $f"; exit 1;; esac
    done < "$KL"
    if [ "$VARIANT" = "ks" ]; then PKG=modules-rstrip.tar.gz; else PKG=modules-rstrip-noks.tar.gz; fi
    tar -C "$RD" -czf "$OUT/$PKG" -T "$KL"
    [ "$(tar -tzf "$OUT/$PKG" | wc -l)" = "$(wc -l < "$KL")" ] || { echo "RSTRIP_BAD $VARIANT tar-count"; exit 1; }
  done
  KO_N=$(wc -l < "$OUT/ko-list.txt")
  # awk 计数：grep -c 零命中退出码为 1，set -e 下会杀步
  M_COUNT=$(awk '/=m$/{n++} END{print n+0}' "$OUT/config-final.txt")
  # 防 SIGPIPE：BANNER 直读文件（无上游写端，grep -m1 安全）；GCCSTR 参数展开取首行（无 head）
  BANNER=$(LC_ALL=C grep -a -m1 -o 'Linux version [ -~]*' "$OUT/Image") || { echo G3_BAD; exit 1; }
  {
    echo "tree=a"; echo "kernelversion=$KV"; echo "gcc=$GCC_LINE"; echo "banner=$BANNER"
    echo "source_date_epoch=1712832132"; echo "kbuild_timestamp=Thu Apr 11 10:42:12 2024"
    echo "kbuild_user_host=mosheng@mosheng"; echo "ko_count=$KO_N"; echo "config_m_count=$M_COUNT"
    echo "vmlinux_gz=$(stat -c %s "$OUT/vmlinux.gz") $(sha256sum "$OUT/vmlinux.gz" | cut -d' ' -f1)"
    echo "vmlinux_size=$VM_SIZE"; echo "vmlinux_sha256=$VM_SHA"
    for f in Image config-final.txt System.map Module.symvers modules.tar.gz modules-rstrip.tar.gz modules-rstrip-noks.tar.gz; do
      echo "$f=$(stat -c %s "$OUT/$f") $(sha256sum "$OUT/$f" | cut -d' ' -f1)"
    done
  } > "$OUT/summary.txt"
  ```
  核对：11 文件齐（build-log 于 A16 补齐前为 10）且 summary 行数 ≥19。归一化两变体约增 1–3 分钟；artifact 体积约为原先 3 倍（原样包含 DWARF），远低于上传上限。
- [ ] **A15 门禁步（任一失败即 job 红；退出码风格沿用 v17）**：展开 **P-A**（KV 复算），然后：
  ```bash
  OUT=out/tree-a
  for f in Image vmlinux.gz config-final.txt System.map Module.symvers modules.tar.gz modules-rstrip.tar.gz modules-rstrip-noks.tar.gz ko-list.txt summary.txt; do
    test -s "$OUT/$f" || { echo "G1_BAD: $f"; exit 1; }
  done
  KO_N=$(wc -l < "$OUT/ko-list.txt")
  [ "$KV" = "5.4.213" ] || { echo "G2_BAD: kernelversion=$KV"; exit 1; }
  grep -aq 'Linux version 5.4.213' "$OUT/Image" || { echo G3_BAD; exit 1; }
  grep -aq '(mosheng@mosheng)' "$OUT/Image" || { echo G3_BAD; exit 1; }
  grep -aq '#0 SMP PREEMPT Thu Apr 11 10:42:12 2024' "$OUT/Image" || { echo G3_BAD; exit 1; }
  grep -qx 'CONFIG_CC_IS_GCC=y' "$OUT/config-final.txt" || { echo G6_BAD; exit 1; }
  grep -qx 'CONFIG_GCC_VERSION=70500' "$OUT/config-final.txt" || { echo G6_BAD; exit 1; }
  VM_TARGET='5.4.213 SMP preempt mod_unload ARMv7 p2v8'; VM_OK=0; VM_N=0
  while IFS= read -r f; do
    v=$(modinfo -F vermagic "$KD/${f#./}" 2>/dev/null) || continue
    VM_N=$((VM_N+1)); [ "$v" = "$VM_TARGET" ] && VM_OK=$((VM_OK+1))
  done < "$OUT/ko-list.txt"
  [ "$VM_OK" -ge 1 ] || { echo "G4_BAD: vermagic 0/$VM_N"; exit 1; }
  [ "$KO_N" -ge 120 ] || { echo "G5_BAD: ko_count=$KO_N (硬下限 120；config_m_count 待观测)"; exit 1; }
  echo "GATES_PASS a: ko=$KO_N vermagic=$VM_OK/$VM_N"
  ```
  G5 口径（评议 P1-10）：阈值由最终 config 的 `=m` 符号数推导，首跑以观测为主——硬门禁只设下限 ≥120（归档 config `=m` 共 147 项的保守下界），不设硬上限，`=m` 计数与 KO_N 一同记录进 summary 供校准；越界修正须 owner 确认（开放项 2）。G3 的三段子串与 T3 banner 四段白名单的"必等三段"同源（见 T3）。核对：输出 `GATES_PASS a`。
- [ ] **A16 日志打包**（`if: always()`；缺日志时落占位标记，属条件分支非吞错）：
  ```bash
  mkdir -p out/tree-a; shopt -s nullglob; logs=(log-a-*.txt)
  if [ ${#logs[@]} -gt 0 ]; then tar czf out/tree-a/build-log.tar.gz "${logs[@]}"; else touch out/tree-a/build-log.absent; fi
  ```
  核对：`out/tree-a/build-log.tar.gz` 非空或占位标记存在。
- [ ] **A17 上传树 A artifact**：`actions/upload-artifact@v4`，`if: always()`，`name: v20-tree-a-${{ github.run_id }}-${{ github.run_attempt }}`，`path: out/tree-a/`，`retention-days: 30`。核对：artifact 在 run 页可见。

### job tree-b 步骤

- [ ] **B1–B5**：与 A1–A5 完全相同（Checkout / 腾盘 / 静态自检 / 宿主依赖 / 时间戳自检）。核对：各自同 A。
- [ ] **B6 克隆树 A（工具链源）+ PIN**：同 A6（本 job 的工具链配方来源）。核对：PIN 断言通过。
- [ ] **B7 version.date 钉点**：同 A7。核对：四条断言绿（REVISION 两条 + 时间戳两条）。
- [ ] **B8 种子 .config + defconfig + 内容门禁**：同 A8（含 5 条 DEFCONF 断言）。核对：全过。
- [ ] **B9 下载源码包**：同 A9（含 gcc/binutils 非空断言）。核对：退出 0 + DL 断言绿。
- [ ] **B10 构建宿主工具**：同 A10（tee `log-b-tools.txt`；失败族 `TC_TOOLS_BAD`）。核对：退出 0。
- [ ] **B11 构建交叉工具链**：同 A11（tee `log-b-toolchain.txt`；失败族 `TC_BAD`）。核对：退出 0。
- [ ] **B12 克隆树 B**（预期 3–6 分钟，仓库极大必须 depth 1）：
  ```bash
  git clone --depth 1 --single-branch --branch NHSS.QSDK.12.2 \
    https://github.com/CodeLinaro-mirror/qsdk_oss_kernel_linux-ipq-5.4 linux-b
  [ "$(git -C linux-b rev-parse HEAD)" = "d4b74ee3b5f65dcd6f26797eab957846ab03b3ad" ] || { echo PIN_BAD; exit 1; }
  rm -rf linux-b/.git
  touch linux-b/.scmversion
  ```
  `rm -rf .git` = 可复现性操作（退化为与解包 tarball 等价的纯源码目录，防 LOCALVERSION_AUTO/`-g<sha>`/dirty 后缀）。核对：PIN 断言通过。
- [ ] **B13 内核源权威直接注入 + olddefconfig**（预期 ~1 分钟）：展开 **P-B**，然后按 A12 执行（`cp kernel/phase0/kernel-config.txt "$KD/.config"`、同 flags 表 olddefconfig、tee `log-b-olddefconfig.txt`、G6 锚断言）。核对：退出 0 + G6 锚在。
- [ ] **B14 手工 Image + modules**（预期 15–25 分钟）：展开 **P-B**，然后按 A13 执行（差异仅两项：`HOSTCFLAGS="-O2 -Wall -Wmissing-prototypes -Wstrict-prototypes"` 无 staging include；无 `HOST_LOADLIBES`——树 B 无 staging host 目录，两变量只影响 host 工具不影响内核字节），tee `log-b-image.txt`。核对：同 A13。
- [ ] **B15 收集 + summary.txt**：展开 **P-B**，然后按 A14 执行（`OUT=out/tree-b`、summary 首行 `tree=b`）。核对：11 文件齐且 summary 行数 ≥19。
- [ ] **B16 门禁步**：展开 **P-B**，然后按 A15 执行（`OUT=out/tree-b`；判据/阈值/退出码全同，输出 `GATES_PASS b`）。核对：绿。
- [ ] **B17 日志打包**：按 A16（`logs=(log-b-*.txt)`、目标 `out/tree-b/build-log.tar.gz`）。核对：同 A16。
- [ ] **B18 上传树 B artifact**：name `v20-tree-b-${{ github.run_id }}-${{ github.run_attempt }}`，其余同 A17。核对：artifact 可见。

**测试证明（门禁灵敏度）：** 门禁三段 banner 子串直接取自归档 banner 原文（DEC-06 §1 复算在案），与 T3 banner 四段白名单的"必等三段"同源——CI 侧与 PC 侧判据一致；vermagic 目标串 = 归档 154/154 实证值；`CONFIG_GCC_VERSION=70500` = 归档 config 编译器行锚。任一钉点写错（时间戳带 UTC、user/host 不符、工具链非 7.5.0、KD 指到软链或错树）必使对应门红——钉点与断言一一对应。

## 任务 3（T3）：PC 端比对工具 compare_build.py

**文件：** 新增 `kernel/tools/compare_build.py` 与 `kernel/tools/test_compare_build.py`；操作类型=新增。依赖：T1（config 基准）、T2（产物布局契约）。
**运行环境：** PC，Python 3.13 + pyelftools 0.33；读归档件一律 `python -I`，路径走参数。

**接口（冻结）：**

```
python -I kernel/tools/compare_build.py --rebuilt DIR --archive DIR --tree NAME --out DIR
  --rebuilt  T2 产物目录（11 文件布局见任务 2；modules-rstrip.tar.gz 由本工具解到临时目录；
             vmlinux.gz 仅做"解压 sha256 == summary.vmlinux_sha256"一致性核对，不做内容比对）
  --archive  归档根，如 G:\dev\ax5-tools\phase0-extract-20261219
             （读 <archive>/kernel-config/kernel-config.txt、
                  <archive>/kernel-config/kernel-mtd22.bin、
                  <archive>/rom-tree/extracted/lib/modules/5.4.213/*.ko 共 154 个）
  --tree     树名（a|b），用于报告文件名
  --out      报告输出目录：compare-<NAME>.md + compare-<NAME>.json
退出码：0 = 正常出报告（有差异也是数据，不判红）；2 = 输入文件缺失/解析失败（打印缺失清单，不抛 traceback）
```

**报告内容（md 与 json 双份，结构一致）：**

1. **(a) .config 逐符号比对**（解析规则同工作区 `cfg_compare.py`：`CONFIG_X=v` 与 `# CONFIG_X is not set` 归一为 符号→值 映射）：四类**分开计数+清单**——`same` / `value_diff`（列 `sym: archive -> rebuilt`）/ `archive_only` / `rebuilt_only`；探测型符号单列 `probe_list`（正则 `^CONFIG_(CC_HAS_|CC_CAN_LINK|TOOLS_SUPPORT_)`，rmoyulong §37 口径：取值随编译器环境；三类违约口径均**剔除**探测型，probe 单独清单）；汇总率 `same / |archive ∪ rebuilt|`。
2. **(b) Image 比对 + banner 四段白名单**：字节数两列、sha256 是否相等；banner 按四段解析并逐段比对：
   - 段① `Linux version 5.4.213`、段② `(user@host)`、段④ `#0 SMP PREEMPT <时间戳>`：**逐字相等断言**，任一段不等 = banner 违约（计入 violations）；
   - 段③ gcc 标识段：仅 `OpenWrt GCC 7.5.0 r0-[0-9a-f]+` 这一段允许不同（REVISION 漂移 = 已知差异，单独列出**不计违约**；E10 钉 REVISION 后预期逐字相等，白名单保留为容忍已知差异）；
   - 可打印字符串集（正则 `[\x20-\x7e]{6,}`）双向差集计数 + 每向 50 条样例；差集分类：与段③允许漂移相关的串（含 `OpenWrt GCC 7.5.0` 或匹配 `r0-[0-9a-f]+`）= 已知差异，其余 = 未知差异（进入 G0 判定）。
3. **(c) 模块比对**：归档 154 个 .ko（basename，大小写敏感）× 重建侧 basename → 同名集合 `matched`（**分母**）。**重建侧取 `modules-rstrip.tar.gz`（同口径归一化主变体，A14/B15 产出）成员**——原厂安装态模块经 OpenWrt rstrip（`scripts/strip-kmod.sh`：摘 `.comment` 等节、剥调试信息、KALLSYMS=n 时局部符号改名 `_n`）处理，与内核树原样 .ko 不同口径；`modules-rstrip-noks.tar.gz` 只出对照计数（JSON `modules.noks_compare{all_equal,non_code_only,code_diff}`），原样 `modules.tar.gz` 只出节清单差异信息段（归档 vs 原样重建的节名/节类型/节大小对比），二者不进判定，且为可选输入——缺失不判错（`noks_compare` 记 `null`、原样信息段记空），只有必需输入缺失才退出码 2；G0 阈值档文本不变，模块项基于归一化主变体。归一化恢复的是比对效度而非达标率：归一化后模块项仍低于档 = 真实信号，按候选阈值档的失败出口（判"异源"→该树否决→重新选树复议）处理，不得回头改口径；`matched < 100` → 报告标记 `denominator_low: true`（分母不足，G0 模块项判"无法评定"）。同名逐个比全文件 sha256；不等者用 pyelftools 按节比 sha256（**只比对有文件映像的节**：SHT_PROGBITS/SHT_INIT_ARRAY 等读文件字节；SHT_NOBITS 如 `.bss` 无文件映像不计；一方缺失另一方的节名计为该节不等）。节名覆盖：`.text*`、`.rodata*`、`.data*`、`.modinfo`、`__ksymtab*`、`__kcrctab*`、`.gnu.linkonce.this_module`、`__versions` 及其余具名节。三分类：`all_equal` / `non_code_only` / `code_diff`（任何 `.text` 前缀节不等），各附清单；另出 `archive_only` / `rebuilt_only` 名称集（树外 qca feeds 模块预期落 archive_only，量级约 20 个，纯数据）。
4. **JSON 顶层字段**：`tree`、`config{same,value_diff,archive_only,rebuilt_only,probe_list,same_ratio}`、`image{size_archive,size_rebuilt,sha_equal,banner{seg1,seg2,seg3_archive,seg3_rebuilt,seg4,violations},strings_diff{known,unknown,samples}}`、`modules{matched,denominator_low,all_equal,non_code_only,code_diff,archive_only,rebuilt_only,noks_compare{all_equal,non_code_only,code_diff},raw_inventory{archive_only_sections,rebuilt_only_sections}}`、`integrity{vmlinux_sha_ok,vmlinux_size_ok,violations}`、`g0_summary{config_same_ratio,module_all_equal_ratio,image_equal}`、`g0_tier_check{module_rate_ge_95, matched_ge_100, config_diff_le_20, only_sets_le_10, image_size_diff_le_8, nonbanner_string_diff_eq_0, banner_three_segments_equal}`（对照预登记阈值档的分项布尔判定；汇总 PASS/FAIL 判定权在 5.9 落档与 owner，工具只出分项）。

**G0 候选阈值档（预登记，与 5.2/D-20261219-01 同文）：**

```
- 模块：树内同名模块逐字节一致率 ≥95%（分母 = matched 同名树内模块数，且 matched ≥100）
- config：值差（剔除探测型）≤20；archive_only / rebuilt_only（剔除探测型）各 ≤10
- Image：字节数差 ≤8B；去除 banner 行后的可打印字符串差集 = 0
- banner：段①②④逐字相等；仅段③ OpenWrt GCC 7.5.0 r0-[0-9a-f]+ 允许不同
- 失败出口：任一项低于档 = 判"异源" → 该树否决 → 重新选树复议（DEC-06 D1）
```

**测试 `test_compare_build.py`（unittest，无网络；归档依赖项单独 skip）：**

- [ ] 3.1 夹具 `write_fake_elf32ko(path, sections: dict[str, bytes])`：手拼最小 ELF32 LE `EM_ARM ET_REL` 可重定位文件（header + section header table + 具名 PROGBITS 节），pyelftools 可解析。核对：夹具节表可被工具读出。
- [ ] 3.2 config 四类差异：两份合成 config，断言 same/value_diff/archive_only/rebuilt_only 计数与清单逐项正确（探测型符号计入 probe_list 且不进三类违约口径）。
- [ ] 3.3 banner 四段白名单：仅段③（gcc REVISION）变 → banner violations=0；段②（user@host）变 → violations=1 且 `g0_tier_check.banner_three_segments_equal=false`。
- [ ] 3.4 模块三分支 + 分母下限：全等 / 仅 `.modinfo` 不等（→ non_code_only）/ `.text` 不等（→ code_diff）；matched=60 的夹具 → `denominator_low=true`。重建侧夹具写成 `modules-rstrip.tar.gz`。
- [ ] 3.5 字符串差集：构造 `r0-76823685b` 相关串（→ known）与无关串（→ unknown），断言计数与样例上限 50；`nonbanner_string_diff_eq_0` 只由 unknown 驱动。
- [ ] 3.6 vmlinux.gz 一致性：summary.vmlinux_sha256 与实际解压不符 → 报告违约；相符 → 不进违约。
- [ ] 3.7 缺文件：`--rebuilt` 缺 `Image`、缺 `modules-rstrip.tar.gz`，或 `--archive` 缺 `kernel-config.txt` → exit 2 且打印缺失名。
- [ ] 3.7b 可选输入缺失：`--rebuilt` 缺 `modules-rstrip-noks.tar.gz` 与 `modules.tar.gz` → 仍 exit 0，JSON `modules.noks_compare` 为 `null`、`modules.raw_inventory` 两表为空。
- [ ] 3.8 端到端（合成）：合成 `--rebuilt`（本工具读取的 8 件输入齐全——必需 5 + 可选 3；勘正：初稿误写"11 文件齐全"，11 文件布局中的 `System.map` / `Module.symvers` / `build-log.tar.gz` 本工具不读；`Image` 含可解析 banner、`vmlinux.gz` 与 summary 自洽）× 合成 `--archive`（手拼 FIT：偏移 228 处放 gzip 压过的小 Image；若干 .ko）→ exit 0，md+json 生成，JSON 顶层字段齐全（含第 4 条新增的 `noks_compare`/`raw_inventory`/`integrity`），`g0_tier_check` 七项布尔齐全。
- [ ] 3.9 真实归档重放（skipUnless `V20_ARCHIVE_DIR`）：归档 Image 7,935,488 字节；banner 四段等于原厂 banner；config 4730 行且值为 `m` 的符号 147 个；归档 .ko 154 个。
- [ ] 3.10 tar 路径穿越拒绝：`modules-rstrip.tar.gz` 成员名含 `../` → exit 2（`ERROR:` 开头，不抛 traceback），临时目录之外无任何落盘。
- [ ] 3.11 运行：`cd G:\dev\ax5-openwrt-build && python -I -m unittest discover -s kernel\tools -v`（test 文件内 `sys.path.insert(0, os.path.dirname(__file__))` 双保险）。核对：全部 PASS。

## 任务 4（T4）：FIT 重建工具 build_fit.py

**文件：** 新增 `kernel/tools/build_fit.py` 与 `kernel/tools/test_build_fit.py`；操作类型=新增。**并入本计划**（体量可控：FDT 二进制写手 + 冻结模板 ≈ 250 行）。依赖：无（可与其他任务并行）。

**接口（冻结）：**

```
python -I kernel/tools/build_fit.py --kernel-blob FILE --dtb FILE --timestamp 1712832132 \
       --total-size 3926612 --out FILE
  可覆盖参数（默认值 = 归档实测）：--load/--entry（0x41008000）、--config-name（config@cp03-c1）、
  --description-fit/--description-kernel/--description-fdt（归档原文，见下）、--description-config（OpenWrt）
实现：自带 FDT 二进制序列化器（struct 打包 FDT_BEGIN_NODE/FDT_PROP/FDT_END_NODE/FDT_END），
不用 dtc 编译——输出字节须与归档逐字节一致，自写序列化器才完全确定。
```

**冻结布局（2026-12-19 对 `kernel-mtd22.bin` 实测，fit_parse.py 输出）：**

- 头 40B：magic `0xd00dfeed`，totalsize=3,926,612，off_struct=56，off_strings=3,925,608，off_rsvmap=40，version=17，last_comp=16，boot_cpuid_phys=0，sz_strings=108，sz_struct=3,925,552。
- 物理排布 = 头(40B) + rsvmap 16×0x00(@40) + 结构块(@56) + 字符串表(@3,925,608，紧接结构块末) + **尾部 896×0x00**（补足 --total-size；实测 tail 全 0x00）。
- 属性序（逐字实测，注意 **data 紧跟 description 在第二位**）：
  - 根 `{timestamp(=1712832132 大端 cell), description('ARM OpenWrt FIT (Flattened Image Tree)'), #address-cells(cell 1)}`；
  - `images` → `kernel@1 {description('ARM OpenWrt Linux-5.4.213'), data(kernel blob 原样), type('kernel'), arch('arm'), os('linux'), compression('gzip'), load(cell 0x41008000), entry(cell 0x41008000), hash@1{value(crc32 4B), algo('crc32')}, hash@2{value(sha1 20B), algo('sha1')}}`；
  - `images` → `fdt@1 {description('ARM OpenWrt redmi_ax5 device tree blob'), data(dtb blob 原样), type('flat_dt'), arch('arm'), compression('none'), hash@1{...}, hash@2{...}}`（hash 子节点在标量属性之后）；
  - `configurations {default('config@cp03-c1'), config@cp03-c1{description('OpenWrt'), kernel('kernel@1'), fdt('fdt@1')}}`。
- 字符串表内容与序（实测 108B 逐字）：`description\0#address-cells\0data\0type\0arch\0os\0compression\0load\0entry\0algo\0default\0kernel\0fdt\0timestamp\0value\0`。
- FDT 对齐规则：节点名 NUL 结尾补齐 4；FDT_PROP 头 8B 后值紧随；下一 token 起始 4 对齐；所有 token 大端。

**步骤：**

- [ ] **4.1 序列化器 + 冻结模板实现**。核对：`python -I kernel/tools/build_fit.py --help` 可用。
- [ ] **4.2 确定性测试**：同一输入连建两次字节相等。核对：unittest PASS。
- [ ] **4.3 合成往返测试**：小夹具（两节点+假 hash 值）建 → 内嵌解析器回读 → 节点/属性/值语义一致。核对：PASS。
- [ ] **4.4 归档回填测试（T4 硬验收）**：`@unittest.skipUnless(os.environ.get('V20_ARCHIVE_DIR'))`——从 `kernel-mtd22.bin` 抽 `kernel@1`（文件偏移 0xE4=228、3,871,492B）与 `fdt@1`（偏移 0x3B151C=3,872,028、53,246B）回填重建，断言输出 == `kernel-mtd22.bin[:3,926,612]` 逐字节。不等时工具打印首个差异偏移 + 前后 32 字节 hex 供定位。核对：PC 上设 `V20_ARCHIVE_DIR=G:\dev\ax5-tools\phase0-extract-20261219` 后 PASS。
- [ ] **4.5 运行**：`python -I -m unittest discover -s kernel\tools -v`。核对：全 PASS。

**注：** 本工具只做"工具自身保真自证"；用**重建 Image** 打 FIT 属后续计划。另记实测事实：归档 kernel@1 gzip 头 mtime=0（`1f8b0800 00000000 0203`）——后续计划若自行 gzip 重建 Image 必须 `gzip -n` 零 mtime（与 A14/B15 的 vmlinux.gz 同规）。

## 任务 5（T5）：运行与收口

**文件：** 修改 CI 仓 `docs/decision-log.md`（追加 D 条目，战役记录性质，非构建代码面，单变量例外在此记账）；新增 `docs/kernel-replication-v20-tree-a.md`、`docs/kernel-replication-v20-tree-b.md`；含本计划文件 `docs/plans/2026-12-19-v20-qsdk-kernel-replication.md` 的首次提交。

**步骤：**

- [ ] **5.1 本地预验**：T3/T4 全部 unittest 在 PC 跑绿（含 `V20_ARCHIVE_DIR` 归档回填）；`python -c "import yaml; yaml.safe_load(open('.github/workflows/kernel-replicate.yml'))"` 与 A3 的 grep 断言在本地仓库复跑绿。核对：0 失败。（**已完成 2026-12-19**：全量 unittest 23 项带归档变量零跳过；YAML 解析与 A3 自检在真工作流上实跑通过。）
- [ ] **5.2 首次提交（不 push）**：secret 扫描（`git diff --cached | grep -iE 'token|secret|password|BEGIN .*KEY'` 零命中；本工作流无 secrets）；先在 `docs/decision-log.md` 追加 **D-20261219-01**（v20 立项：依据 DEC-20261219-06/07、双树钉点、门禁清单、**G0 候选阈值档与失败出口全文预登记**、owner 点火前确认门），使提交 `Refs:` 有实锚。提交两笔：
  1. `feat: v20 双树 QSDK 内核零增量复刻——计划、归档 config 入库与 CI 工作流`（计划文件 + kernel/phase0 + workflow + decision-log D-20261219-01）
  2. `feat: v20 PC 端保真比对与 FIT 重建工具`（T3+T4 四文件）
  正文均含 `verify: unittest N tests OK（本地）` 与 `Refs: D-20261219-01`。三查：`git log --stat`、`git status` 干净、diff 无意外文件。commit message 锚 v20。核对：两 commit 在本地 main。（**已完成 2026-12-19**：`32132f2`、`3ae1306`，另加 code-review 修复笔 `45ace83` 与本笔。）
- [ ] **5.3 push（owner 明示门）**：push 前远程核对（`gh api repos/Angelholl/ax5-openwrt-build/commits/main --jq .sha` 与本地基线一致、远端无新提交）；push 后 `git ls-remote origin main` 复核 HEAD。push 连吃 GitHub 500 → 切本地代理线路再试（坑位百科第六章）。核对：ls-remote = 本地 HEAD。（**已获 owner 授权 2026-12-19**，执行会话在第四笔提交后 push。）
- [ ] **5.4 owner 确认 G0 阈值档（点火硬前置）**：AskUserQuestion 一题，选项 = 预登记档全文（推荐项标注）/调整档值/暂缓点火；未确认不进 5.5。核对：确认记录在案。（**已完成 2026-12-19**：owner 经 AskUserQuestion 确认预登记档。）
- [ ] **5.5 点火**：`gh workflow run kernel-replicate.yml -R Angelholl/ax5-openwrt-build --ref main`；15 秒后 `gh run list --repo Angelholl/ax5-openwrt-build --workflow kernel-replicate.yml -L1` 取 run_id，`gh run view <id> --json status,jobs` 确认两个 job 均已创建。核对：run 在跑且 jobs ≥2。（**owner 已授权 2026-12-19**：「本会话只 push；点火由新会话执行」——接档会话 push 复核通过后直接执行本步，无需再问。）
- [ ] **5.6 盯 run（双 job 并行，总时长锚 60–95 分钟；锚点换算自 A/B 步骤预期）**：
  - +10min：仍 queued → `gh run view <id> --json jobs`，jobs 空 = 僵尸 run，取消重派一次；再僵尸按事故处理。
  - +35min：`gh run view <id> --json jobs,steps`——预期两 job 均已过 A/B9（download）或正在 tools/toolchain。
  - +95min（±5 必检）：终态判断。
  - >120min 仍在进行：超时预警，实时日志尾部定位卡点。
  - 单 job 红第一动作：下载该 job 已上传 artifact 验实体 + `gh run view <id> --log-failed` 定位失败步与退出码（PIN_BAD/DEFCONF_BAD/TC_TOOLS_BAD/TC_BAD/KD_BAD/CFG_MD5_BAD/DL_BAD/TS_BAD/SELF_CHECK_BAD/RSTRIP_BAD/REV_BAD/G1–G6）；**另一 job 绿则其数据照收**（失败域隔离），红 job 走尸检分支。
  核对：两 job 终态明确（双双绿或一绿一红）。
- [ ] **5.7 取产物**：`gh run download <id> -R Angelholl/ax5-openwrt-build -n "v20-tree-a-<id>-<attempt>" -D G:\dev\ax5-tools\v20-rebuild\2026-12-19\tree-a`；同法 tree-b（仅下载实际产出的那个）。本地重算 sha256 与各自 summary.txt 逐行对账（下载完整性门；含 vmlinux.gz 解压 sha 对账）。核对：目录 11 文件齐 + sha256 全等。
- [ ] **5.8 跑比对（两树各一次）**：
  ```
  cd G:\dev\ax5-openwrt-build
  python -I kernel\tools\compare_build.py --rebuilt G:\dev\ax5-tools\v20-rebuild\2026-12-19\tree-a --archive G:\dev\ax5-tools\phase0-extract-20261219 --tree a --out G:\dev\ax5-tools\v20-rebuild\2026-12-19\reports
  python -I kernel\tools\compare_build.py --rebuilt G:\dev\ax5-tools\v20-rebuild\2026-12-19\tree-b --archive G:\dev\ax5-tools\phase0-extract-20261219 --tree b --out G:\dev\ax5-tools\v20-rebuild\2026-12-19\reports
  ```
  核对：两份 md+json 生成，g0_tier_check 七项布尔齐全。
- [ ] **5.9 结论落档**：比对报告的文本结论（g0_summary 表、g0_tier_check 分项判定对照预登记档、四类差异计数、差异清单全文、banner 白名单说明）写入 `docs/kernel-replication-v20-tree-a.md` 与 `-tree-b.md`（纯文本）；`docs/decision-log.md` 追加 **D-20261219-02**（v20 G0 数据归档：两树数据并列、阈值档判定结果、已知差异白名单、Refs 指向 ax5-tools DEC-20261219-06/07）。核对：三文件落盘。
- [ ] **5.9b 产物入仓留痕**（owner 2026-12-19 新规，范围见全局约束 3）：`mkdir -p artifacts/v20/<run_id>/tree-<a|b>`，把 5.7 下载目录里除 `vmlinux.gz`、`modules.tar.gz` 外的 9 件复制进去（Image、config-final.txt、System.map、Module.symvers、modules-rstrip.tar.gz、modules-rstrip-noks.tar.gz、ko-list.txt、summary.txt、build-log.tar.gz），逐件核对 sha256 与 `summary.txt` 一致；单文件 ≥50MB 的不入仓、在该目录放 `<文件名>.sha256` 代替；两个超限件留 `G:\dev\ax5-tools\v20-rebuild\<日期>\tree-<a|b>\`（sha256 已在 `summary.txt`）。只入实际产出的树；红树的失败产物是否入仓在尸检时定。`git add` 只写显式路径。核对：入仓清单与 sha256 对账无差。
- [ ] **5.10 第二次提交（不 push）**：`feat: v20 G0 保真数据报告（双树）+ 重建产物入仓留痕`（两份报告 md + D-20261219-02 + `artifacts/v20/<run_id>/`），正文 `verify: 门禁 GATES_PASS a/b + 下载 sha256 对账全等 + g0_tier_check 七项在案` + `Refs: D-20261219-02`；五步全走（同 5.3，含远程核对与 ls-remote 复核）；push 需 owner 明示。核对：同 5.3。
- [ ] **5.11 回报 owner**（AskUserQuestion 选项形式逐项呈报，≤4 题/次）：双树 g0_tier_check 结论与择优建议、是否进入下一计划（收益内核）。核对：呈报记录在案。
- [ ] **5.12 两连败分支**：同一失败签名连续两跑红 → 停火；尸检 = 失败步名 + 退出码 + 日志尾部 50 行 + 涉及钉点清单 → 写入 decision-log 新 D 条目 → 修正方案重新走单变量评审后才许第三跑。单树红单树绿不触发本条（只尸检红树）。核对：尸检条目在案。

## 开放项

1. **G0 阈值档**（**已关闭**：owner 2026-12-19 经 AskUserQuestion 确认预登记档，见 `docs/decision-log.md` D-20261219-01 的 owner 追认记录）。
2. **G5 阈值校准观测**（原"=m 147 项 [140,160]"改写）：硬门禁仅下限 KO_N ≥120，不设硬上限；首跑记录 `config_m_count` 与 `ko_count` 实测关系入 summary；若红或显著偏离，阈值修正须 owner 确认。
3. **树 B 来源仓**（保留备案）：DEC-07 原文为 CodeLinaro GitLab `clo/qsdk/oss/kernel/linux-ipq-5.4`，本计划按任务书用 GitHub 镜像 `CodeLinaro-mirror/...`，同分支同钉 sha（d4b74ee3…），等价性由 sha 钉点保证。
4. **宿主 json-c GCC14 选项**（保留备案，rmoyulong §28）：本路径只跑 tools/install + toolchain/install + 内核直编，不进 package/hostpkg 编译层，预期不触发；若两连败命中，修正 = 删克隆树内一行 + decision-log 记账（构建环境适配，非源码增量）。
5. **dtbs 不构建**（保留）：两树手工步只 `Image modules`（不含 KERNELNAME 里的 dtbs/zImage），避开 rmoyulong §33 全量 dtbs 编译雷区；FIT 全链路（含本机 dtb 重建）属后续计划。
6. **[P2] 第三方 action 钉 SHA 加固**：本计划沿用仓库现行 tag 写法（理由见 T2 骨架段）；后续加固项 = checkout/upload-artifact/free-disk-space 换 commit SHA 钉点，独立小改动，不阻塞本计划。
7. **G4 门禁判据偏弱**（owner 2026-12-19 定首跑维持现状）：vermagic「至少 1 个模块相符」即过，而非全部相符；`GATES_PASS` 行已输出 `vermagic=<命中>/<总数>`，PC 侧模块比对可兜底；首跑数据出来后再决定是否收紧为全部相符（若源码树自带预编译 .ko 的 vermagic 不同，收紧后首跑会红，故先观测）。

**已关闭**（评审 P1 收口）：原"CONFIG_LIBC=musl 种子行"开放项——由 A8 的 `CONFIG_USE_MUSL=y`/`CONFIG_GCC_VERSION="7.5.0"`/`CONFIG_ARCH="arm"` 断言与 P-A gcc 串断言关闭（树默认即 musl + gcc 7.5.0；符号形态经地面真值 .config 核实，见 D-20261219-01 补记）；原"vmlinux 体积"开放项——由 vmlinux.gz（gzip -n）方案关闭。

## 自审五查记录

**第一轮（初稿）修掉**：(a)–(h) 计 8 项（G1 笔误 / 死断言 / 跨步变量 P-A·P-B / grep 自命中 / 文件计数 / D 编号时序 / 提交态 .config 覆写依据 / .packageinfo 占位）。
**第二轮（评审打回，13 条全采纳）落点**：P0-1→A10/A11·B10/B11 拆步与 TC_TOOLS_BAD/TC_BAD；P0-2→架构"配置注入点"重写+A12/B13 权威直接注入+种子减 2 行+全局约束 1 例外清单；P0-3→P-A/P-B 的 KD 直取+SUBLEVEL 断言；P0-4→A7/B7 version.date；P0-5→A14 BANNER/GCCSTR+全文管道复查；P0-6→T3 四段白名单/分母下限/tier_check+5.2 预登记+5.4 owner 确认；P1-7→双 job 并行+run_attempt+5.6 锚点重算+旧三条理由删除；P1-8→vmlinux.gz（A14/G1/布局/T3/5.7）+开放项 4 关闭；P1-9→A8 三断言+P-A gcc 串断言+A9 DL_BAD+开放项 2 关闭；P1-10→G5 改 ≥120+config_m_count 观测（A15）；P2-11→钉点段与 flags 表 KERNELRELEASE 理由更正；P2-12→T2 骨架段沿用写法理由+开放项 6；P2-13→开放项清单重排。

**第三轮（2026-12-19 执行会话预检 + decision-critic 定向审计 + code-planner 作者核对，E1–E11 共 37 处）落点**：E1 A3 自命中→文案去连续字面量；E2 门禁步 KO_N 就地定义；E3 PyYAML 显式安装、YAML 解析移 A4 末；E4 M_COUNT 改 awk 计数；E5 P-B 补 KD/SUBLEVEL 断言；E6 BANNER 无命中带标签退出；E7 perl 引号改 shift 传参；E8 B16 补 OUT 说明；E9 模块同口径归一化（A14/B15 两变体包、产物 9→11、T3(c) 比对基准改主变体、JSON 补 `noks_compare`/`raw_inventory`/`integrity`、5.6/5.7 同步）；E10 REVISION 钉点（A7/B7 写 `version` + getver 即时断言、P-A/P-B 断言收紧为原厂 REVISION、依据句按 getver.sh 原文改写）；E11 文档一致性（架构图同步、自审五查第 3 条文件数、本记录）。复核工具（存 `G:\dev\ax5-tools\docs\design\v20\tools\`，不入公开仓）：`apply_plan_errata.py`（逐处命中数守卫）、`verify_errata.py`（先红后绿实证）、`check_workflow.py`（工作流与计划脚本逐行逐序比对 + 自测）。

1. **规格覆盖**：DEC-07 五条决议逐条映射（GH Actions=T2；U-Boot 不动=无 U-Boot 操作；mtd20 不入本计划；双树钉点=A6/B6/B12；执行纪律=铁律段）。任务书 T1–T5 全覆盖；硬约束 1–9 逐条落位；DEC-06 HR1（注入失真）→ 权威直接注入；HR2（阈值与失败出口写死）→ 预登记档+5.4 owner 确认+失败出口（判异源→重新选树复议）。
2. **步骤扫描**：无 TBD/"处理边界情况"死行；每步一动作一判据。第二轮修掉：(i) glue 依赖链失真 → 工具链拆步；(ii) env 钩子注入失真 → 权威直接注入，env/kernel-config 与 .packageinfo 删除；(iii) KD 软链误判 → 直取实体+SUBLEVEL 断言；(iv) SOURCE_DATE_EPOCH 被 toplevel 重算 → version.date 钉点；(v) SIGPIPE → BANNER 直读 grep -o、GCCSTR 参数展开，全文复查无其它 `| head`/`| grep -m1`（grep -v / cut / sha256sum / sort / tee / modinfo 均读全量输入或直读文件，无提前退出消费端）；(vi) G0 口径 → 预登记档+四段白名单+分母下限；(vii) 失败域 → 双 job+run_attempt；(viii) vmlinux.gz；(ix) 工具链三断言+gcc 串+DL_BAD；(x) G5 改 ≥120+观测。
3. **类型一致**：T2 产物 11 文件布局（vmlinux→vmlinux.gz；第三轮勘误 E9 由 9 改 11）== T3 `--rebuilt` 契约 == 5.7 对账清单；T3/T4 接口行 == 5.8 调用命令；门禁退出码族与 5.6 红跑定位一致；G3 三段子串 == T3 banner 必等三段（①②④）；FIT 冻结序维持实测序（data 第二位）；KERNELRELEASE 依据已更正。
4. **未覆盖输入**：归档件缺失 → T3/T4 exit 2 / skipUnless（3.7/4.4）；归档 md5 不符 → 1.2 三试即停；树 B .git → 双保险；ELF NOBITS 无文件映像 → T3 (c) 不计；QSDK 顶层 defconfig 已知非零 rc → 记录 rc+内容门禁；SOURCE_DATE_EPOCH 被 glue 重算 → version.date（A7）；matched<100 → denominator_low 标记（T3 (c)/3.4）；僵尸 run → 5.6 +10min 分支；GitHub 500 → 5.3 代理线分支；artifact 缺失但 job 绿 → 5.7 对账红；单 job 红一树绿 → 5.6 分支处理。
5. **比例**：双 job 各 17–18 步（B1–B5 复用 A1–A5 骨架）+ PC 侧 12 步；单步最长为机器构建步（A11/B11 工具链 25–40 分钟，已标盯点换算，总墙钟锚 60–95 分钟）；工具代码量预估 compare_build ≈ 450 行、build_fit ≈ 250 行、测试各 ≈ 220 行，与任务量级匹配。
