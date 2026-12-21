# 决策日志（AX5 战役）

> 归档规则：owner 拍板 / [PROXY-DECISION] 代决逐条入账；被驳回的代决标 [REVOKED] 保留原文。
> 前史（D-20261211-01…03 等，含物理内存账修正与 LibWrt 死刑）存于原战役工作区决策日志，原工作区已清，条文以 sess_05e52718 汇总为索引。

---

## D-20261215-01 [拍板] V17+ 迭代主线 = CI 线 + 三道门禁，不建本地内核快速线

- **日期：** 2026-12-15 晚（owner 经 AskUserQuestion 三选项呈报后拍板）
- **内容：** 坏 DTB / 配置类错误由 CI 门禁（DTB 静态门 + 内核符号门 + 镜像体积门）拦截；接受单轮 CI 周期仍 ~1h 的代价，换取零搭建成本、本轮即可用。本地 buildroot 快速线（分钟级验证、数小时搭建 + 数 GB 磁盘）不建。
- **后果接受：** 单轮迭代周期维持 50–75 分钟；门禁有效性必须用 v16 坏镜像（红）与 v15 好镜像（绿）双向回放验证。
- **执行落点：** plans/2026-12-15-v17-提效提准计划.md 任务 1。

## D-20261215-02 [拍板] 战役知识固化落盘仓库 docs/

- **日期：** 2026-12-15 晚（owner 经 AskUserQuestion 拍板）
- **内容：** 提效提准计划 + 坑位百科（八阶段全量）+ preflight checklist 三件落 `docs/`，交接文档只引用不复述，根治交接快照过时。
- **落点实况：** 本地无原 ax5 项目目录（原 draft 工作区已清）；仓库经 `gh api` tarball 克隆至 `G:\dev\ax5-openwrt-build`（git 直连与 10808 代理均 schannel 握手失败，gh api 通道正常）。三件已写入：
  - `docs/plans/2026-12-15-v17-提效提准计划.md`
  - `docs/坑位百科.md`
  - `docs/preflight-checklist.md`
- **后续：** 文件未 commit；owner 审后按提交五步入库。

## D-20261215-03 [拍板] v17 构建监视由计划会话接管（限时）

- **日期：** 2026-12-15 21:29 起（owner 经 AskUserQuestion 拍板）
- **内容：** run 49545723996（v17，commit `beb8460`，20:59 点火）由制定提效计划的会话后台轮询接管（60s 间隔）；完成后核 artifact 实体并按 preflight 投递决策树走。
- **时效：** 仅覆盖 v17 这一轮。后台监控不跨会话存活——任何后续会话接手时按 preflight 第 0 节自行核实 run 状态，不得引用本条假定仍有人盯。

## D-20261215-04 [拍板] v18 = 上游 512m 四段 override（Q6 85M→55M），撤 delete-node，NSS 不动

