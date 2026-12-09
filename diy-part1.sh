#!/bin/bash
# 追加 mihomo（nikki）feed：luci-app-nikki + mihomo 内核包，编译为 ipk 不进 rootfs
echo 'src-git nikki https://github.com/nikkinikki-org/OpenWrt-nikki.git' >>feeds.conf.default
