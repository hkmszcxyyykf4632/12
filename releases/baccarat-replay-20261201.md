# 指定起点逐口模拟与预测页加载显示

- 新增逐口模拟：起点为已展示口数（包含和局）。选26口只展示1至26口的大路和下三路，从27口开始投注或跳过，每次只显示一口。
- 仍使用同一靴8副牌、70口的顺序；可切换整靴回看。两种模拟分开记录。更换起点保存上一段，保留最近20段；历史靴保持原有最多20靴。
- 待投注需确认后开牌；跳过不生成投注本金、返还或盈亏。每笔净赔率在本口首次加入投注时固定。70口结束后停止投注。
- 本浏览器保存牌序、模拟进度、待投注、结算和复盘。刷新可继续，原版研究及逐口记录保留。
- 球队分析页修复加载或来源故障时结论区域看似空白的问题。加载、未匹配及错误提示在折叠区外显示；暂时读取失败保留上次成功读取的预测，不伪造记录。比赛身份匹配检查继续生效。

## 验证

2026-12-01：前端全部217项测试通过。覆盖26→27、跳过、28口结算、刷新、原牌序不变、和局计口、70口停止、旧数据迁移、赔率固定、错场拒绝和读取失败提示。

本地浏览器实际检查：390px手机宽度，无页面横向溢出；三条下路纵向分开。选26口、跳过27口、28口闲100模拟结算为返还200/净利100，统计为1口投注、1口跳过；刷新后停在29口待开。浏览器无脚本错误。随机牌靴结果仅为这次界面测试记录，不代表预测表现。

发布仅覆盖5个静态文件；逐一核对Git保存内容的长度和SHA256、生产旧版本；发布前备份，HTTP校验失败回滚。无服务器服务重启，无预测数据库改动。

## Production publication

Published 2026-12-01 00:25:09 +08:00 from commit `62e188fbad8727e56fd84079bc7c96fb1520d9c5`. Tencent command exited 0. Backup: `/var/backups/footballknow/baccarat-replay-20261130T162509Z`. All five public HTTPS files match the pinned manifest. No service restart or database change.

Public browser: selected prefix 26, skipped hand 27, observed next hand 28 and zero stake/return/profit. Reload retained cursor and skip record; no script errors. A refreshed Manchester City analysis page displayed its saved initial prediction and visible data timestamp with evidence collapsed. Full local settlement and mobile results are recorded above.