- **日期：** 2026-12-15 22:2x（owner 经 AskUserQuestion 呈报三选项后拍板）
- **背景：** v17（run 49545723996）判红，尸检实锤：`/delete-node/ &nss_region;` 留下 `nss-common`（ipq6018-nss.dtsi:19 `memory-region = <&nss_region>`，全树唯一引用）悬空引用 → dtc `phandle_references` 拒编译 → `image-ipq6018-ax5.dtb` Error 2 → 42KB 空壳 artifact，门禁正确判红。
- **内容：** ax5.dts 尾部追加 &rpm_msg_ram/&tz/&smem_region/&q6_region 四段 override（值逐字取自上游 ipq6018-512m.dtsi；实改仅 q6 85M→55M，tz/smem/rpm 与基线同值为对齐上游）；NSS 全不动（NSS 固件 load-addr 0x40000000 硬编码，动它威胁有线网）。可用内存 96→约126MB。同卡捆绑任务 1 门禁加严（不碰固件内容）。
- **证据：** 基线/512m/xiaomi/nss 四份 dts(i) 逐文件核对（9eb5f5c + torvalds v6.6）；上游 jdc-ax1800-pro 同 SoC 同布局 NSS/有线/ath11k 全活；v16 验尸「85M 布局也挂→毒源是双 include 非尺寸」。
- **执行通道：** git 四路 TLS 全断后 owner 切节点恢复 git；token 已补 workflow scope（兜底双通道）。
- **落点：** build.yml v18 commit；push 触发器点火（docs/** 例外不触发）。

## D-20261215-05 [owner 指令] 无人值守模式：插拔类物理操作全部冻结（2026-12-15 22:3x 起）

- **内容：** owner 宣告进入无人值守，任何插拔（断电重插、串口探针/FT232 重插、USB 重插、按 RESET）不再实现。
- **行动边界：** CI 线（构建/门禁/诊断/单变量迭代 commit）无人可跑；**投递线全部冻结**——刷写、U-Boot 串口传输、盒子断电重启，一律等到 owner 回归的有岗会话执行。
- **今晚收口线改为：** 门禁全绿的真镜像落库 + artifact 落地核验（体积/md5）+ 传输几何按镜像字节数预计算 + 有岗会话投递包就绪。验收四条（phy/无 -12/-110/双频可连/端到端）需在岗执行，顺延。
- **自动迭代授权：** owner 缺位期间按四门代决（[PROXY-DECISION] 逐条标注）：仅限 CI 层单变量修复，且根因必须无歧义；无歧义修复用尽或连败两轮即停，把分析留给 owner。不可逆/物理动作永不代决。

## D-20261215-06 [PROXY-DECISION] v18 判决修正 + v18b 仅修测量门（四门代决）

- **日期：** 2026-12-15 23:2x（owner 缺位，按 D-20261215-05 授权边界代决）
- **v18 判决（run 49563331432）修正：** 结论非「构建失败」——**Compile 绿、KCONF 绿、factory.ubi 13,631,488 字节（v15 同款真镜像身材）已在库**。判红是两道新门的测量 bug：① DTB 门 find 名漏 `image-` 前缀（build_dir 产物名 image-ipq6018-ax5.dtb）；② 镜像门 20MB 阈值误套「artifact 包」口径到 factory.ubi 本体（真实尺寸类 ~13.6MB，42KB 空壳由 10MB 阈值照旧拦截）。
- **代决内容（v18b）：** 仅修上述两处门代码，固件内容零改动。四门核验：owner 缺位 ✓（无人值守宣告在案）；根因无歧义 ✓（日志回显逐行定位）；方向一致 ✓（D-20261215-04/05 边界内）；无未决异议 ✓。计入「测量仪器修正」，不占两轮迭代败额度。
- **门禁有效性回验（双向）：** v17 坏源判红 ✓（run 49545723996 dtc 悬空引用拦截）；v18 真镜像被误杀暴露仪器误差 → 本轮即修正——测量门自身接受实战校准。

## D-20261216-01 [PROXY-DECISION] v18b2 修 DTB 卫兵自匹配（四门代决，仪器修正最后一处）

- **日期：** 2026-12-16 00:2x（owner 缺位，D-20261215-05 边界内）
- **v18b 判决（run 49574973487）修正：** 唯一失败 = DTB 防 include 卫兵裸 grep 文件名 `ipq6018-512m.dtsi`，抓到了 v18 追加注释里的同一字符串——**自匹配假阳**。该断言之前的内容断言全部通过：image DTB 恰 1、反编译成功、q6 基址 0x4ab00000 在、55M 在、85M 无、NSS 完好、xiaomi include 恰 1；镜像门亦绿（13.6MB > 10MB）。
- **代决内容（v18b2）：** 卫兵锚定 `#include "ipq6018-512m.dtsi"`（含 #include 语法定界，注释不可能命中）。固件内容零改动。
- **额度说明：** v18→v18b→v18b2 三轮均为测量仪器修正（找错名/错阈值/裸 grep），固件内容自 v18 起未变且逐断言实证正确。若 v18b2 仍红即停（仪器修正上限已到），留分析给 owner。

## D-20261216-02 [PROXY-DECISION] v18b2 正式绿证——CI 阶段收口（无人值守段完结）

- **日期：** 2026-12-16 01:1x（run 49588808469 concluded=success，owner 缺位期间）
- **判决：** 战役 CMA/512m 时代首个正式绿。三门全绿：KCONF_OK（内核 .config 含 CONFIG_DMA_CMA=y）+ DTB_OK（q6=55M verified, NSS intact, single-tree clean——反编译实断言）+ 镜像门（factory.ubi >10MB）；artifact 25,754,594B 真镜像级。
- **三轮仪器校准记录：** v18（run 49563331432）真镜像已产出但被误杀（find 名漏 image- 前缀 + 阈值口径错）；v18b（49574973487）DTB 卫兵自匹配假阳；v18b2 清零。固件内容自 v18（a45c770）起零改动——**512m 布局实质上从 v18 起就是对的**。
- **CI 阶段收口线达成（D-20261215-05 口径）：** 绿证镜像落库 ✓ / artifact 落地核验 ✓（v18 md5 47523178d7c41bf73035d48bab91b815 在台账，v18b2 本体落地中）/ 传输几何预计算 ✓（投递包）/ 有岗会话投递包就绪 ✓。
- **移交有岗会话：** 按 docs/投递包-2026-12-15-v18.md 执行；验收四条需在岗，无人值守期间盒子未受任何物理接触。

## D-20261217-01 [拍板] v19 战役计划 v2 拍板——证据驱动三阶段案 + NSS 埋墙 + HRO-1 回应

- **日期：** 2026-12-17 上午（owner 经 AskUserQuestion 拍板；接档会话 sess_630573f5 完成全史复盘后呈报）
- **背景：** v18b2 收官后验收③④卡在无线激活挂死 bug（Runs A–D 四重实证）。本会话复盘 V1–V16 台账 + v17→v18b2 CI 过程 + 12-16 救援全程 + 12-17 晨实验记录，完成盒子取证能力实机探测与 decision-critic 独立评议，整合出 v19 计划 v2。
- **拍板内容：**
  1. v19 计划 v2 批准：Phase 0 阶梯取证（主战，零重刷）→ Phase 1 取证构建（后备，不与修复捆绑）→ Phase 2 证据驱动单变量修复 → Phase 3 加严验收（≥3 次冷启动 + 真实客户端流量 soak ≥60min 默认服务态 + SAE 实测 + radio 常态化另拍板）。
  2. Phase 0 上限：≤60 分钟 owner 时间 / ≤3 次断电；暂不点火 CI（是否点 Phase 1 取证构建视 Phase 0 证据）。
  3. **NSS 方向埋墙**（owner：根据进度追踪多次导致系统崩溃卡死，已试过很多次）；复活条件 = 取证出现指向 NSS 的硬证据（panic trace / SysRq 转储含 NSS 符号），届时动作限构建层定向变量，不做活体 rmmod。
  4. HRO-1 四点回应：①采纳——`CONFIG_ATH11K_MEM_PROFILE_256M` 为死符号（config-built.txt 0 命中，seed-config 死行，审计项）；②复议后驳回——#26142 错配假设不成立，三重实证：钉点 `ipq6018-xiaomi.dtsi:237` 设 `qcom,ath11k-fw-memory-mode = <1>`（gh api 取证）+ live DT `soc@0/wifi@c000000` 属性在位 + dmesg「FW memory mode: 1」×4 轮探针；本机 = 55M q6 + mode 1 = #26142 修复后配对，「补 DTS 一行」候选作废；③采纳——wpad 实为 basic-mbedtls 2024.03.09~695277a5-r1（opkg 实证），seed-config 的 wpad-openssl 意图未进构建（配置意图泄漏，审计项；SAE 能力 Phase 3 实测）；④采纳——无 STACKTRACE 下 SysRq-t/w 拿不到调用栈、BREAK 换手丢捕获窗口，改盒内 wd.sh 看守 + /proc/sysrq-trigger 方案。
- **关键新证据（serial.log 考古）：** Run B 挂死进程还原——09:37:26 `uci 启用双频+wifi up` → 09:37:39 phy0-ap0 FORWARDING（激活成功）→ 09:37:57 加 .9 别名 → 09:38:01 串口残字符 → 30s 静默 → 09:38:31 watchdog0 pretimeout → 硬复位（零 panic 打印）→ PBL→SBL1→U-Boot 完整恢复。失败两深度确立（B=硬挂 WDT 救 / C,D=软挂 netifd 阻塞）；.9 别名 = 加速因子嫌疑非必要条件；本机暖复位不卡 SBL1（#24601 预警降级为 fallback 规则）。
- **候选池 v2（Phase 2，证据驱动排序）：** ① backport/ath11k 驱动更新（置顶——模块为 backport v6.6.15-base + 2024-04 pin 补丁）② hostapd/wpad 配置层 ③ 内存账（挂死前内存衰减则启用；cma= 来源待核，若在 env 则 fw_setenv 零重刷）④ firmware 版本（上游无替代版本，末位）⑤ 内核点位（最低——评议调研 6.6.y 无 vdev 激活挂死直接对应修复）⑥ NSS（埋墙）。
- **后果接受：** owner 时间盒 ≤60min/断电 ≤3 次，超限停手汇报转 Phase 1；每次复现挂死消耗一次断电循环；Phase 1 取证构建清单 = STACKTRACE（必选）+ SOFT/HARDLOCKUP_DETECTOR + WQ_WATCHDOG + kmod-ath11k-debug/dyndbg + KCONF 门禁同步（PSTORE_RAM 因 DTB/内存账代价单独论证，不默认纳入）。

## D-20261217-02 [拍板] v19a 点火——q6 40M + fw-memory-mode=2 DTB 单变量（+15MB headroom）

- **日期：** 2026-12-17 12:06（owner 经 AskUserQuestion 拍板「立即点火」）
- **背景：** Phase 0 取证定案无线挂死根因 = 内存耗尽轴（D-20261217-01 + serial.log 完整取证）：ath11k 探针耗 ~72-74MB（SUnreclaim slab 25-31MB + CMA 已用 12.5MB + 内核结构，用户态 RSS <2MB）→ 停服务后 available 85-88MB 跌至 ~14MB < DMA min 水位 16MB → OOM 风暴 → 硬挂 → WDT 复位。face(b) ×2 受控复现（AP 激活后 53-87s 死亡；完整 OOM 记录：logd unix_stream_connect 触发，受害者 rpcd，页缓存归零 227 页）。双 radio 激活更脆（C/D 挂死在激活期），单 radio 激活 2/2 成功后仍内存死。
- **拍板内容：** v19a = 单 DTB 变量：`&q6_region` 0x03700000→0x02800000（上游 ipq6018-256m.dtsi 原值，基址 0x4ab00000 不变，40M 止于 0x4d300000 与 etr/m3 区无碰撞）+ `&wifi` 追加 `qcom,ath11k-fw-memory-mode = <2>`（cmiot/256M 板实证配对，覆盖 xiaomi.dtsi:237 的 <1>）→ +15MB headroom（探针后 ~29MB，脱离 16MB 死亡带）。DTB 门禁断言同步（40M 在/55M 无/85M 无/mode=2 在 + 源级 mode-2 卫兵）。NSS 不动（D-20261215-04）；256m 布局的 nss_region 8M（再 +8MB）列为后备杠杆需另行拍板。
- **后果接受：** CI ~1h 无人值守；投递走 sysupgrade 网络路（小文件探针并行验证中，全链路待干净重启态验证）；若 v19a 上机仍挂 → 下一杠杆优先序 = 水位线旋钮（运行时 sysctl=16384 ≠ bootargs 6144，来源待查，零重刷）→ nss 8M → consumption 侧 instrumented；验收复测 = 探针 → 单 radio AP → ≥60min 稳定 + 双频 sae-mixed。
- **并行取证（不阻塞 CI）：** 水位线旋钮实测、/sys/kernel/slab（255 cache，SLUB sysfs 可用）31MB 分解、投递探针。

## D-20261217-03 [战果归档] v19a 绿证 + 刷入 + 上机验证 + ④自证——无线激活挂死 bug 结构性修复达成

- **日期：** 2026-12-17 14:00（执行归档；决策依据 D-20261217-02）
- **CI 绿证：** run 49973770271（commit 94b3784，12:12 点火 → 13:15 success，63min）。产物：factory.ubi 13,631,488B md5 `f8ee9382099c7f633d1d2a256b7e357c`；sysupgrade.bin 12,892,947B md5 `97f6aa7c115e90d82cdbbf112b709594`；sha256sums 双 OK；落地 `G:\dev\ax5-artifacts\v19a\`。
- **投递通道重构实证：** 盒子 Linux 态网络可达（Run B 实证延续）→ ssh key（ed25519 campaign 专用）+ cat 管道投递 12.9MB 分钟级完成，md5 两端一致；scp 死路（盒端无 scp 二进制/SFTP 子系统）；4.5h 串口 mm 流降级为 U-Boot 态 fallback。
- **刷入：** uci 关双频 → reboot 干净态 → ssh 管道投递 → md5 门 → `sysupgrade -T` RC=0 → `sysupgrade -n`（子 shell 后台发射，ssh 断连为预期）。一次成功。
- **上机验证全绿：** ① Memory 150912K/262144K（v18b2=135584K，**+15328K 结构铁证**）、reserved 86656K、MemTotal 177088K、CMA 基址迁移 0x4e000000；② 探针 **FW memory mode: 2**（mode-2 落地铁证）+ phy0/phy1 + **零 -12/-110**（验收①②在 v19a 延续）；③ 探针后 available **24MB**（v18b2 同期 14MB）> 16MB 水位地板——**无旋钮活路打开**；④ 双频 sae-mixed AP（OpenWrt 5G HE80 + OpenWrt-24G 2.4G HE20，口令 OpenWrt-ax5-v19）**无旋钮上线成功**（AP-ENABLED ×2，激活后 available 20.8MB > 地板）；⑤ 全服务态（DHCP/LuCI/NTP）available 23.4MB，soak 9min+ 零 OOM/零 WDT（v18b2 同配置 53-87s 必死）。
- **④ PC 端到端自证：** ping .9 0ms + LuCI 登录通过（盒日志实锤：`luci: accepted login on / for root from 192.168.100.242`；GET 403 为 LuCI 登录页状态码怪癖，POST 302 + 内容渲染正常）。
- **旋钮角色更新：** v19a 下旋钮（min_free_kbytes=8192）从「修复」降级为「全服务态余量保险」——双频无旋钮已高于地板；全服务+双频态建议保留旋钮垫底。持久化方案（init 脚本）待 owner 对「radio 常态化」拍板后落地。
- **待办：** ③ owner 手机双频连接验收（DHCP 已恢复，自动获取）；长 soak（+20min 哨兵在挂）；收尾归档（坑位百科增补 + 接档文档更新 + 旋钮持久化）。

## D-20261219-01 [PROXY-DECISION] v20 立项——双树 QSDK 5.4.213 内核零增量复刻（G0 候选阈值档预登记；计划放行为代决，待 owner 追认）

- **日期：** 2026-12-19 午后（计划放行 = owner 缺位期间 decision-proxy 四门代决，见 ax5-tools `docs/decision-log.md` DEC-20261219-09；push / G0 档确认 / 点火三项**未代决**，待 owner 明示）
- **背景：** 路线 A（QSDK 5.4.213 外科手术重建）立项；owner 拍板执行参数（ax5-tools DEC-20261219-07：构建环境 = GitHub Actions；两树并行零增量复刻；U-Boot 不动；测试载体 = mtd20 但上机不在本计划）；v20 实施计划评议打回后修订稿复审通过（DEC-20261219-08），执行会话预检 + 评议补入勘误 E1–E11（37 处，计划文末"自审五查记录·第三轮"在案）。本阶段止于"G0 保真数据报告"——不碰盒子、U-Boot 保持原样；mtd20 上机、收益内核、用重建 Image 打 FIT 属后续计划。
- **内容（以 `docs/plans/2026-12-19-v20-qsdk-kernel-replication.md` 为准）：**
  1. 双树钉点：树 A = `xmb505/ax5-32bit-wrt` @ `Redmi-AX5` 提交 `fa6134e5c4a373a95e6da603adb35f34ae11b14e`（含 `qca/src/linux-5.4` = 5.4.213 与 gcc 7.5.0 / musl 工具链配方）；树 B = `CodeLinaro-mirror/qsdk_oss_kernel_linux-ipq-5.4` @ `NHSS.QSDK.12.2` 提交 `d4b74ee3b5f65dcd6f26797eab957846ab03b3ad`（内核源码）。两 job（`tree-a` / `tree-b`）并行、互不依赖，各自用树 A 克隆件自建工具链。
  2. 配置注入 = 权威直接注入：`touch .scmversion` → 归档 config（`kernel/phase0/kernel-config.txt`，md5 `37109a0fd17168b53157baf1bf74c5cc`，4730 行 / 121,955 字节）逐字节覆写内核 `.config` → 内核自身 make 跑 `olddefconfig` → `Image modules`；不经过 OpenWrt glue 内核配置管线（防 `CONFIG_KERNEL_*` 默认值翻写归档 config）。
  3. 可复现性钉点：`SOURCE_DATE_EPOCH=1712832132`；`KBUILD_BUILD_USER=mosheng`；`KBUILD_BUILD_HOST=mosheng`；`KBUILD_BUILD_VERSION=0`；`KBUILD_BUILD_TIMESTAMP="Thu Apr 11 10:42:12 2024"`；`KERNELRELEASE=5.4.213`；树 A 顶层 `version.date=1712832132` 与 `version=r0-76823685b`（钉 gcc pkgversion 与 banner 第③段）。
  4. 门禁清单：CI 侧 G1–G6（G1 产物齐 / G2 内核版本 / G3 banner 三段子串 / G4 vermagic / G5 模块数 ≥120 / G6 config 编译器锚），公共序言另断言内核树 SUBLEVEL、工具链目录与 gcc 版本串（含原厂 REVISION）；失败族 PIN_BAD / DEFCONF_BAD / TC_TOOLS_BAD / TC_BAD / KD_BAD / CFG_MD5_BAD / DL_BAD / TS_BAD / SELF_CHECK_BAD / RSTRIP_BAD / REV_BAD / G1–G6。产物布局 11 文件：Image、vmlinux.gz、config-final.txt、System.map、Module.symvers、modules.tar.gz、modules-rstrip.tar.gz、modules-rstrip-noks.tar.gz、ko-list.txt、summary.txt、build-log.tar.gz。
  5. 模块比对口径：原厂归档 .ko 是 OpenWrt rstrip（`scripts/strip-kmod.sh`）处理后的安装态模块，比对基准 = 重建侧经同一脚本归一化的主变体包 `modules-rstrip.tar.gz`（`KEEP_SYMBOLS=1`）；原样包与副变体包只出对照数据，不进判定。
- **G0 候选阈值档（预登记；点火前须 owner 确认，未确认不点火）：**
  - 模块：树内同名模块逐字节一致率 ≥95%（分母 = matched 同名树内模块数，且 matched ≥100）
  - config：值差（剔除探测型）≤20；archive_only / rebuilt_only（剔除探测型）各 ≤10
  - Image：字节数差 ≤8B；去除 banner 行后的可打印字符串差集 = 0
  - banner：段①②④逐字相等；仅段③ OpenWrt GCC 7.5.0 r0-[0-9a-f]+ 允许不同
  - 失败出口：任一项低于档 = 判"异源" → 该树否决 → 重新选树复议（ax5-tools DEC-20261219-06 D1）
  - 比对工具只出分项布尔 `g0_tier_check`（七项），汇总 PASS / FAIL 判定权在落档与 owner。
- **后果接受：** 计划放行为代决，owner 事后驳回优先（驳回 = 回滚本地提交，远端无变更）；CI 仓 push 与工作流点火均停在 owner 明示门前；首跑单次墙钟 60–95 分钟；一树红一树绿时绿树数据照收，红树走尸检。
- **v 号：** v20（DEC-20261219-07 暂定，owner 可改；只影响 commit message 与 artifact 名前缀）。
- **Refs：** ax5-tools `docs/decision-log.md` DEC-20261219-06 / 07 / 08 / 09 / 10；`docs/plans/2026-12-19-v20-qsdk-kernel-replication.md`。
- **owner 追认与拍板（2026-12-19 17:5x，经 AskUserQuestion 两批逐项选择；全文见 ax5-tools DEC-20261219-10）：**
  - **追认**：DEC-20261219-09 代决全部追认，连同代决之后的两处改动（计划 3 处文档勘误；比对工具 banner 段③收紧为"仅 REVISION 允许不同"并计入 `banner_three_segments_equal`、损坏输入 fail-closed，提交 `45ace83`）；v 号定为 v20。本条标题中的 [PROXY-DECISION] 自此视同 owner 拍板。
  - **G0 阈值档**：确认**预登记档**（上文全文，含"段③仅 REVISION 可不同"）；`config_same_ratio` 维持计划公式（分母含探测型，完美复刻 = 0.9983）。点火硬前置已满足。
  - **push**：授权把本地提交 push 到公开仓 main（执行会话在第四笔提交后执行）。
  - **点火**：owner 选"本会话只 push；点火由新会话执行"——接档会话在 push 复核通过后直接点火，无需再问。
  - **固件入仓新规**：「固件允许保留在公开仓留痕」，范围 = 仅 v20 重建产物：每树 11 文件中 9 件入 `artifacts/v20/<run_id>/tree-<a|b>/`；`vmlinux.gz` 与 `modules.tar.gz`（预计超 GitHub 单文件 100MB 限制）只入 sha256、文件留 PC；单文件 ≥50MB 的不入仓；原厂件、历次固件镜像、含凭据的敏感件（如 `mtd20-full.bin`）不入仓。
  - **G4 门禁**：首跑维持现状（vermagic"至少 1 个相符"即过），数据出来后再定。

- **run 1 失败与根因修正（2026-12-19；会话 B 排查；修正与本补记同笔提交）：**
  - **症状**：run `50476374967`（attempt 1，18:29 点火）双树于 ~4 分钟同红于 `A8/B8 Seed config` 步，失败族 `DEFCONF_BAD` 同签名——系统性，非单树构建问题。
  - **根因**：A8/B8 五条 DEFCONF 断言之第 4 条 `CONFIG_GCC_USE_VERSION_7=y` 引用顶层 .config 不存在的符号。地面真值 = xmb505 `Redmi-AX5` @ `fa6134e5` 提交态 .config（282,014B/7,220 行）：顶层 gcc 版本符号为字符串形态 `CONFIG_GCC_VERSION="7.5.0"`，`GCC_USE_VERSION_7` 全文零命中；其余四断言（TARGET_ipq60xx_ipq60xx_32 / TARGET_SUBTARGET="ipq60xx_32" / USE_MUSL=y / ARCH="arm"）地面真值均在且有效，失败 run 的 grep 顺序执行（①②③过、④红）佐证。计划原依据「gcc/Config.in 默认 GCC_USE_VERSION_7，评议核实」系把内核层数字形态误推成顶层布尔形态——归档 config 的 G6 锚 `CONFIG_GCC_VERSION=70500`（数字）真实有效（归档实证），顶层 .config 却用字符串形态 `"7.5.0"`，两层同名根异形态。
  - **修正（单变量）**：工作流 A8/B8 两处断言改为 `grep -qx 'CONFIG_GCC_VERSION="7\.5\.0"'`；计划 A8 三处同步（断言/依据/已关闭项注记）。G6 内核层锚（CONFIG_CC_IS_GCC=y / CONFIG_GCC_VERSION=70500）归档实证有效零改动；其余四断言地面真值核对有效零改动。
  - **后续**：本修正本地提交；push 与 run 2 再点火须 owner 明示（红线）。run 2 若同签名再红触发计划 5.12 两连败即停。

## D-20261219-02 [尸检勘误] v20 run 2 双树红尸检——树 A = staging 旧 OpenSSL 头遮蔽致 extract-cert 链接失败；树 B = G4 门禁串 VM_TARGET 缺尾空格（仪器勘误）；勘误包随本条目提交

- **日期：** 2026-12-19 深夜（run 2 终态 22:40 → 尸检收口；会话 C；owner 呈报未应答，勘误 = 主模型直做依 DEC-11 先例，push/run 3 仍停 owner 明示门）
- **run 2：** run `50497669076`（attempt 1，headSha=`805c12a`，22:15 点火）双树 ~25min 红：Tree B `B16 Gates` exit 1（`G4_BAD: vermagic 0/148`）、Tree A `A13 Build Image + modules` exit 2（`scripts/extract-cert` 链接失败：`undefined reference to OPENSSL_add_all_algorithms_noconf / ERR_load_crypto_strings`）。签名与 run 1（DEFCONF_BAD）不同、两树互异 → 计划 5.12「同签名两连败」即停未触发。run 1 修正实证有效（双树过 A8/B8 种子断言进入深度构建）。
- **树 A 根因（锁定——构建日志+机制链实证）：** `CONFIG_SYSTEM_TRUSTED_KEYRING=y`（归档 config 4421 行）→ scripts/Makefile:25 令 extract-cert 为两树必建 hostprog；A13 `HOSTCFLAGS` 含 `-I$PWD/openwrt-a/staging_dir/host/include` → staging 旧 OpenSSL 头遮蔽系统头（runner ubuntu-22.04 = OpenSSL 3.0.2，两符号 3.0 已移除）→ extract-cert.c 的 1.x 时代 API 编译成遗留函数引用 → `CRYPTO_LIBS`（pkg-config/-lcrypto → 系统 3.x）链接 undefined。**树 B 构建日志实证**：B14 同 config 门、无 `-I`，`HOSTCC scripts/extract-cert` 构建成功仅余 OpenSSL 3.0 弃用警告——A/B 唯一实质差异 = `-I` 行；A13 另行的 `HOST_LOADLIBES` = 死变量（全构建系统零消费者，实证检索）。定性 = 构建环境适配（宿主环境漂移），零源码改动。
- **树 B 根因（锁定——字节级）：G4 门禁串勘误，非保真问题。** 生产原厂 .ko（rom-tree/extracted arptable_filter.ko）原始 .modinfo 字节 = `vermagic=5.4.213 SMP preempt mod_unload ARMv7 p2v8 \x00`（含尾空格；DEC-04 记录的目标串已修剪）；workflow 门禁 VM_TARGET（两处）无尾空格（字节实证）。树 B 实测 .ko（modules-rstrip 两取样）vermagic 字节与生产逐字节一致；config-final 锚 ARM_PATCH_PHYS_VIRT=y / CPU_32v7=y / THUMB2 未设 → vermagic 宏链必产 "p2v8 "（宏自带尾空格）→ VM_TARGET 对一切忠实复刻必 0/N = 测量仪器缺陷（v18b/v18b2 仪器修正先例，不占败额度）。树 B run 2 数据其余全绿（G1/G2/G3/G6 过、ko_count=148、config_m_count=147），为有效复刻证据。
- **勘误包（本提交，单变量 ×2，零源码/零 config/零 G0 阈值档改动）：** ① A13 host flags 对齐 B14 已证形态（删 `-I…staging_dir/host/include`、删死变量 HOST_LOADLIBES 行）；② VM_TARGET 尾空格勘误（workflow 两处 + 计划一处，同逻辑）。G4 门禁语义不变（仍 ≥1 相符）。计划同步 6 处（flags 表两行、A13 脚本块两行、B14 说明、D 编号顺延 ×3）。
- **编号注记：** 本条占用 D-20261219-02；计划 5.9 原 G0 数据归档条目编号顺延为 **D-20261219-03**（计划文本已随本提交同步）。
- **run 2 产物处置：** Tree B 106MB 产物（11 件全，summary.txt sha256 全记录）+ Tree A 空壳产物（build-log 四日志）留 PC `G:\dev\ax5-tools\v20-rebuild\2026-12-19\run50497669076\`，**不入仓**（官方 G0 数据待 run 3 绿产物走 5.7–5.9b）。早期 G0 信号（非官方，择树参考）：树 B Image=7,932,288B vs 生产 7,935,488B → 差 −3,200B 超 ≤8B 档；ko_count=148 vs 生产 154。
- **verify：** 树 B 产物字节级核验（build-log extract-cert 成功痕迹、config-final 十锚、.ko vermagic 字节与生产一致）；YAML 解析过；check_workflow CHECK_PASS（selftest 18/18）；unittest 23 项 OK 零跳过；凭据扫描零命中（五形态模式）；生产/树 B .ko vermagic 字节对照一致。
- **Refs：** ax5-tools `docs/decision-log.md` DEC-20261219-13（尸检主记录）；D-20261219-01（run 1 补记）；run `50497669076`；commit `805c12a`。

## D-20261219-03 [G0 数据归档] v20 run 3 双树全绿——G0 保真比对归档：双树三项保真档全低于档 = 异源判定（失败出口：否决 → 重新选树复议，owner 5.11 追认）；报告+入仓+第二笔提交同批

- **日期：** 2026-12-20 凌晨（run 3 绿证 2026-12-19 23:56；ID 续 12-19 战役序列 = 计划 5.9 预登记锚，落档时间跨午夜）
- **run 3：** `50504110123`（attempt 1，headSha=`4e3d53f`，23:19 点火）双树全绿 36min18s——D-20261219-02 两处勘误同 run 实证生效（树 A 过 A13 = extract-cert 链接修复；树 B 过 B16 Gates = VM_TARGET 尾空格勘误）。
- **5.7 对账（PASS）：** 双树产物经代理线取回 PC `v20-rebuild/2026-12-19/tree-a|tree-b`（包 106,028,032B / 106,036,006B）；本地重算 sha256 与 summary.txt 逐行对账 = **全一致**（含 vmlinux.gz 解压 sha：tree-a 解压 124,253,020B / tree-b 124,275,128B），11/11 文件齐 ×2 树。
- **5.8 比对（compare_build.py ×2，REPORT_OK）：** g0_tier_check 七项双树一致——✓：matched_ge_100（131）/ config_diff_le_20（1）/ only_sets_le_10（A: 2·1，B: 3·3）/ banner_three_segments_equal（段③两侧同为 r0-76823685b 形态，violations 无）；✗：**module_rate_ge_95（0/131 = 0.0%）/ image_size_diff_le_8（A: −3,328B，B: −3,200B）/ nonbanner_string_diff_eq_0（A: 95/62，B: 67/79）**。
  - config：same_ratio A=0.9972（value_diff 1 = CONFIG_PLUGIN_HOSTCC "g++"→""；archive_only 2 = GCC_PLUGINS/QCOM_SOC_NETSTANDBY；rebuilt_only 1 = QTI_HW_KEY）、B=0.9964（archive_only 3 = DIAG_MHI/DIAG_OVER_PCIE/GCC_PLUGINS；rebuilt_only 3 = QCOM_QDSS_BRIDGE/QTI_HW_KEY/USB_QCOM_KS_BRIDGE）。
  - 模块（**双树统计完全相同**）：matched=131、all_equal=0、non_code_only=61（代码节逐字节一致，仅 .rel.*/.strtab/.symtab 层差异）、code_diff=70、archive_only=23、rebuilt_only=14。
