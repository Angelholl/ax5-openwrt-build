# AX5 内核重编保真比对报告（tree: b）

- 重建产物目录：`G:/dev/ax5-tools/v20-rebuild/2026-12-19/tree-b`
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

- config_same_ratio = 0.9964
- module_all_equal_ratio = 0.0
- image_equal = false

## config 比对

| 类别 | 数量 |
|---|---|
| same | 3574 |
| value_diff | 1 |
| archive_only | 3 |
| rebuilt_only | 3 |
| probe_list | 6 |
| same_ratio | 0.9964 |

### value_diff（值不等，含探测型之外的差异）

- CONFIG_PLUGIN_HOSTCC: "g++" -> ""

### archive_only（仅归档有）

- CONFIG_DIAG_MHI
- CONFIG_DIAG_OVER_PCIE
- CONFIG_GCC_PLUGINS

### rebuilt_only（仅重建有）

- CONFIG_QCOM_QDSS_BRIDGE
- CONFIG_QTI_HW_KEY
- CONFIG_USB_QCOM_KS_BRIDGE

### probe_list（探测型符号，SYM: archive -> rebuilt）

- CONFIG_CC_CAN_LINK: y -> y
- CONFIG_CC_HAS_ASM_GOTO: y -> y
- CONFIG_CC_HAS_ASM_INLINE: y -> y
- CONFIG_CC_HAS_KASAN_GENERIC: y -> y
- CONFIG_CC_HAS_SANCOV_TRACE_PC: y -> y
- CONFIG_CC_HAS_STACKPROTECTOR_NONE: y -> y

## Image 比对

