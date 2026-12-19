# AX5 内核重编保真比对报告（tree: a）

- 重建产物目录：`G:/dev/ax5-tools/v20-rebuild/2026-12-19/tree-a`
- 原厂归档目录：`G:/dev/ax5-tools/phase0-extract-20261219`

## G0 分项判定

| 判定项 | 结果 | 判定条件 |
|---|---|---|
| module_rate_ge_95 | false | matched ≥ 100 且 len(all_equal)/matched ≥ 0.95 |
| matched_ge_100 | true | matched ≥ 100 |
| config_diff_le_20 | true | len(value_diff) ≤ 20（已剔除探测型） |
| only_sets_le_10 | true | len(archive_only) ≤ 10 且 len(rebuilt_only) ≤ 10 |
| image_size_diff_le_8 | false | |size_archive − size_rebuilt| ≤ 8 |
| nonbanner_string_diff_eq_0 | false | unknown 字符串差集两向计数都为 0 |
| banner_three_segments_equal | true | 段①②④逐字相等，且段③两侧均为白名单形态 OpenWrt GCC 7.5.0 r0-[0-9a-f]+（仅 REVISION 允许不同） |

## g0_summary

- config_same_ratio = 0.9972
- module_all_equal_ratio = 0.0
- image_equal = false

## config 比对

| 类别 | 数量 |
|---|---|
| same | 3575 |
| value_diff | 1 |
| archive_only | 2 |
| rebuilt_only | 1 |
| probe_list | 6 |
| same_ratio | 0.9972 |

### value_diff（值不等，含探测型之外的差异）

- CONFIG_PLUGIN_HOSTCC: "g++" -> ""

### archive_only（仅归档有）

- CONFIG_GCC_PLUGINS
- CONFIG_QCOM_SOC_NETSTANDBY

### rebuilt_only（仅重建有）

- CONFIG_QTI_HW_KEY

### probe_list（探测型符号，SYM: archive -> rebuilt）

- CONFIG_CC_CAN_LINK: y -> y
- CONFIG_CC_HAS_ASM_GOTO: y -> y
- CONFIG_CC_HAS_ASM_INLINE: y -> y
- CONFIG_CC_HAS_KASAN_GENERIC: y -> y
- CONFIG_CC_HAS_SANCOV_TRACE_PC: y -> y
- CONFIG_CC_HAS_STACKPROTECTOR_NONE: y -> y

## Image 比对

- size_archive = 7935488
- size_rebuilt = 7932160
- sha_equal = false

### banner 四段对照

| 段 | 归档 | 重建 | equal |
|---|---|---|---|
| seg1 | Linux version 5.4.213 | Linux version 5.4.213 | true |
| seg2 | (mosheng@mosheng) | (mosheng@mosheng) | true |
| seg4 | #0 SMP PREEMPT Thu Apr 11 10:42:12 2024 | #0 SMP PREEMPT Thu Apr 11 10:42:12 2024 | true |
| seg3_archive | (gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b)) |  |  |
| seg3_rebuilt |  | (gcc version 7.5.0 (OpenWrt GCC 7.5.0 r0-76823685b)) |  |

banner violations：无

### 可打印字符串差集（known/unknown 两向计数与样例）