- **判定（落档侧，按预登记档失败出口）：** 三项保真档（模块 ≥95% / Image ≤8B / 字符串差集 = 0）双树全低于档 → **双树异源** → 按 DEC-20261219-06 D1 失败出口：该树否决 → 重新选树复议（owner 5.11 议；追认/调整权在 owner）。
- **系统性信号（供复议）：** ①双树模块统计完全相同 + 双树 Image 仅差 128B → 两镜像树（xmb505 vendor 镜像 vs CodeLinaro OSS）源码近同；②61/131 模块代码节与生产逐字节一致（编译产物层同构）→ 差异集中于链接器/归一化层（.rel/.symtab/.strtab）+ 70 模块代码差 + Image ~3.2KB 系统性短缺 + 生产独有字符串族（PLL_MODE/PCIe license/TZ-NONCE/SoC Binding 等）→ **疑似重建环境侧系统性缺口**（Nwrt glue 标志/归一化口径/工具链构建差异）——单独重新选树未必能过 G0，建议先诊断轮（取样解剖 0% 一致率性质）再定选树方向。
- **入仓（5.9b，owner 新规）：** `artifacts/v20/50504110123/tree-a|tree-b/` = 每树 9 件（Image、config-final.txt、System.map、Module.symvers、modules-rstrip.tar.gz、modules-rstrip-noks.tar.gz、ko-list.txt、summary.txt、build-log.tar.gz），合计 25MB；逐件 cmp 与源字节一致 + sha256 与 summary.txt 对账（5.7 已核）；vmlinux.gz（67.7MB×2）/modules.tar.gz（32MB×2）只入 sha256 记于 summary.txt、文件留 PC；无单件 ≥50MB。
- **报告：** `docs/kernel-replication-v20-tree-a.md` / `-tree-b.md` = 比对工具全报告 + 落档判定节（预登记档逐项判定 + 失败出口判定 + 数据注记）。
- **verify：** 5.7 对账 PASS（双树 11/11 + sha 全一致）+ REPORT_OK ×2 + 入仓 cmp 全字节一致 + 凭据扫描 50 命中人工复核清零（全为内核构建词汇——网络栈符号名 26 / 配置注释 2 / 符号名 22，词表对账 26+2+22=50 闭合；凭证形态模式零命中）+ run 3 双 job success（门禁 fail-closed 设计 = GATES_PASS a/b）。
- **Refs：** ax5-tools DEC-20261219-13（尸检+补记1/2）、DEC-20261220-01（战役侧收口落档）；D-20261219-01/02；run `50504110123`；commit `4e3d53f`。