- size_archive = 7935488
- size_rebuilt = 7932288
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
| unknown | archive_only | 67 |  S:CX#;  iIYM ";; $MlLB;; %wbs{{; &u1_,(; ([OcBn; ,sP,<qv; /AHj`b; 1:am<:; 1sY>_U; 3AP2MDM GPIO not configured; 3MDM2AP GPIO not configured; 4oFZ5R; 6Failed to Blow fuses; 6PCIe: RC enabled during bootup; 6PCIe: RC%d is not enabled during bootup: It will be enumerated upon client request; 8 /|Yn; 8h]$OM; 9#_;r6; ;"s,MU; ;H3F:9l; ;f9+'A; <+qE+0k; <@&Q/{`; =hdF{Vf8; >)2Rwb; >@r3_.; ????d!b; ????d&b; ?xKaL"1; AY78{j; DP/BU#; J$#_cQ; O:|+:L; OB|;GC; Pls.Ni; RW4?Yu; R]%^^|^t>; Sd-BFw; Tdh%^U; TjkK=i; Unsupported blocksize for fs encryption; VDLwI!; VHQZL#; VUUUE\\; WCpmVBpP; X%;#XTU{; Yt*rcQ; Z=&rp]; [yz$Xc( |
| unknown | rebuilt_only | 79 |  1|SHS; !J?p]g; !oW'pT; #+%a$+; $yQ6~1R; %./.;L>; %^=&k;; &Jxq[{; 'qY+|&; (X0]h+; +ID/`q6; /Ej7zS; /~%aqsF; 0E(!}o; 3%s : Feature not supported by TZ..!; 3AP2MDM and MDMD2AP GPIO not configured; 3DMA Allocation failed for derived_key_buf; 3DMA Allocation failed for sw_context_buf; 3E\~83l; 4~?`MU; 6Fuse blow failed with err code : 0x%lx; 6Ramdump(%s): Ramdump complete. %lld bytes read.; 6[%s ] PCIe: RC enabled during bootup; 6[%s] PCIe: RC%d is not enabled during bootup: It will be enumerated upon client request; 6forcing pcie_ssr; ;UJq?M; <~F~}T; >B^AA0r; ????dAb; ????dFb; B]r(O<; Ex{:=k; IPQ5321; IP_HW_QDSS; I`!_o*; J%>Hg_u; JlsQObF7; Lm]Kul; M\EILx; Q3p_Wc; TZ-Bl8; U1QQZlY; VUUUI|\; XqP\XU; [."E8B; [FM`  ; [{Yj<G; [~R]Q+; ^QAxWq; _#rg } |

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
- bootconfig.ko：不等节 .ARM.exidx, .ARM.exidx.text.unlikely, .ARM.extab.text.unlikely, .exit.text, .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.text.unlikely, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rodata, .rodata.str1.1, .shstrtab, .strtab, .symtab, .text, .text.unlikely
- cfg80211.ko：不等节 .ARM.exidx, .ARM.exidx.init.text, .alt.smp.init, .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.ARM.exidx.ref.text, .rel.ARM.exidx.text.unlikely, .rel.data, .rel.data..ro_after_init, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.ref.text, .rel.rodata, .rel.text, .rel.text.unlikely, .rel__ksymtab, .rel__ksymtab_gpl, .rel__param, .rodata, .strtab, .symtab, .text, __ksymtab, __ksymtab_gpl, __ksymtab_strings
- diagchar.ko：不等节 .ARM.exidx, .alt.smp.init, .data, .init.text, .modinfo, .rel.ARM.exidx, .rel.ARM.exidx.init.text, .rel.data, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab_gpl, .rel__param, .rodata, .rodata.str1.1, .shstrtab, .strtab, .symtab, .text, __ksymtab_gpl, __ksymtab_strings, __param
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
- nf_nat.ko：不等节 .ARM.exidx, .alt.smp.init, .init.text, .rel.ARM.exidx, .rel.ARM.exidx.exit.text, .rel.ARM.exidx.init.text, .rel.data, .rel.data..read_mostly, .rel.exit.text, .rel.gnu.linkonce.this_module, .rel.init.text, .rel.rodata, .rel.text, .rel__ksymtab, .rel__ksymtab_gpl, .strtab, .symtab, .text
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
- raw_inventory.archive_only_sections：{".symtab": 131, ".strtab": 131, ".shstrtab": 131, ".text": 48, ".init.text": 4, ".rel.text": 7, ".ARM.exidx": 3, ".rodata.str1.1": 2, ".rel.init.text": 2, ".rel.ARM.exidx": 3, "__ksymtab_strings": 2, ".rel__ksymtab": 1, "__ksymtab": 1, "__param": 1, ".rel__ksymtab_gpl": 1, ".rel__param": 1, ".rodata": 1, ".data": 1, ".bss": 1, ".rel.rodata": 1, ".rel.data": 1, "__ksymtab_gpl": 1, ".modinfo": 1}
- raw_inventory.rebuilt_only_sections：{".rel.debug_loc": 119, ".note.gnu.build-id": 131, ".note.GNU-stack": 131, ".debug_loc": 131, ".debug_line": 131, ".debug_ranges": 131, ".debug_str": 131, ".strtab": 131, ".debug_frame": 131, ".debug_info": 131, ".rel.debug_frame": 131, ".rel.debug_line": 131, ".symtab": 131, ".rel.debug_info": 131, ".debug_abbrev": 131, ".shstrtab": 131, ".rel.debug_aranges": 131, ".rel.debug_ranges": 119, ".debug_aranges": 131, ".comment": 131, ".text": 48, ".init.text": 4, ".rel.text": 7, ".rodata.str1.1": 2, ".rel.text.unlikely": 1, ".ARM.exidx": 3, ".text.unlikely": 1, ".ARM.extab.text.unlikely": 1, ".rel.init.text": 2, ".rel.ARM.exidx": 3, ".rel.ARM.exidx.text.unlikely": 1, ".ARM.exidx.text.unlikely": 1, ".rel__ksymtab": 1, "__ksymtab": 1, "__ksymtab_strings": 1, ".rel__param": 1, ".rodata": 1, ".data": 1, ".bss": 1, ".rel.rodata": 1, "__param": 1, ".modinfo": 1, ".rel.data": 1}

## 数据一致性（integrity）

- vmlinux_sha_ok = true
- vmlinux_size_ok = true
- violations：ko_list_count_mismatch

## 对照预登记阈值档判定（5.9 落档侧判定；汇总判定权在落档与 owner——本节供 owner 5.11 追认）

**预登记档**（owner 2026-12-19 确认：DEC-20261219-10 / D-20261219-01）：模块同名逐字节一致率 ≥95%（matched ≥100）；config 值差 ≤20、archive_only/rebuilt_only 各 ≤10；Image 字节数差 ≤8B、去除 banner 行后可打印字符串差集 = 0；banner 段①②④逐字相等、段③白名单形态（仅 REVISION 允许不同）。**失败出口：任一项低于档 = 判「异源」→ 该树否决 → 重新选树复议**（DEC-20261219-06 D1）。

**树 B 逐项判定**：

| 档位项 | 树 B 实测 | 判定 |
|---|---|---|
| 模块逐字节一致率 ≥95%（matched≥100） | all_equal/matched = 0/131 = **0.0%**（分母 131 ≥ 100 达标） | **低于档** |
| config 值差 ≤20 | 1（CONFIG_PLUGIN_HOSTCC: "g++"→""） | 达标 |
| archive_only / rebuilt_only 各 ≤10 | 3（DIAG_MHI、DIAG_OVER_PCIE、GCC_PLUGINS）/ 3（QCOM_QDSS_BRIDGE、QTI_HW_KEY、USB_QCOM_KS_BRIDGE） | 达标 |
| Image 字节数差 ≤8B | \|7,935,488 − 7,932,288\| = **3,200 B** | **低于档** |
| 字符串差集 = 0（去 banner 行） | unknown archive_only=**67** / rebuilt_only=**79**（known 两向 = 0） | **低于档** |
| banner 段①②④逐字 + 段③白名单 | 全等；段③两侧同为 "OpenWrt GCC 7.5.0 r0-76823685b" 形态；violations 无 | 达标 |

**失败出口判定**：模块一致率 / Image 尺寸 / 字符串差集三项保真档全低于档 → **树 B = 异源** → 按失败出口：该树否决 → 重新选树复议（owner 5.11 议）。

**数据注记**：
1. 模块比对统计与树 A **完全相同**（matched=131 / all_equal=0 / non_code_only=61 / code_diff=70 / archive_only=23 / rebuilt_only=14）；61 个模块代码节与生产逐字节一致（仅 .rel.*/.strtab/.symtab 层差异）→ 系统性缺口在重建环境侧而非单树源码侧的信号强烈。
2. Kconfig 面：树 B 距生产 config 面较树 A 略远（缺 3 项：DIAG_MHI/DIAG_OVER_PCIE/GCC_PLUGINS；多 3 项：QCOM_QDSS_BRIDGE/USB_QCOM_KS_BRIDGE/QTI_HW_KEY——OSS 树带更新的 SoC/QDSS 面）；config same_ratio 0.9964 略低于树 A 0.9972。
3. Image 差 −3,200B 略近于树 A（−3,328B）；双树 Image 总差仅 128B → 两镜像树源码近同。
4. 重build 独有字符串含 IPQ5321 / IP_HW_QDSS / Ramdump / forcing pcie_ssr 等（OSS 树较新 SoC 面）；生产独有含 3AP2MDM GPIO / PCIe RC 族等——驱动/功能面真实差异。
5. 判定同树 A：三项保真档全低于档 = 异源；择树差异（A config 面略优 / B Image 尺寸略近）不改变失败出口判定。