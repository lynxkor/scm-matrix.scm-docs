# 接口设计：运输任务接收（TMS → SRM，精简版）

## 1. 接口概述

| 项 | 内容 |
| --- | --- |
| 接口名称 | 运输任务接收（取货任务同步） |
| 接口编号 | 《TMS接口表》目录第 13 项；建议编码 `I-TM-SRM-01` |
| 发起方 | TMS |
| 数据方向 | TMS → SRM（单向） |
| 业务前提 | **任务由 TMS 生成，SRM 据本报文生成 ASN 单**；报文不带 ASN/外部订单号 |
| 触发时点 | 循环取货任务生成（配载确认）后实时推送；任务变更/取消重推 |
| 数据粒度 | 按「运输任务 × 供应商取货停靠点」逐供应商推送，每个供应商只收到自己的数据 |
| 幂等键 | `eventId`；业务去重 `taskNo + version` |
| 传输/认证 | HTTPS + JSON；OAuth2 Client Credentials 或 API Key + 签名 |

**一期范围**：仅循环取货-专车/循环取货-拼车任务；自送、循环配送（二期）、分段不走本接口。

## 2. 数据范围（最小集）

SRM 只需知道：**什么车、什么时候来、取什么物料（各多少）**，并据此生成 ASN。

| 数据 | 是否下发 | 说明 |
| --- | --- | --- |
| 运输任务号 | ✅ | 主键 |
| 车牌号 | ✅ | 门岗核验/识别 |
| 司机名称 | ✅ | 现场交接 |
| 司机电话（脱敏） | 可选 | 便于联系；不需要可不下发 |
| 预计取货时间 | ✅ | 备货截止参考 |
| **收货工厂** | ✅ | **SRM 无法自行确定，生成 ASN 必需** |
| 取货地址 | 可选 | 供应商仅有单一取货地址时可不带 |
| 物料明细 | ✅ | 物料编码、数量、单位（ASN 行来源） |
| 箱号 | ❌ | 本接口不下发；标签由 SRM 自行生成/打印（原接口表备注“TMS 生成箱号”已更正） |
| 物料名称/包装/件数/到货时间 | ❌ | SRM 可由物料主数据/自身规则取得 |
| ASN/外部订单号、计划号、承运商、重量体积 | ❌ | 备货与建 ASN 不需要 |

## 3. 事件清单

| eventType | 说明 | 触发 |
| --- | --- | --- |
| `PICKUP_TASK_CREATED` | 任务生成，首次下发 | 配载确认生成任务 |
| `PICKUP_TASK_UPDATED` | 车辆/司机/时间变更（全量快照，`version` 递增） | 任务变更 |
| `PICKUP_TASK_CANCELLED` | 任务取消 | TMS 任务/计划取消（仅执行侧；不含订单取消）；触发源=取消配载（PRD-TM-003 R-TM30）或计划取消，司机接单后不发送 |
| `PICKUP_STOP_ARRIVED` | 车辆到达供应商（可选） | 到场 |
| `PICKUP_COMPLETED` | 提货完成（可选） | 提货 |

> `eventType`、`eventId`、`version` 是技术必需：用于区分新建/变更/取消、防重推覆盖旧数据。
>
> **取消口径（2026-12-10）**：本接口只做 TMS→SRM 的任务取消通知；订单取消不通过本接口。ASN 由 SRM 据任务创建，任务取消后由 SRM 自行取消对应 ASN。TMS 不接收上游取消指令；司机接单后任务不取消，不发送 `PICKUP_TASK_CANCELLED`。

## 4. 报文结构

### 4.1 事件信封

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| eventId | string(64) | 是 | 全局唯一事件 ID，幂等键 |
| eventType | enum | 是 | 见第 3 章 |
| eventTime | datetime | 是 | 事件时间 |
| version | int | 是 | 任务版本号，每次变更 +1；SRM 只接受更大版本 |
| supplierCode | string(30) | 是 | 供应商编码（鉴权/路由） |