## D-20261220-04 [记录批] v20 G0 异源追认与源码差定性——诊断轮/深挖轮结果 + D-03 性质修正 + 异源追认记录 + compare_build.py 改进候选 + 收益内核立项记录（owner 拍板归并收益批同批提交）

- **日期：** 2026-12-20（会话 F 提交；内容 = 2026-12-19/20 诊断轮 + 深挖轮 + owner 追认，全记录见 ax5-tools `docs/decision-log.md` DEC-20261220-01 补记、DEC-20261220-02 补记1–9）
- **背景：** v20 run 3 双树全绿但 G0 三项保真档双树全低于档 = 异源判定（D-20261219-03）；owner 令诊断轮（Q1/Q2）→ 性质定性 → owner 追认 → 方向再议（进收益内核）。本条 = 该序列的 CI 仓侧记录，按 owner 拍板（ax5-tools DEC-20261220-02 补记9 Q4：D-04 归并收益批）与收益内核批次同批提交。
- **诊断轮结果（证据 10 件，ax5-tools `evidence/diag-round-20261220/`）：** ① ks 基线错配 = 伪影；② **环境同构实证**——60 模块同口径字节一致 = 编译器/链接器/剥离/工具链在生产与重建间完全等价（同源同果）→ D-20261219-03「疑似重建环境侧系统性缺口」假设**在模块层排除**；③ 性质修正 = **源码树分歧**（异源判定维持，待 owner 追认）。
- **深挖轮结果（证据 7 件，`evidence/deepdive-20261220/`）：** 权威基线修正 **matched 134 / all_equal 62（46.3%）/ differ 72**——NTFS 大小写伪影实锤（解包树 154 = Windows 合并产物；原厂 rom-tree.tar.gz 157 唯一大小写敏感名 = 权威源；3 对大小写冲突族 xt_DSCP/HL/TCPMSS）；差异定性 = **布局级**（72 差异中 71：符号/字符串面零差）；唯一源码面 = **cfg80211**（vendor patch：tree-a −972B 缺 patch / tree-b +84B 源级对齐——critic 三方 ELF 实证 exports 131 ⊇ prod 130）；tree-b 逐模块分歧新发现（4/72 模块两树字节异且符号翻转）。
- **owner 追认（DEC-20261220-02，三题应答）：** ① 异源判定**追认落定**（性质 = 源码树分歧）——D-20261219-03「待 owner 追认」注记随本条解除；② 方向 = **进收益内核**（近异源收益基接受）；③ push 门 = 暂不 push（随本批按补记9 Q4 归并拍板解除）。
- **compare_build.py 改进候选（不阻塞待决项）：** 大小写不敏感匹配改进（NTFS 大小写伪影对应面，3 模块覆盖缺口 3/148）；G5 阈值校准观测。届时再提。
- **收益内核立项：** 立项 cycle 完成（code-planner 起草 281 行 → 主审验收 PASS → decision-critic 三 HRO 全采纳 → 修订 311 行复验 PASS；计划全文 = ax5-tools `docs/design/v20/revenue-kernel-plan.md`，不入仓）；立项与放行详情见 D-20261220-05。
- **verify：** 诊断/深挖证据链 17 件固化 ax5-tools；四锚重算 RECAL_OK（2768/7297/1400/1368/5154）+ 清单对照 EXACT(2768)（revenue_gate.py --recompute-required；探针证据 `ax5-tools/probe/revenue-recalc-calibration/` 5 件）。
- **Refs：** ax5-tools DEC-20261220-01（补记 = 诊断轮）/ DEC-20261220-02（补记1–9 = 深挖轮/方向/立项/放行四题/残留三题+归并）；D-20261219-03（异源判定原记录）；run `50504110123`。

