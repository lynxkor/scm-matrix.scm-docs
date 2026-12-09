# 全功能 ER 图（图片版）

源文件：[ER图-全功能数据模型.md](../../ER图-全功能数据模型.md)（Mermaid 代码块为唯一数据源，本目录图片由源文件渲染生成）。

## 详细版（手工排版）

OMS 域另提供手工排版的详细版（分组底色、网格对齐、正交连线、主外键徽标、基数标注）：

| 文件 | 说明 |
| --- | --- |
| OMS-ER-详细版.svg | 矢量版，推荐用于评审与二次编辑 |
| OMS-ER-详细版.png | 2 倍分辨率（7120×3000），白底 |

TMS 域因实体较多（约 47 个），按分域四联图输出（同一版式：分组底色、网格对齐、正交连线、主外键徽标、基数标注）：

| 文件 | 覆盖实体 | 尺寸（PNG 2×） |
| --- | --- | --- |
| TMS-ER-01-基础资料.svg / .png | 司机、车辆、车队、路线、供应商组、路段、月台、道口、月台日历等 16 个 | 7120×2000 |
| TMS-ER-02-执行链.svg / .png | 运输计划/明细/段/停靠点、配载明细、运输任务、回单等 17 个 | 9000×2480 |
| TMS-ER-03-运营监控与策略.svg / .png | 组单批次/判定、异常池、承运商分配规则、系统参数、运力池视图等 11 个 | 7600×2240 |
| TMS-ER-04-入场协同.svg / .png | 入场预约、预约关联任务、变更记录、时段容量、打卡记录等 | 6600×1800 |

## 文件清单

| 源图 | SVG（矢量） | PNG（2×，宽 2600） |
| --- | --- | --- |
| 01 全域总览 | 01-全域总览.svg | 01-全域总览.png |
| 02 MDM 域 | 02-MDM域.svg | 02-MDM域.png |
| 03 OMS 域 | 03-OMS域.svg | 03-OMS域.png |
| 04 TMS 基础资料 | 04-TMS基础资料.svg | 04-TMS基础资料.png |
| 05 TMS 执行链 | 05-TMS执行链.svg | 05-TMS执行链.png |
| 06 TMS 运营监控与策略 | 06-TMS运营监控与策略.svg | 06-TMS运营监控与策略.png |
| 07 TMS 入场协同 | 07-TMS入场协同.svg | 07-TMS入场协同.png |
| 08 BMS 域 | 08-BMS域.svg | 08-BMS域.png |

## 格式选择

- **SVG**：推荐用于 Word/PPT 插图、Visio/Figma 二次编辑，任意缩放不失真；未嵌入字体，依赖本机中文字体。
- **PNG**：用于截图传播与评审材料；2 倍缩放、最大宽 2600px、白底。

## 重新生成

1. 从 `ER图-全功能数据模型.md` 提取第 N 个 mermaid 代码块为 `.mmd` 文件；
2. 使用 mermaid-cli 渲染（本机通过 Edge 作为渲染内核，配置 `puppeteerConfig.json` 指向 `msedge.exe`）：

```bash
mmdc -i 05-TMS执行链.mmd -o 05-TMS执行链.svg -p puppeteerConfig.json -c mermaid-config.json -b white --no-font-embed
mmdc -i 05-TMS执行链.mmd -o 05-TMS执行链.png -e png -s 2 --size 2600 -p puppeteerConfig.json -c mermaid-config.json -b white
```

可选参数：`-b transparent`（透明底）、`-t dark|neutral`（主题）、`-s 3`（更高清）、`--size 4000`（更大画幅）。