### 4.2 业务数据（data）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| taskNo | string(30) | 是 | 运输任务号 |
| taskStatus | enum | 是 | 待接单/待提货/运输中/已签收/已完成/已取消 |
| vehiclePlate | string(10) | 是 | 车牌号 |
| driverName | string(30) | 是 | 司机名称 |
| driverPhone | string(20) | 否 | 司机电话（默认脱敏） |
| estimatedPickupTime | datetime | 是 | 预计取货时间（ETA 优先，无 ETA 取计划到达开始） |
| receiveFactoryCode / receiveFactoryName | string | 是 | 收货工厂/仓库（生成 ASN 必需） |
| pickupAddressCode / pickupAddressName | string | 否 | 取货地址（供应商多地址时必填） |
| items | array | 是 | 物料明细，见 4.3 |

### 4.3 物料明细（items）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| materialCode | string(30) | 是 | 物料编码 |
| quantity | decimal(12,3) | 是 | 取货数量（按计量单位，允许小数，最多 3 位） |
| unit | string(10) | 是 | 计量单位 |

> **数量 vs 件数**：数量＝按物料计量单位的取货量（可小数，如 400.000 件/kg/m）；件数＝按包装单位计的包装件数（整数，如 40 箱/托，通常＝数量÷标准装箱数量向上取整，订单可手工覆盖）。SRM 生成 ASN 行以「数量＋单位」为准，件数不需要；若 ASN 需体现包装件数，可由物料包装关系换算或后续按需增加。

## 5. 字段来源

| 接口字段 | TMS 来源 |
| --- | --- |
| taskNo / taskStatus / vehiclePlate / driver | PRD-TM-004 运输任务主表 |
| estimatedPickupTime | 任务停靠点计划到达/预计到达 |
| receiveFactory | 运输计划/任务收货工厂（PRD-MD-013） |
| pickupAddress | 任务停靠点取货地址（PRD-MD-007） |
| materialCode / quantity / unit | 配载明细＋计划明细（订单快照） |

## 6. 幂等、顺序与重试

1. `eventId` 去重；同 `taskNo + version` 只处理一次（前提：同一任务同一供应商仅一个取货停靠点；若存在多停靠点，需增加 `stopSeq` 并以 `taskNo + stopSeq + version` 去重）。
2. 以 `version` 为准，旧版本丢弃；乱序时大版本覆盖。
3. 失败重试 3 次（1/5/15 分钟），仍失败进死信并告警；提供 `GET /pickup-tasks?supplierCode=&from=&to=` 查询补偿。
4. 同一任务多供应商拆多条消息，互不影响。

## 7. 安全

- HTTPS + OAuth2/签名；按 `supplierCode` 隔离，供应商只能看到自己的任务。
- 司机电话默认脱敏；报文不含其他供应商数据、价格与成本。

## 8. JSON 示例

```json
{
  "eventId": "evt-20261209-000001",
  "eventType": "PICKUP_TASK_CREATED",
  "eventTime": "2026-12-09 10:00:00",
  "version": 1,
  "supplierCode": "S-30002",
  "data": {
    "taskNo": "TT-20261209-0001",
    "taskStatus": "待接单",
    "vehiclePlate": "浙A·12345",
    "driverName": "王师傅",
    "driverPhone": "138****1234",
    "estimatedPickupTime": "2026-12-09 13:10:00",
    "receiveFactoryCode": "F-90001",
    "receiveFactoryName": "上海青浦工厂",
    "pickupAddressCode": "AD-80001",
    "pickupAddressName": "上海青浦工厂",
    "items": [
      { "materialCode": "MAT-10021", "quantity": 400.000, "unit": "件" }
    ]
  }
}
```

## 9. 配套反向接口（可选）

如仍需供应商“查看并确认（缺货风险/异常）”，另立 `I-SRM-TM-01`：taskNo、supplierCode、confirmStatus、缺货明细、备注。不影响本接口单向性。

## 10. 待确认项

| # | 问题 | 影响 |
| --- | --- | --- |
| Q1 | 司机电话是否需要 | 隐私与现场联系 |
| Q2 | 供应商是否存在多取货地址 | 决定 `pickupAddress` 是否必填 |
| Q3 | 供应商确认/缺货风险是否一期上线 | 决定反向接口排期 |

## 11. 与现有接口表的关系

- 对应《TMS接口表》目录第 13 项「运输任务接收（TMS→SRM）」。
- 本版去掉了 ASN/外部订单号、计划号、承运商、重量体积、物料名称、包装、件数、到货时间与箱号；保留任务号、车牌、司机、预计取货时间、物料明细（编码/数量/单位），并新增“收货工厂”（生成 ASN 必需）。箱号不在本接口范围内，标签由 SRM 自行生成/打印。