## D-20261220-05 [立项记录] 收益内核放行四题 + 残留三题 owner 应答——择树 tree-b / LZMA 主+KALLSYMS=y / ctl-a 保留 / 放行进 R1–R4；量化判据五条照准 / timeout=300 / 符号门采校准口径；R1–R3 产物随本批提交

- **日期：** 2026-12-20（会话 F）
- **放行四题（AskUserQuestion 单选，owner 在场；ax5-tools DEC-20261220-02 补记7）：** Q1 择树 = **tree-b**（critic 倾向 60% 采纳——cfg80211 源级对齐为唯一源码面证据；代价 = rev/ctl 双 job 母本机械替换 + 聚合 |Δ.text| 8064B 边缘 vendor 模块零消费方；tree-a 三条件不触发）；Q2 压缩主路线 = **LZMA 主 + KALLSYMS=y**（zImage(XZ) 备选预登记；§3.6 决策树首跑按分支-1 构建）；Q3 ctl-a 对照 job = **保留**（+~36 runner-min 计费分钟、双 job 并行非墙钟；单变量纯净 + 基线回归锚）；Q4 计划放行 = **放行进 R1–R4**（零盒子依赖）。择树两案并列证据全文预登记 = ax5-tools `revenue-kernel-plan.md` §2.1–2.4（含 critic 倾向与 tree-a 三条件）。
- **残留三题 + 归并题（补记9，推荐项全采纳）：** ①' §2.4 量化判据候选五条**照准落档**（WiFi 双频激活 100% / hostapd 连续存活 ≥48h / 真实客户端吞吐 ≥ 恢复后基线 90% / dmesg 零 cfg80211 Oops·WARN / 断流计数 ≤ 基线，72h 观察窗；服务 R5 矩阵第 4 项观察与失败出口复议）；②' DEFAULT_HUNG_TASK_TIMEOUT=**300** 终确认（delta 预登记值定稿，零文件改动）；③' 符号门判据②**采校准口径**——满足方 = rev vmlinux 行 ∪ 新 148 模块行 ∪ 树外 23 blob prod 导出（实测：字面口径对 13 个树外 blob 必红、1016 个 vendor 私有符号引用无满足方；树内 134 模块零红 = 反掩蔽理由字面口径下完整保留；校准口径实测 157/157 全绿；树外 23 = prod 157 − rebuild ko-list 148 实测集合；探针证据 `ax5-tools/probe/revenue-recalc-calibration/`）；④' D-04 批**归并收益批**（D-04+D-05 同批提交；R4.4 owner 门通过后一次 push 全量含 `6fbc40f` 快进——push/点火仍逐项 owner 明示，归并不豁免）。
- **R1–R3 产物（本批两笔 commit）：** ① `kernel/phase0/revenue-delta.txt`（11 行预登记逐字，sha256 `09ecd908…`）+ `kernel/tools/apply_revenue_delta.py`（§3.2 三形态规则+守护，DELTA_BAD 通道，--check）+ 测试（17 绿，含真归档重放 = 6 翻转+5 追加零多余行）+ `.github/workflows/kernel-replicate-revenue.yml`（ctl-b = tree-b 母本逐字复制 C1–C18 / log-c-* / v20ctl-tree-b；rev-b = R13 加法注入 + DELTA_PRE 11 锚前置 + G-REV 22 锚 + R15 双压缩度量（xz --format=lzma -c + --fix-lzma-header）+ summary 四新行 + R16 G5 收紧 ko148/m147 + G-VM 全匹配 + G-SIZE 双超才红；结构比对 CHECK_PASS 9 项）；② `kernel/phase0/revenue-required-symbols.txt`（四锚冻结件，sha256 `dd2d97fe…`）+ `kernel/tools/revenue_gate.py`（重算引擎 + 五功能门 + md/json 报告，GATE_OK/GATE_RED/MISSING/RECAL_BAD 通道）+ 测试（34 绿；全量 discover 80 绿）+ `build_fit.py`/`test_build_fit.py`（--compression {gzip,lzma,none} 默认逐字节兼容 + --fix-lzma-header；4.4 归档回填字节级全绿）。
- **执行校准落笔（tree-b 母本机械替换派生）：** ① job 命名 ctl-a/rev-a → **ctl-b/rev-b**（计划草拟为 tree-a 母本形态）；② 步骤重编号：树 B 克隆为独立步 → 注入=R13 / 构建=R14 / 收集=R15 / 门禁=R16（计划草拟 R12/R14/R15 编号 +1 平移）；③ 自检与 YAML 解析目标 = kernel-replicate-revenue.yml（kernel-replicate.yml 零修改，单变量）；④ 日志前缀 log-c-* / log-r-*；⑤ test_build_fit.py 修改 = FORMAT_ALONE 回解新测试落位（计划 §4.3 表未列，此处记账）；⑥ `workflow_dispatch:` 带尾冒号（无冒号 = PyYAML 多行 plain 标量陷阱，按母本口径修正）。
- **expected-diff 冻结件：** `revenue-delta-expected.txt` = 首跑校准生成（R4.8：rev vs ctl config-final 全量 diff 人工复核 → 冻结）；revenue_gate 未冻结拒判（执行规则 10 双保险）。不在本批。
- **点火/push 门：** R4.4 push / R4.5 点火（kernel-replicate-revenue.yml 收益线首跑）仍逐项 owner 明示（红线不变）；ctl-b 应逐字节复现 run-3 tree-b（基线回归锚，锚值 = revenue_gate.py RUN3_TREEB_ANCHORS 预登记）。
- **verify：** 全量 unittest discover 80 绿（2 skip = 归档依赖；V20_ARCHIVE_DIR 下 build_fit 13 例绿含 4.4 回填字节级）+ R2 结构比对 CHECK_PASS + 四锚重算 RECAL_OK + 清单 EXACT(2768) + 冻结件/delta sha256 在案 + 归档零写入复核 + 凭据扫描闭合（全文件词级 33 命中 = FDT token 构建词汇〔两修改文件既有行，词表对账闭合〕；7 新增文件零命中；两笔暂存新增行扫描结果见各 commit verify 行）。
- **Refs：** ax5-tools DEC-20261220-02（补记1–9）/ DEC-20261219-06（D2 收益包）；revenue-kernel-plan.md（ax5-tools `docs/design/v20/`，不入仓）；D-20261220-04（本批）；commit `6fbc40f`（未 push，归并本批 push 序列）。