| 类别 | 方向 | 计数 | 样例（最多 50） |
|---|---|---|---|
| known | archive_only | 0 | （空） |
| known | rebuilt_only | 0 | （空） |
| unknown | archive_only | 95 |  S:CX#;  iIYM ";; $MlLB;; %s failed to %s! PLL_MODE 0x%x PLL_STATUS 0x%x; %wbs{{; &u1_,(; ([OcBn; ,sP,<qv; /AHj`b; 1:am<:; 1sY>_U; 4oFZ5R; 8 /|Yn; 8h]$OM; 9#_;r6; ;"s,MU; ;H3F:9l; ;f9+'A; <+qE+0k; <@&Q/{`; =hdF{Vf8; >)2Rwb; >@r3_.; ????d!b; ????d&b; ?xKaL"1; AY78{j; After lane switch, link is not in L0: val 0x%x; DP/BU#; Error Allocating memory for license or ftm mode : %d; Error in loading file (%s) : %d, Assuming no license or ftm mode; Failed to get the ECDSA blob from TZ/TME-L, ret %d; J$#_cQ; LANE_CONTROL_OFF failed: val 0x%x; Lane switch failed: 0x%x; License file or ftm-mode not present in DTS node,Assuming no License or ftm mode; License or secdat file address copied to PCIE_PCIE_LOCAL_REG_PCIE_LOCAL_RSV1; License or secdat file is empty in DTS node,Assuming no License or ftm mode; O:|+:L; OB|;GC; Phy link nave came up; Phy link never came up. PARF_LTSSM: 0x%x; Pls.Ni; RW4?Yu; R]%^^|^t>; Sd-BFw; SoC Binding check failed, no NONCE from Q6; SoC Binding check failed. Error Allocating memory buffer for NONCE; Speed change failed. Current speed 0x%x; Tdh%^U |
| unknown | rebuilt_only | 62 |  1|SHS; #+%a$+; $qy?vAk; %./.;L>; %s failed to %s!; &Jxq[{; 'qY+|&; (X0]h+; )EuEyD; /~%aqsF; 0E(!}o; 0[7]gv); 1\_C[bZ ; 3DMA Allocation failed for derived_key_buf; 3DMA Allocation failed for sw_context_buf; 6`8f(j5; 7%P)Vo; ;UJq?M; >B^AA0r; >k+';[; ?+Gy&4; ????d1b; ????d6b; B]r(O<; Error Allocating memory buffer for NONCE; Ex{:=k; GD5F2GM7REYIG SPI NAND 2G-BIT; GwT^6;; Lm]Kul; No NONCE from device; No license file passed in RSV1; PX8CW'D2; Phy link never came up; Q3p_Wc; RPB5iHe; Reading NONCE from Endpoint; TZ-Bl8; U1QQZlY; VUUU5l\; WD|rx>; WLA[`Z; XV>;b1v; [."E8B; [{Yj<G; [~R]Q+; _#rg }; `q YBK; eGjk4\m; eKGY!YfiGO#; g8#yb\ |

## 模块比对

| 项 | 值 |
|---|---|
| matched | 131 |
| denominator_low | false |
| all_equal | 0 |
| non_code_only | 61 |
| code_diff | 70 |
| archive_only | 23 |
| rebuilt_only | 14 |

### all_equal


### non_code_only（仅非代码节不等）

- arptable_filter.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .strtab, .symtab
- crc-ccitt.ko：不等节 .rel.ARM.exidx, .rel__ksymtab, .strtab, .symtab
- ip6_udp_tunnel.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- ip6t_REJECT.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- ip6table_filter.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__param, .strtab, .symtab
- ip6table_mangle.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .strtab, .symtab
- ipt_ECN.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- ipt_REJECT.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- iptable_filter.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__param, .strtab, .symtab
- iptable_nat.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .strtab, .symtab
- iptable_raw.ko：不等节 .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__param, .strtab, .symtab
- libcrc32c.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab, .strtab, .symtab
- nf_conntrack_broadcast.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- nf_conntrack_snmp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab
- nf_conntrack_tftp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab
- nf_defrag_ipv4.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- nf_log_common.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.gnu.linkonce.this_module, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- nf_nat_amanda.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- nf_nat_h323.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- nf_nat_irc.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__param, .strtab, .symtab
- nf_nat_pptp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- nf_nat_snmp_basic.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab
- nf_nat_tftp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- nf_socket_ipv6.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- nf_tproxy_ipv4.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- nf_tproxy_ipv6.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- pppox.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab, .strtab, .symtab
- ts_bm.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- ts_fsm.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- usb-common.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab
- xt_CLASSIFY.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_CT.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_DSCP.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_HL.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_LOG.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_MASQUERADE.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_REDIRECT.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_TCPMSS.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_bpf.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_comment.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_connbytes.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_connlimit.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_connmark.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_ecn.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_helper.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_length.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_limit.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_mac.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_mark.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_multiport.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_nat.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_owner.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_physdev.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_pkttype.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .strtab, .symtab
- xt_quota.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_sctp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_set.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_state.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_string.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_tcpudp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab
- xt_time.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab

### code_diff（含 .text* 节不等）

