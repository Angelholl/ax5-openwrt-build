# AX5 战役 Preflight / 门禁 Checklist

> 用法：CI 点火后立即过第 1 节；镜像落地后按第 2 节门禁；投递按第 3 节决策树。每项有判据，全绿才进下一步。
> 配套：[坑位百科](坑位百科.md)（知识本体）、[V17+ 提效提准计划](plans/2026-12-15-v17-提效提准计划.md)（拍板与锚点）。

## 0. 盯 run（接手必做）

- [ ] `gh run list` 核实最新 run 实时状态——后台监控不跨会话存活，「监控会叫我」一律不信。
- [ ] 排队 >10min：`gh run view <id> --json jobs`，jobs 空 = 僵尸 run，取消重派。
- [ ] 预计完成点 ±5min 必检（历史工期 50–75 分钟）；GitHub 事故窗口（push 连吃 500）先切代理线路再派。
- [ ] 出结果第一动作：验 artifact 实体（下载、体积 >20MB、md5 落台账），CI 绿不算数。

## 1. 构建期并行预置（50–70 分钟不空等）

### 1a. 串口链路
- [ ] FT232 跳线 = **1.8V**，只接 GND/RX/TX，VCC 悬空；探针固定 J3 的 2/3/4 孔。
- [ ] pyserial `write_timeout` 已设（默认 None 会无限阻塞楔死）；后台串口任务停止后按 CommandLine 查残留 python 子进程 + 端口试写。
- [ ] 端口独占确认：监听与注入脚本不同时攥 COM 口。
- [ ] keepalive 判读约定：capture.ps1 每 400ms 回车刷屏是正常噪音，判读串口内容先问 TX 来源。

### 1b. 传输几何（每镜像重算）
- [ ] 按新镜像字节数重算行宽与哨兵行号：优先 1024 字节行宽（1792 对 2²⁰×13 类字节数不整除）。
- [ ] awk NR 退出限 8192 硬编码——行数超限要换方案，ZZ 哨兵行号按新几何重写。
- [ ] 用韧化版脚本（坏行不写盘 + 同行重发×3 + 断点续传 + 每 ACK 20ms 节流），禁裸传。

### 1c. iStoreOS 中转三件套（重启即丢，先查这三样）
- [ ] 192.168.1.x 别名在位（PC 加辅助 IP 会杀 DHCP 主地址，一切 192.168.1.x 访问走 iStoreOS 中转）。
- [ ] 防火墙 :69 放行在位。
- [ ] TFTP dnsmasq 实例在位。
- [ ] busybox 残疾清单备查：无 nohup（用 `(cmd &)`）、无 timeout、无 tftp 客户端、无 base64；密码走 `DROPBEAR_PASSWORD`；校验用 md5sum（三端都有）。

## 2. 刷写门禁（硬序，任一环不过即停）

- [ ] 固件传 iStoreOS 服务端 → 核 md5。
- [ ] 目标设备停服务释放 RAM（free ≥30MB）→ wget 到 /tmp。
- [ ] **三端 md5 一致门禁**（PC = iStoreOS = 盒子）→ 不过不落笔。
- [ ] env 修改必须在 mtd write 之前；崩溃相一切写 /tmp；env 几何用实证值 `/dev/mtd6 0x0 0x10000 0x20000`（0x10000！写错 = 救援链整条失效）。
- [ ] 写→回读→全绿才 reboot（fw_setenv 命令被吞 = 白重启一轮）。
- [ ] sysupgrade 用子 shell 后台发射（防 SSH 断连绞杀）；刷中/重启断连是正常现象，别当失败。
- [ ] 该不动的 env 别动：bootargs 已验证健康态时，脚本里任何「重置 env」段必须删。
- [ ] keep-config 刷前确认源系统健康（崩溃态源系统刷完配置全丢）。

## 3. 投递决策树

```
v17 结果
├─ 活（有 shell）
│   ├─ 备份 v15 底牌（PC 已有，md5 7ec4cbc1…）＋ 30s 探针验 B 槽实况（别信历史假设）
│   ├─ 判镜像形态：/etc/modules.d/ath11k 是否 autoload-off overlay
│   │   ├─ 是 → 跑 /root/enable-ath11k.sh 手动探 phy（25s 后看 dmesg ath11k/cma + /sys/class/ieee80211/）
│   │   └─ 否 → 直接看 dmesg：cma: Reserved 32 MiB？ath11k 无 -12/-110？
│   └─ 验收四条：phy 出现 / 无 -12/-110 / 双频 sae-mixed 可连 / PC 端到端 → 全过才收口
└─ 死（引导挂）
    ├─ U-Boot 串口 loadx/loady 通道（~21min，唯一未实测通道；用前 30s 探针：提示符回显正常才上）
    ├─ 不通 → v15 底牌回刷恢复已知好态（factory.ubi 整槽语义 + nand erase 分区尾部残留）
    └─ v18 议题（单变量）：只回滚 DTB 层，别夹带
```

- 网络救援线（tftpboot / httpd）已被 U-Boot TX 黑洞判死，不再试。
- 判活只认串口实证；ping 不通先 `ip route get <ip>`（默认路由甩 WAN 的假信号坑过一上午）；灯语（长黄→黄闪→蓝常亮）不是健康判据。

## 4. 交接要件（换会话必交）

- 最新 run ID + 状态 + artifact md5（实时核实后填，不抄旧的）。
- 盒子当前槽位状态（A/B 各刷了什么、能不能起 shell）。
- 底牌清单：v15 镜像 PC 备份 md5 `7ec4cbc1…`、B 槽实测结论。
- 未决假设表：每个「应该可以」附探针实测结果或「未验」标记。
- v 编号以 commit message 为锚（双会话并行曾错位一格）。