## D-20261220-06 [收益线收口] 收益内核 run 1 红尸检闭合 → §5.2 校准 + 加法门修复 → run 2 双 job 全绿；四门 GATE_OK（run 1/run 2 产物复跑一致）；尺寸路线 = LZMA 主定稿（余量 +728,532B）、KALLSYMS=y 维持；入仓 18 件；代决四项待 owner 追认

- **日期：** 2026-12-21（会话 G；owner 无人值守委托 = ax5-tools DEC-20261220-02 补记12，本条全部代决项待追认）
- **run 1（50648405582，00:10 点火）：** ctl-b success（GATES_PASS b: ko=148 vermagic=137/148，弱门）/ rev-b failure（R16 `GVM_BAD: vermagic 137/148 != 全匹配`——严格门 VM_OK==VM_N；唯一红步，R13 注入/R14 构建/R15 收集全绿，双 artifact 经 `if: always()` 完整上传，「单 job 红单 job 数据照收」兑现）。
- **尸检根因（systematic-debugging 四阶段；证据 = ax5-tools `r46-autopsy/`）：** 137/148 = runner 侧 modinfo 二进制解析口径差异——三次独立实测确定性一致（run 3 tree-b Actions 日志 `GATES_PASS b: vermagic=137/148`〔弱门 G4≥1 时代即 <100%，未暴露〕/ run 1 ctl-b / run 1 rev-b）；**七份 tarball 字节级审计（run3×3 + rev-b×3 + ctl-b×1）= 148/148 全一致**（目标串含尾空格、单值分布、零异常）+ pyelftools 节级复现一致 + R15→R16 相邻无中间 actor（步骤清单核验）+ strip-kmod.sh 原文取回核验（objcopy 原地改写但 .modinfo 保留；rstrip 副本审计一致）。**模块实体 vermagic 零偏差，delta 无罪**（无 delta 的 ctl-b 同 137/148）。§5.2 预登记校准条款触发（「若 run 3 本身 <100% 则门降为不劣于 run 3 + owner 确认」）→ G-VM 校准 = `VM_OK -ge 137`，覆盖检查 VM_N==KO_N 保留，ctl-b 母本段零改动（单变量红线）。
- **加法门误红修复（R4.8 首跑校准发现）：** 四门首判 GATE_RED 唯一违规 = 「delta 翻转 CONFIG_ZRAM: ctl 侧形态 <absent> != not-set」——gate_additive 检查②漏 §3.2「基线不存在 → 文末追加」合法形态（apply 工具行为正确 = R1.4 真归档重放 6 翻转+5 追加在案；会话 F 34 测试仅覆盖 ctl="n" 翻转形态 = 夹具覆盖缺口）。修复 = ctl 侧接受 n/<absent> 双形态（重复加法守护 ctl=y/=m → 红、=m 不变式不放宽）+ 回归 3 例（test_flip_absent_ctl_green / test_flip_ctl_y_red / test_flip_ctl_m_red）。
- **expected-diff 冻结（R4.8）：** rev vs ctl config-final 全量 diff（124 行）人工复核（代审）= **11 delta 落点行**（6 翻转 '-' 行 + 5 新增）+ **11 kconfig 派生行**（§3.3 口径；逐条依赖出处已写入冻结件头注：SWAP→MEMCG_SWAP/HIBERNATION/FRONTSWAP/MTD_SWAP/QCA_MINIDUMP、KALLSYMS→KALLSYMS_UNCOMPRESSED/KALLSYMS_BASE_RELATIVE、ZSMALLOC→ZSMALLOC_STAT、ZRAM→ZRAM_WRITEBACK/ZRAM_MEMORY_TRACKING、PANIC 钉 n→BOOTPARAM_HUNG_TASK_PANIC_VALUE；§3.3 预登记示例 3/11 逐字命中）+ **硬规则零违反**（既有 =y/=m 零翻转零改值）→ `kernel/phase0/revenue-delta-expected.txt` 冻结（11 符号名 + 审计头注，commit 9c180e4）。G-REV 22 锚本地预验 22/22 全中。
- **四门数据（GATE_OK；run 1 产物与 run 2 产物复跑一致；报告 = ax5-tools `r46-autopsy/{gate-report,run2-gate-report}/`）：** ① 加法门：ctl 3584 → rev 3600 符号（+16 = 5 delta 新增 + 11 派生白名单），delta 11 落点符预登记；② 符号门：1368 required ⊆ vmlinux 导出（7871），157 模块（含 23 树外，oot_exports 2926）逐模块静态可解，**unresolved_total=0、collisions=[]**；③ vermagic 门（字节口径，严格兜底）：**148/148**；④ 尺寸门：**lzma 3,152,604 ≤ 3,881,136（余量 +728,532B）**，projected_totalsize 3,207,724 ≤ 3,936,256，gzip 4,182,960 超支 = NOTE（双超才红），xz 5.2.5，revenue_anchor_pass=1 → **LZMA 主路线定稿；KALLSYMS=y 维持**（Image 8,490,816 = run3 +558,656B 由 lzma 全容纳，§3.6 回退不触发）。对等复核：ko 148==148 / config_m 147==147；ctl 稳定性段 = run 3 tree-b 锚逐字节复现（Image `a2dd1777…` / vmlinux `30b80948…` / config `81806e7e…`）。
- **run 2（50655292815，01:14 点火，headSha=`d528d693` 核验校准提交生效）：** **双 job 全绿**（T+38.6min，conclusion=success）：rev-b `GATES_PASS rev-b: ko=148 m=147 vermagic=137/148 gz=4182960 lzma=3152604 budget=3881136` + `GREV_ANCHORS_PASS 22/22` + 零 ##[error]；**确定性复现核验**：run1==run2 构建面（Image/config-final/System.map/Module.symvers/vmlinux.gz/ko-list）双 job 全同 + ctl-b vs run 3 tree-b 构建面全同 + LZMA_HDR_FIXED sha `a5d98214…` run1==run2 一致（打包面 tarball/summary 差异 = gzip 头墙钟 + objcopy mtime，预期内）。
- **入仓（owner 新规口径，D-03 先例）：** `artifacts/v20/50655292815/ctl-b|rev-b/` = 每 job 9 件（Image、config-final.txt、System.map、Module.symvers、modules-rstrip.tar.gz、modules-rstrip-noks.tar.gz、ko-list.txt、summary.txt、build-log.tar.gz），合计 25MB，逐件 cmp 与源产物字节一致；vmlinux.gz/modules.tar.gz 只入 sha256 记于 summary.txt、文件留 PC（`v20-rebuild/2026-12-21-revenue{,-run2}/`）；无单件 ≥50MB；原厂件/历次镜像/敏感件不入仓。
- **代决清单（待 owner 追认；委托 = 补记12）：** ① G-VM 校准 = 不劣于 run 3 下限 137（§5.2 预登记条款落地；commit `d528d69`）② 加法门修复 + 回归 3 例 + expected-diff 冻结（commit `9c180e4`）③ push `3a46a03..d528d69`（五步全走：词级扫描两遍 broad=0/strong=0 + 三查 + FF_OK + push 后 ls-remote = `d528d693fea3…`）④ 再点火 run 2（至多一次授权；两连败即停铁律未触发——run 2 绿；执行规则 10 满足 = expected-diff 冻结在第二次点火之前）。
- **verify：** 全量 unittest discover 83 绿（基线 80 + 新 3，只增不减；skipped=2 = 既有 V20_ARCHIVE_DIR 环境依赖）；revenue_gate GATE_OK ×2（run 1 + run 2 产物）；run 1/run 2 产物对账 all_ok ×4（summary sha256/size 全对）；确定性复现比对构建面全同；入仓 18 件 cmp 全一致 + 词级凭据扫描（结果记于本批 commit verify 行）；YAML 解析过（pyyaml 6.0.3）；run 2 哨兵证据 = ax5-tools `evidence/r46-monitor-50655292815.log`。
- **Refs：** ax5-tools DEC-20261220-02 补记11–14；revenue-kernel-plan.md §3.2/§3.3/§5.1/§5.2/R4（ax5-tools，不入仓）；D-20261220-04/05（同仓）；commits `9c180e4` / `d528d69` / 本批。