- arp_tables.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- arpt_mangle.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- bonding.ko：不等节 .ARM.exidx, .ARM.exidx.init.text, .alt.smp.init, .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__param, .strtab, .symtab, .text
- bootconfig.ko：不等节 .ARM.exidx, .alt.smp.init, .exit.text, .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- cfg80211.ko：不等节 .ARM.exidx, .ARM.exidx.init.text, .alt.smp.init, .data.once, .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.ARM.exidx.text.unlikely, .rel.alt.smp.init, .rel.data, .rel.data..ro_after_init, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .rel__param, .rodata, .strtab, .symtab, .text, __ksymtab, __ksymtab_gpl, __ksymtab_strings
- diagchar.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.init.text, .rel.data, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- dwc3-qcom.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- dwc3.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- input-core.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- ip6_tables.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- ip_set.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- ip_set_bitmap_ip.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_bitmap_ipmac.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_bitmap_port.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_ip.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_ipmark.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_ipport.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_ipportip.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_ipportnet.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_mac.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_net.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_netiface.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_netnet.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_netport.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_hash_netportnet.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_set_list_set.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- ip_tables.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- ip_tunnel.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- iptable_mangle.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- leds-gpio.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- macvlan.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_conncount.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_conntrack.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- nf_conntrack_amanda.ko：不等节 .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- nf_conntrack_h323.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- nf_conntrack_irc.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- nf_conntrack_netlink.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel.text.unlikely, .strtab, .symtab, .text
- nf_conntrack_pptp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_conntrack_rtcache.ko：不等节 .ARM.exidx, .alt.smp.init, .exit.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .strtab, .symtab, .text
- nf_conntrack_sip.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- nf_defrag_ipv6.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_flow_table.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_flow_table_hw.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- nf_log_ipv4.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .strtab, .symtab, .text
- nf_log_ipv6.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .strtab, .symtab, .text
- nf_nat.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_nat_sip.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .strtab, .symtab, .text
- nf_reject_ipv4.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_reject_ipv6.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nf_socket_ipv4.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nfnetlink.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- nls_base.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.text, .rel__ksymtab, .strtab, .symtab, .text
- ppp_async.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__param, .strtab, .symtab, .text
- ppp_generic.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- pppoe.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__ksymtab, .strtab, .symtab, .text
- slhc.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.text.unlikely, .rel.text, .rel__ksymtab, .strtab, .symtab, .text
- ts_kmp.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- tun.ko：不等节 .ARM.exidx, .alt.smp.init, .rel.ARM.exidx, .rel.ARM.exidx.init.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.data..read_mostly, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- udc-core.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .rel__ksymtab_gpl, .strtab, .symtab, .text
- udp_tunnel.ko：不等节 .rel.ARM.exidx, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- usbcore.ko：不等节 .ARM.exidx, .alt.smp.init, .pv_table, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- vxlan.ko：不等节 .ARM.exidx, .alt.smp.init, .ref.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .rel__param, .strtab, .symtab, .text
- x_tables.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
- xt_FLOWOFFLOAD.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- xt_TPROXY.ko：不等节 .ARM.exidx, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- xt_addrtype.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- xt_conntrack.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- xt_recent.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel__param, .strtab, .symtab, .text
- xt_socket.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text
- xt_statistic.ko：不等节 .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.text, .strtab, .symtab, .text

### archive_only

- ath_pktlog.ko
- button-hotplug.ko
- ecm.ko
- ecm_ae_select.ko
- gpio-button-hotplug.ko
- ipq_cnss2.ko
- mem_manager.ko
- monitor.ko
- nf_conntrack_rtsp.ko
- nf_nat_rtsp.ko
- qca-mcs.ko
- qca-nss-bridge-mgr.ko
- qca-nss-dp.ko
- qca-nss-drv.ko
- qca-nss-macsec.ko
- qca-nss-pppoe.ko
- qca-nss-vlan.ko
- qca-ssdk.ko
- qca_ol.ko
- qdf.ko
- umac.ko
- wifi_3_0.ko
- xt_FULLCONENAT.ko

### rebuilt_only

- coresight-stream.ko
- fat.ko
- ip_set_hash_ipmac.ko
- libcomposite.ko
- mhi_fuse_blower_mod.ko
- mhitest_mod.ko
- msdos.ko
- nls_cp437.ko
- nls_iso8859-1.ko
- nls_utf8.ko
- qmi_sample_client.ko
- qseecom.ko
- testssr.ko
- vfat.ko

## 对照段（不进判定）

- noks_compare：all_equal=60，non_code_only=1，code_diff=70
- raw_inventory.archive_only_sections：{".strtab": 131, ".shstrtab": 131, ".symtab": 131, ".text": 48, ".rel.text": 6, ".init.text": 2, ".bss": 1, ".ARM.exidx": 1, ".rel.ARM.exidx": 1, ".alt.smp.init": 1, "__ksymtab": 1, ".data.once": 1, ".rodata": 1, ".rel.alt.smp.init": 1, "__ksymtab_strings": 1, ".rel__ksymtab": 1}
- raw_inventory.rebuilt_only_sections：{".rel.debug_info": 131, ".rel.debug_frame": 131, ".rel.debug_aranges": 131, ".rel.debug_ranges": 119, ".debug_loc": 131, ".debug_line": 131, ".debug_info": 131, ".rel.debug_loc": 119, ".debug_frame": 131, ".shstrtab": 131, ".debug_abbrev": 131, ".debug_str": 131, ".debug_aranges": 131, ".strtab": 131, ".note.gnu.build-id": 131, ".note.GNU-stack": 131, ".rel.debug_line": 131, ".comment": 131, ".debug_ranges": 131, ".symtab": 131, ".text": 48, ".rel.text": 6, ".init.text": 2, ".bss": 1, "__ksymtab": 1, ".rel.ARM.exidx": 1, ".rodata": 1, ".ARM.exidx": 1, "__ksymtab_strings": 1, ".rel__ksymtab": 1, ".alt.smp.init": 1, ".rel.alt.smp.init": 1, ".data.once": 1}

## 数据一致性（integrity）

- vmlinux_sha_ok = true
- vmlinux_size_ok = true
- violations：ko_list_count_mismatch

## 对照预登记阈值档判定（5.9 落档侧判定；汇总判定权在落档与 owner——本节供 owner 5.11 追认）

**预登记档**（owner 2026-12-19 确认：DEC-20261219-10 / D-20261219-01）：模块同名逐字节一致率 ≥95%（matched ≥100）；config 值差 ≤20、archive_only/rebuilt_only 各 ≤10；Image 字节数差 ≤8B、去除 banner 行后可打印字符串差集 = 0；banner 段①②④逐字相等、段③白名单形态（仅 REVISION 允许不同）。**失败出口：任一项低于档 = 判「异源」→ 该树否决 → 重新选树复议**（DEC-20261219-06 D1）。

**树 A 逐项判定**：

| 档位项 | 树 A 实测 | 判定 |
|---|---|---|
| 模块逐字节一致率 ≥95%（matched≥100） | all_equal/matched = 0/131 = **0.0%**（分母 131 ≥ 100 达标） | **低于档** |
| config 值差 ≤20 | 1（CONFIG_PLUGIN_HOSTCC: "g++"→""） | 达标 |
| archive_only / rebuilt_only 各 ≤10 | 2（GCC_PLUGINS、QCOM_SOC_NETSTANDBY）/ 1（QTI_HW_KEY） | 达标 |
| Image 字节数差 ≤8B | \|7,935,488 − 7,932,160\| = **3,328 B** | **低于档** |
| 字符串差集 = 0（去 banner 行） | unknown archive_only=**95** / rebuilt_only=**62**（known 两向 = 0） | **低于档** |
| banner 段①②④逐字 + 段③白名单 | 全等；段③两侧同为 "OpenWrt GCC 7.5.0 r0-76823685b" 形态；violations 无 | 达标 |

**失败出口判定**：模块一致率 / Image 尺寸 / 字符串差集三项保真档全低于档 → **树 A = 异源** → 按失败出口：该树否决 → 重新选树复议（owner 5.11 议）。

**数据注记**：
1. 模块差异分层：61/131 = 仅非代码节不等（.rel.ARM.exidx 族/.rel.*/.strtab/.symtab——**代码节与生产逐字节一致**）；70/131 = 代码节亦不等；archive_only 23 / rebuilt_only 14（名集差）。
2. 双树对照：树 B 模块比对统计与树 A **完全相同**（131/0/61/70/23/14），双树 Image 仅差 128B（7,932,160 vs 7,932,288）→ xmb505 vendor 镜像与 CodeLinaro OSS 树源码近同。
3. 生产独有字符串族（PLL_MODE / PCIe license / TZ-NONCE / SoC Binding / lane switch 等 95 条）与重build 独有族（SPI NAND GD5F2GM7REYIG / 3DMA NONCE / Endpoint 等 62 条）→ 驱动/功能面存在真实差异。
4. 61 个代码全同模块提示编译产物层同构——差异集中于链接器/归一化层与部分源码面 + Image ~3.3KB 系统性短缺：**疑似重建环境侧系统性缺口**（Nwrt glue 标志/归一化口径/工具链构建差异），单独重新选树未必能过 G0——建议先做诊断轮（取样解剖 0% 一致率性质）再定选树复议方向。