## D-20261220-07 [追认记录] R4.10 四题 owner 应答——四门+尺寸路线（LZMA 主/KALLSYMS=y）照准定稿；代决四项全追认（G-VM 校准 137 / 加法门修复+expected-diff 冻结 / push 两批 / 再点火 run 2）；lessons 七枚全登记（会话 H 执行）；收益线 R4 全闭合放行

- **日期：** 2026-12-21（会话 G 收口；owner 四题应答 = ax5-tools DEC-20261220-02 补记15，AskUserQuestion 单选，owner 在场）
- **追认明细：** ① 四门 GATE_OK ×2（run 1/run 2 产物复跑一致）+ **LZMA 主路线定稿**（余量 +728,532B，projected_totalsize 3,207,724 ≤ 3,936,256）+ **KALLSYMS=y 维持**（Image 8,490,816 = run3+558,656B 由 lzma 全容纳，§3.6 回退不触发）——照准定稿；② 代决四项全追认（G-VM 校准 137 = §5.2 预登记条款落地 / 加法门修复 + 回归 3 例 + expected-diff 冻结 11 派生符号 / push `3a46a03..d528d69..b3c136f` 五步全走 / 再点火 run 2 ≤1 次授权兑现·两连败即停未触发）——D-06「待 owner 追认」状态解除；③ lessons 七枚全登记——会话 H 执行（config-write 纪律）；④ 盒子断电清单 = owner 上班后立即物理执行，R5 按反馈状态分支（活 → 排期 / 仍死 → 串口第一判据 → 硬件三分 PSU/NAND/RAM/NIC）。
- **verify：** D-06 verify 行证据全保留（discover 83 绿 / GATE_OK ×2 / 入仓 cmp 18/18 / 词级扫描 50 闭合 / 回归红绿循环 redcheck 固化 ax5-tools）；追认 = owner 明示（AskUserQuestion 四题单选，应答原文 = ax5-tools 补记15）。
- **Refs：** ax5-tools DEC-20261220-02 补记15（四题应答）；D-20261220-06（四门数据 + 代决清单全文）；commits `9c180e4` / `d528d69` / `b3c136f`；HANDOFF v18 §8（会话 H 续接提示词）。

## D-20261221-01 [R5.1 记录] 卡片A串口采集收口——U-Boot printenv/help ubi 全落档 + boot#5/#6 干净启动串口判定成立；R5 前置三门（复活/串口/printenv）满足，GO+维护窗口 = owner 待

- **日期：** 2026-12-21（会话 H 续接；采集窗 10:24–10:31 两轮控制台；全只读采集 = printenv/help ubi/run bootcmd，零写入 = 不 saveenv / 不 nand write / 不触 mtd20）。
- **采集与证据：** 证据 = ax5-tools `docs/design/v20/evidence/serial-console-r2-20261221.log`（75,050B，sha256 `7673b1b2…`，cycle 1 被动全程启动捕获）+ `serial-console-r3-20261221.log`（44,891B，sha256 `3d5c851f…`，cycle 2 U-Boot 交互段；均不入仓）；COM14 死句柄（L-20261215-01 在册形态）经 owner FT232 USB 拔插即清；采集脚本两缺陷修复固化（提示符判定 '#'→平台专属 `IPQ6018#` 后缀——盒子串口自动登录 root ash shell 会假触发；收尾命令 `boot`→`run bootcmd`——此 U-Boot 2016.01 构建无 boot 命令）。
- **printenv 要点**（全文见 r3 日志）：bootargs 单段 `coherent_pool=8M`——**Linux cmdline 尾部第二段 `coherent_pool=2M` 非 U-Boot 所发（生效值=2M，dmesg prealloc 2048KiB 印证），疑 BOOTCONFIG 分区（mtd12/13）内核追加 = D3②/R5 关键数据点**；bootcmd = setenv mtdids/mtdparts（head 0x1180000@0x0 + rootfs 0x2400000@0x3580000）→ ubi part rootfs → ubi read 0x44000000 kernel → bootm；**bootdelay=20**（观察指南旧记 2s 已修正）；ethaddr/1/2/3addr=9c:9d:7e:40:39:18、eth4/5addr=28:d1:27:9d:16:48（LAN 族）；ipaddr=192.168.1.1 / serverip=192.168.1.2（12 月刷写战役 TFTP 形态吻合）；machid=8030200；fdt_high=0x48500000；env size 964/262140B。**help ubi = 仅 "ubi - ubi commands" 一行**（verbatim 落档；ubi 命令可用性由 bootcmd 实际执行证明）。
- **干净启动判定：** boot#5（10:24 触发）全程串口 = SBL1（NAND 读 4000KB/s）→ U-Boot 2016.01 → NAND ESMT GD9FS1G8F2A 128MiB SLC **bad PEBs=0 / good PEBs=288** → FIT verify OK（**Linux-5.4.213 生产内核** 3,871,492B + redmi_ax5 fdt 53,246B，crc32+sha1 双哈希 OK）→ kernel → S95done init 完成 → WiFi VAP up（OpenWrt-24G）→ **全程零 panic/Oops/BUG/Call Trace/segfault/OOM**（唯一告警 = 2× cnss reserved-memory 固件池良性族）；boot#6（10:30 run bootcmd 放行）= SSH 实响 + MemAvailable 77.2MB 回升基线 + 串口捕获段（t≤16.5s）零错误。UBI erase counter 53→58（+5/6min = 后台 scrub 观察点，bad PEBs 仍 0）。
- **冻结判据哨兵：** stability_watch.py 已挂（60s ping × 150min 窗；ax5-tools DEC-05 补记8 ">2h 连续存活且 NIC 无再死" = 最早 ~12:31 解冻评估）；证据 evidence/stability-watch-20261221.log（ax5-tools）。
- **verify：** boot#4 归因悬置如实记录（09:53–09:54 单次干净断电重启签名；owner 询问未应答，按 hold 纪律悬置——ax5-tools 补记9 §2）；串口日志错误扫描 = python 字面量口径全零命中（ugrep 零命中假警报已排除，L-20261221 族）；盒子健康复核 = 10:33:13 up 2min / MemAvailable 77.2MB / load 0.21；稳定性哨兵运行中（~13:03 收口）。
- **Refs：** ax5-tools DEC-05 补记8（硬件嫌疑 + 冻结判据）/ 补记9（卡片A收口全记录）；HANDOFF v18 §2 表 #3（R5 前置四门）；revenue-kernel-plan.md §5.3/R5（ax5-tools，不入仓）。

## D-20261221-02 [迁移记录] 项目主仓库迁移——G:\dev\ax5-* → J:\AX5\ax5-*（owner 令；本仓 .git 完整迁移，远端不受影响）

- **日期：** 2026-12-21（迁移窗 10:47–10:56；三重验证全过：robocopy 三源零失败 + 双侧计数/字节逐对一致 + 关键件 sha256 抽查 5/5；G: 源验证后删除）。
- **映射：** `G:\dev\ax5-openwrt-build` → `J:\AX5\ax5-openwrt-build`；随迁 `G:\dev\ax5-tools` → `J:\AX5\ax5-tools`（17,811 件 / 1.85GB）与 `G:\dev\ax5-artifacts` → `J:\AX5\ax5-artifacts`。远端 main = `5bdf51c` = J 侧本地 HEAD（ls-remote 复核）。
- **本仓改动：** kernel/tools/revenue_gate.py `DEFAULT_ROM_TAR` 默认路径常量 `G:/dev/ax5-tools/...` → `J:/AX5/ax5-tools/...`（功能默认值；历史 docs 留原文，映射真值 = ax5-tools decision-log MIG-20261221-01 + HANDOFF 迁移横幅）。
- **verify：** git status 干净（仅既有 pycache 未跟踪）；log 链 5bdf51c←5a5a411←b3c136f 完整；词级扫描 broad=0/strong=0（SCAN_STRONG PASS）；J 侧 ls-remote = 远端 = 本地。
- **Refs：** ax5-tools decision-log MIG-20261221-01（迁移全记录：验证 / 哨兵空窗补判据 / 路径修正清单 / 未迁移项归属）；HANDOFF_PROMPT.md 迁移横幅；D-20261221-01（前条）。

## D-20261221-03 [点火记录] CI 再点火 run 3——owner 逐项明示（四问应答「现在批准点火」）；迁移后 HEAD 复验；点火前置核查三连全过；哨兵监控在挂
- **日期：** 2026-12-21（会话 H，本地 11:16:34 点火）
- **owner 明示：** 四待决门 AskUserQuestion 四问应答 Q4 =「现在批准点火（推荐）」——run 3 起逐项 owner 明示红线兑现；两连败即停铁律不变（run 2 绿，单红不停）。
- **点火前置核查三连：** ① ls-remote origin main = 本地 HEAD = `691bcda4bd7c03ef203d191a84e2881c5c3d1a01` ② kernel-replicate-revenue.yml 零漂移（末次改动 = `d528d69` G-VM 校准提交；worktree 净 + remote=HEAD ⇒ blob 逐字节一致）③ owner 明示在案（本应答）。
- **点火：** `gh workflow run kernel-replicate-revenue.yml --repo Angelholl/ax5-openwrt-build`（IGNITE_RC=0）→ run = **50720010872**（createdAt 2026-12-21T03:16:34Z；event=workflow_dispatch；headSha=`691bcda` 核验一致）；双 job 创建即 in_progress：ctl-b（tree-b 基线回归锚）+ rev-b（收益 delta + LZMA 主路线）。
- **监控：** 点火后哨兵 = `python -I scripts/r46_run_monitor.py 50720010872`（后台；TERMINAL/ZOMBIE_SUSPECT/CAP 三出口；证据 evidence/r46-monitor-50720010872.log）。
- **verify：** IGNITE_RC=0 + gh run view headSha/jobs 核验（双 job in_progress）+ 前置 ls-remote=HEAD；run 终态 = 哨兵收口时补记（预期 ~T+40min，约 12:00）。
- **run 3 终态（11:52 收口补记）：** conclusion=success ×2（ctl-b + rev-b 双绿，T+34.6min；监控 exit=TERMINAL(0)，证据 evidence/r46-monitor-50720010872.log）；门数值与 run 2 逐项一致——GATES_PASS rev-b: ko=148 m=147 vermagic=137/148 gz=4182960 lzma=3152604 budget=3881136（余量 +728,532B 与 D-20261220-07 定稿吻合）+ GATES_PASS b: ko=148 vermagic=137/148 + GREV_ANCHORS_PASS 22/22，零失败标记 ⇒ **迁移后 HEAD 复验闭合、确定性复现成立、CI 验证链延伸至 `691bcda`**；两连败即停铁律未触发。
- **Refs：** ax5-tools DEC-20261220-02 补记16（四问应答落档）；补记11（run 1 点火形态）/ 补记13（run 2 再点火）；HANDOFF §2 表 #4 / §3 / §5 红线；MIG-20261221-01（复验动机 = 迁移后 HEAD 691bcda 含 revenue_gate.py 路径修复）。

## D-20261221-04 [R5 记录] R5.1 余项（D3 零改动三件）+ R5.2（LZMA 探针 mtd20 载体试 boot）全绿收口——U-Boot 2016.01 LZMA FIT 能力硬件实证（§3.6 回退不触发）；回生产判别器五项全过；探针留 mtd20 待 R5.3+
- **日期：** 2026-12-21（会话 H 开窗执行；owner 消息明示开窗序列 + 两问应答（回生产+收口落档 / lessons 收口一次清算））。
- **授权链：** 补记16 §1 条件式 GO（补记10 解冻成立 13:02）→ owner 开窗信号（16:39 消息）→ R5.1 余项 + R5.2 执行；**R5.5 写现役 ubi0_0 = 单独逐项明示门不变（本窗零接触）**。
- **R5.1 D3 三件**（ax5-tools evidence/r51-d3-three-20261221.log）：①tmpfs 上限 95.4M→64M（remount，可逆）✓；②memcg 沙盒 ax5_install_sandbox 64M ✓（现场发现：cgroup 单一合并层级下新建子组须先填 cpuset.cpus/mems，否则挂入 ENOSPC）；③OOM 存活检查 = **memcg 收敛实证**（CONSTRAINT_MEMCG 只杀沙盒内进程 / failcnt=33 / 顶格 64M+ε / 系统存活）+ 全局 OOM 单次分配干净击杀对照数据点。
- **R5.2 试 boot 全链**（evidence/r52-probe-write + serial-console-r4/r5 日志）：写入机制实测钉死 **NAND 字符设备写须页对齐**（dmesg `nand_do_write_ops: attempt to write non page aligned data` 铁证；修复路径 = mtd erase 全分区擦除 + conv=sync 补齐 + bs=2048 写 + 读回三重核验 CMP_OK / sha c9660c70… / ECC 零变动）→ U-Boot bootdelay=20 按键雨打断 → `nand read` 3206828 bytes OK（零 ECC 报错）→ FIT 头 md.b 逐字节一致 → `Verifying Hash Integrity crc32+ sha1+ OK` → **`Uncompressing Kernel Image ... OK` = U-Boot 2016.01 qpic LZMA FIT 能力硬件实证（DEC-06 §8 遗留项#1 闭合）** → rev-b 内核起至 S95done 全引导 + WiFi VAP up + SSH 实响。身份 = config 指纹七项 =y + zram0 + /proc/cmdline 与生产逐字一致（uname = CI 钉死原厂戳，不可作身份锚——config 指纹为锚）。
- **回生产收口：** SSH reboot → bootcmd 自动放行（倒数 20→0 零打断）→ 生产 FIT 指纹实响（gzip / 3,871,492B 在册值）→ 判别器五项全过（IDENT-COUNT=0 / zram0=0 / tmpfs 默认 / 沙盒消失 / cmdline 一致，17:04:33）。**生产面零接触：ubi0_0 kernel 卷 31 LEBs OK 完好、bootcmd/saveenv/mtd18 未动、探针留 mtd20 裁体（复位影子在档）**。
- **verify：** 证据四件哈希在案（ax5-tools decision-log 补记12 §9）；探针双锚 c9660c70…（PC=盒=读回）/ a5d98214…（对补记14）；复位影子 mtd20-full.bin md5 421f77de… 写前复核。
- **Refs：** ax5-tools DEC-05 补记12（全记录）；补记16 §1 / 补记10 / 补记11；DEC-20261219-06（D3/D4 门序）/ DEC-20261219-07 §3（mtd20 裁体 owner GO）；revenue-kernel-plan.md §5.3/R5（R5.1/R5.2 核对标准满足；R5.3+ = 下窗步骤门 + owner 逐项明示）。

## [PROXY-DECISION] 历史代决索引

v13+门禁（pin 前移 2024-03-01 + GATE_FAIL）、v15（pin 回 4/15 + sed 拔 luci-app-opkg 依赖 + 双断言）、v16（ax5.dts 补 include 512m.dtsi，事后证伪为毒树）、v17（/delete-node/ &nss_region;，owner 缺位期间按四门代决推进）——条文与证据链见 sess_05e52718 汇总及各 run 的 commit message；如需全文回迁，从此处出发。
