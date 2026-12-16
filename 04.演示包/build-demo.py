#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
构建「OTWB 业务中台 · 原型演示包」

用法（任意目录均可）：
    python 04.演示包/build-demo.py

产物：
    04.演示包/OTWB原型演示/index.html     统一登录页（单文件，零外部依赖）
    04.演示包/OTWB原型演示/app.html       原型演示总览（登录后进入）
    04.演示包/OTWB原型演示/prototypes/    全部原型 HTML（按 03.PRD管理 目录分层）
    04.演示包/OTWB原型演示/docs/          对应 PRD Markdown（同目录分层）
    04.演示包/OTWB原型演示/README.txt     演示说明
    04.演示包/OTWB原型演示.zip            同内容压缩包（含顶层文件夹）

目录与清单均按源目录自动生成：模块＝03.PRD管理 顶层目录、分组＝其子目录（顶层文件归「根目录」）；
新增原型只需放入源目录即可，无需登记。CATALOG 仅用于补充演示文案（desc/rules/名称覆盖），
缺失条目不影响收录。
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import zipfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC_PRD = ROOT / "03.PRD管理"
LOGIN_SRC = ROOT / "02.原型管理" / "登录门户" / "OTWB-Web登录-原型.html"
OUT_NAME = "OTWB原型演示"
OUT = HERE / OUT_NAME
ZIP = HERE / f"{OUT_NAME}.zip"
PKG_VERSION = "V1.7"
BUILD_DATE = date.today().isoformat()

# ======================= 模块定义（展示顺序） =======================
MODULES = [
    {
        "code": "MDM", "short": "基础", "name": "基础资料 MDM", "en": "Master Data Management",
        "accent": "#009100", "weak": "#E9FAEB",
        "desc": "客户、供应商、承运商、地址、物料、托盘等 11 类主数据统一管理，一处维护、全服务共用",
    },
    {
        "code": "OMS", "short": "订单", "name": "订单管理 OMS", "en": "Order Management",
        "accent": "#2261DD", "weak": "#E9EEF9",
        "desc": "订单中心与策略管理：全渠道统一接单、订单流程编排（承运商由 TMS 计划侧匹配）",
    },
    {
        "code": "TMS", "short": "运输", "name": "运输管理 TMS", "en": "Transportation Management",
        "accent": "#B7791F", "weak": "#FAF3E6",
        "desc": "含司机、车辆、路线基础资料；运力实时监控与运输计划执行，从 OMS 合单计划到配载发运",
    },
    {
        "code": "BMS", "short": "结算", "name": "结算管理 BMS", "en": "Billing Management",
        "accent": "#008C8C", "weak": "#E1F5F3",
        "desc": "计费规则配置与结算单：按重量 / 体积 / 里程 / 趟次计费、车型定价与阶梯计价；按结算对象与周期归集任务运费并三视图核对",
    },
    {
        "code": "APP", "short": "移动端", "name": "司机端 APP", "en": "Driver App",
        "accent": "#094828", "weak": "#E7F5E7",
        "desc": "司机移动端业务入口：登录与工作台（预约/执行/消息/我的）、任务执行、入厂预约与排队扫码",
    },
]

# ======================= 原型清单（展示顺序 + 演示文案） =======================
CATALOG = [
    # ---- 基础资料 MDM（三类菜单，顺序=菜单展示顺序；客户主数据已下线，司机/车辆/路线已迁入 TMS 基础资料） ----
    {"id": "PRD-MD-002", "module": "MDM", "group": "合作伙伴", "name": "承运商主数据",
     "rules": "R-MD18~26",
     "desc": "承运商档案、结算信息、快递接口配置、授权租户、合同附件"},
    {"id": "PRD-MD-004", "module": "MDM", "group": "合作伙伴", "name": "供应商主数据",
     "rules": "R-MD36~41、75",
     "desc": "供应商档案、地址列表（引用地址主数据）、联系方式、授权租户"},
    {"id": "PRD-MD-003", "module": "MDM", "group": "货物与包装", "name": "物料主数据",
     "rules": "R-MD27、30~35",
     "desc": "物料档案、物料组、计量单位、SN 管理、危险品标识与类别、授权租户；不维护规格与包装，规格/包装见包装物料关系"},
    {"id": "PRD-MD-012", "module": "MDM", "group": "货物与包装", "name": "包装物料关系",
     "rules": "R-MD90~95、108、114、115",
     "desc": "工厂 + 物料的规格与包装唯一来源：装箱数量、包装长宽高、包装自重、单位物料净重、包装体积、单托收容箱数、托盘规格；可选引用托盘主数据带出托盘规格与箱托比例（R-MD114）；【匹配托盘】按包装尺寸批量回写未维护的托盘编号（R-MD115）；下游订单/计划按收货工厂+物料引用并快照"},
    {"id": "PRD-MD-014", "module": "MDM", "group": "货物与包装", "name": "托盘主数据",
     "rules": "R-MD109~113",
     "desc": "托盘规格与适配箱型：托盘长宽高、可装箱型长宽高、每层箱数、最高堆垛层数；自动计算箱托比例（箱/托）与满托总高，供包装物料关系引用"},
    {"id": "PRD-MD-009", "module": "MDM", "group": "货物与包装", "name": "物料供应商地址映射",
     "rules": "R-MD71~75、107",
     "desc": "物料 + 供应商唯一映射取货地址、工厂与运输类型（一期自送/循环取货-专车/循环取货-拼车；循环配送/分段二期预留），用于采购带出与订单运输类型判定"},
    {"id": "PRD-MD-007", "module": "MDM", "group": "地点与设施", "name": "地址主数据",
     "rules": "R-MD57~65",
     "desc": "地址、联系信息、电子围栏与经纬度自动定位、提货指引、授权租户"},
    {"id": "PRD-MD-010", "module": "MDM", "group": "地点与设施", "name": "区域主数据",
     "rules": "R-MD76~81",
     "desc": "区域定义、优先级、地址划分与适用租户；一个地址在一个租户下仅属一个区域"},
    {"id": "PRD-MD-013", "module": "MDM", "group": "地点与设施", "name": "工厂主数据",
     "rules": "R-MD96~99",
     "desc": "工厂编码与地址信息；地址引用地址主数据，工厂编码唯一、保存后不可修改"},

    # ---- 订单管理 OMS ----
    {"id": "PRD-OM-006", "module": "OMS", "group": "基础资料", "name": "单据类型",
     "rules": "R-OM46~R-OM49",
     "desc": "单据类型主数据：单据编码 / 名称 / 适用场景 / 是否启用；一期场景固定零部件，供订单类型、流程配置与合单规则统一引用"},
    {"id": "PRD-OM-001", "module": "OMS", "group": "订单中心", "name": "订单管理",
     "desc": "全渠道接单：主子表订单、多类型、订单来源按通道判定、场景固定零部件、收货工厂带出收货地址、包装物料关系、运输类型判定、审核发布、承运商匹配、发布失败重推、订单流程链路与节点状态、导入导出"},
    {"id": "PRD-OM-007", "module": "OMS", "group": "订单中心", "name": "订单池",
     "rules": "R-OM56~R-OM66",
     "desc": "上游接入单先入池校验、通过后自动下发建单；池单只读不可改单；主数据类错误补数据自动重校验、上游数据类错误作废退回；幂等接收与滞留预警"},
    {"id": "PRD-OM-008", "module": "OMS", "group": "订单中心", "name": "订单全链路监控",
     "rules": "R-OM75~R-OM80",
     "desc": "（一期暂缓·二期预留）从池单接收到结算的跨段聚合只读看板：订单进度（当前节点＋超时＋组单等待子状态）/ 池单双页签、下游列实时关联查询、链路详情时间线与全链路单据号追溯"},
    {"id": "PRD-TM-015", "module": "TMS", "group": "策略管理", "name": "承运商分配规则",
     "desc": "TMS 计划生成时匹配承运商：规则优先级与首个命中；区域 / 地址 / 运输方式 / 收货工厂 / 紧急度条件式匹配；唯一指定 / 轮询 / 按比例分配"},
    {"id": "PRD-OM-003", "module": "OMS", "group": "策略管理", "name": "订单流程配置",
     "desc": "按订单类型 / 运输方式（场景固定零部件）配置节点链路；固定起点、可跳过不可逆序；默认流程与快照"},
    {"id": "PRD-OM-004", "module": "OMS", "group": "策略管理", "name": "合单规则",
     "desc": "订单合单策略：合单条件与执行方式（定时/周期/发布时/手动）、装载率口径、合单监控异常处理"},
    {"id": "PRD-OM-005", "module": "OMS", "group": "策略管理", "name": "合单监控",
     "desc": "合单引擎执行监控：监控类型、异常级别与处理状态、检查器与动作、重推闭环"},

    # ---- 运输管理 TMS ----
    {"id": "PRD-TM-008", "module": "TMS", "group": "运输基础资料", "name": "司机主数据",
     "rules": "R-MD42~47",
     "desc": "司机档案、证件信息、所属承运商；原 PRD-MD-005 迁入"},
    {"id": "PRD-TM-009", "module": "TMS", "group": "运输基础资料", "name": "车辆主数据",
     "rules": "R-MD48~56、100~103",
     "desc": "车辆档案、VIN / 车牌 / GPS、核定载质量与容积、证照与危化品资质、司机列表与主驾；原 PRD-MD-006 迁入"},
    {"id": "PRD-TM-010", "module": "TMS", "group": "运输基础资料", "name": "路线主数据",
     "rules": "R-MD82~89、104",
     "desc": "路线定义（一期自送/循环取货-专车/循环取货-拼车；循环配送/分段二期预留）、覆盖区域与拼车车队、发货/收货地址、运输时效与优先级、匹配预览；原 PRD-MD-011 迁入"},
    {"id": "PRD-TM-017", "module": "TMS", "group": "运输基础资料", "name": "月台主数据",
     "rules": "R-MD66~67、R-MD69~70、R-MD108",
     "desc": "月台档案、所属工厂与自动带出的工厂地址；无导入导出，预约时段由预约模块维护；原 PRD-MD-008 迁入"},
    {"id": "PRD-TM-012", "module": "TMS", "group": "运输基础资料", "name": "车队主数据",
     "rules": "R-TM97~R-TM104",
     "desc": "承运商名下车辆的运力分组：车队归属承运商、车辆同源、一车一队；循环取货-拼车路线必选车队，随计划/任务带出"},
    {"id": "PRD-TM-011", "module": "TMS", "group": "运输基础资料", "name": "月台日历",
     "rules": "R-TM89~96",
     "desc": "按收货工厂＋月份维护月度作息（一厂一月一张启用日历）：当月逐日维护日期类型与班次，历史月份只读；按日期输出可预约时间窗口（无当月日历兜底 7×24）供入厂协同引用，含窗口预览"},
    {"id": "PRD-TM-001", "module": "TMS", "group": "调度执行", "name": "运力池管理",
     "desc": "按车辆 + 司机展开的实时运力监控；五态状态机；当前运单追溯；标记 / 解除维修"},
    {"id": "PRD-TM-002", "module": "TMS", "group": "计划管理", "name": "运输计划",
     "rules": "R-TM11~22、45~46、78~83、106~107",
     "desc": "一期自送/循环取货-专车/循环取货-拼车（分段自动拆段为二期预留）；计划头＋段＋停靠点；每段独立任务/承运商、段间交接；路线匹配与人工变更、部分配载、配载明细；箱标签快照、按标签号反查与追溯、导出"},
    {"id": "PRD-TM-003", "module": "TMS", "group": "调度执行", "name": "配载管理",
     "rules": "R-TM23~32、88",
     "desc": "按计划段配载；一单一车（OMS 订单整单同车，一车可装多订单）；循环取货-专车/拼车多停靠点装货；分段换车/换承运商交接（分段二期预留）；单订单超载阻断、混装与危险品校验、继续配载与取消回退"},
    {"id": "PRD-TM-004", "module": "TMS", "group": "调度执行", "name": "运输任务",
     "rules": "R-TM33~44、86~87、108~109、116~117",
     "desc": "任务按计划段生成；循环取货-专车/拼车多停靠点、逐点提货；段间交接；四页签详情；提货/签收/回单/结案；更换司机/车辆/收货地址；箱标签继承与按停靠点归属、状态回写与追溯；司机定位记录（提货/送达各一条，打卡复用）；GPS 轨迹与回放"},
    {"id": "PRD-TM-006", "module": "TMS", "group": "交付回单", "name": "回单管理",
     "rules": "R-TM55~65、110~111",
     "desc": "回单凭证管理：回单上传/补传/审核、签收状态与关联单据、附件与里程明细、箱标签核对与异常归属、超期未回单提醒"},
    {"id": "PRD-TM-013", "module": "TMS", "group": "交付回单", "name": "箱标签追溯",
     "rules": "R-TM112~115",
     "desc": "以箱标签号为主键，一屏追溯 OMS 订单→运输计划→运输任务→回单全链路；链路时间线、节点明细、关联单据与异常记录；只读实时聚合、不做扫码核对"},
    {"id": "PRD-TM-024", "module": "TMS", "group": "交付回单", "name": "运输任务对账单",
     "rules": "R-TM180~R-TM187",
     "desc": "非金额运输任务对账单：一个任务一张，任务/物料/供应商三视图，里程按毛重分摊（可切体积/数量/均摊），承运商确认/提异议与重发版本；一期不含金额与周期汇总"},
    {"id": "PRD-TM-014", "module": "TMS", "group": "入厂协同", "name": "预约工作台",
     "rules": "R-TM119~R-TM128、R-TM148~R-TM154",
     "desc": "入厂预约创建与管理：月台日历窗口、行=月台/列=时段的容量看板（容量=月台启用道口数）、超容放行、改约/取消、到场排队与叫号、实际道口扫码绑定/释放、PC 释放与任务结束兜底、紧急道口切换、司机端预约/排队/扫码"},
    {"id": "PRD-TM-016", "module": "TMS", "group": "运营监控", "name": "运输异常池",
     "rules": "R-TM140~R-TM147",
     "desc": "TMS 统一异常记录与闭环：承运商/路线未匹配、自动配载失败（拆段组单失败/段间交接差异/部分段取消为二期预留）；异常列表、详情、跳转处理、重试、忽略、自动闭环与导出"},
    {"id": "PRD-TM-021", "module": "TMS", "group": "计划管理", "name": "运输需求池",
     "rules": "R-TM156~R-TM162",
     "desc": "TMS 运输需求统一池化入口（一期仅循环取货订单入池，自送发布即生成计划不经池；不落独立需求单据）：组单批次记录（到期成批/立即下发/手动组单）、逐单判定明细与未成组原因、手动组单与容差临时覆盖、组单进度事件推送 OMS 全链路监控"},
    {"id": "PRD-TM-007", "module": "TMS", "group": "系统设置", "name": "系统参数配置",
     "rules": "R-TM66~77",
     "desc": "TMS 全局参数中心：路线匹配、计划重试、自动拆段（策略/段数/交接缓冲）、循环取货组单、运力池刷新、在途跟踪参数统一维护"},

    # ---- 结算管理 BMS ----
    {"id": "PRD-BM-001", "module": "BMS", "group": "计费管理", "name": "计费规则配置",
     "rules": "R-BM01~R-BM12",
     "desc": "费率合同下的计费规则：按重量 / 体积 / 里程 / 趟次，车型单价与阶梯计价，指定路线往返价，运费试算"},
    {"id": "PRD-BM-002", "module": "BMS", "group": "结算管理", "name": "结算单",
     "rules": "R-BM13~R-BM26",
     "desc": "按结算对象与结算周期归集 TMS 运输任务运费：任务/计划/订单三视图核对、待核价与异常提示、草稿→待确认→已确认→已结算"},

    # ---- 司机端 APP ----
    {"id": "PRD-APP-001", "module": "APP", "group": "司机端", "name": "司机端登录",
     "rules": "R-APP01~R-APP10",
     "desc": "账号密码/短信验证码双登录、首次强制改密、协议确认"},
    {"id": "PRD-APP-002", "module": "APP", "group": "司机端", "name": "司机端工作台",
     "rules": "R-APP11~R-APP21、R-APP35、R-APP53",
     "desc": "登录后底部导航：预约（待入厂/排队中、需预约未预约）、执行（执行中/未执行）、消息、我的；执行页待接单任务行内接单；入厂预约与执行分离，预约卡片直达 APP-005 打卡/排队/预约"},
    {"id": "PRD-APP-003", "module": "APP", "group": "司机端", "name": "司机端运输任务",
     "rules": "R-APP22~R-APP34、R-APP41、R-APP51",
     "desc": "任务详情与执行动作：自送/循环取货任务详情；取货点逐点提货（扫码双重校验+装车照片）；送达记录送达人/时间；需预约未预约时阻断送达并提示到工作台预约页；提货/送达上报定位与司机定位记录"},
    {"id": "PRD-APP-005", "module": "APP", "group": "司机端", "name": "司机端入厂预约",
     "rules": "R-APP42~R-APP50",
     "desc": "司机端入厂预约：新建/查看预约、到场登记（电子围栏）、排队详情/叫号、扫码绑定/解绑实际道口、PC 释放兜底；与 APP-002 预约页、APP-003 送达阻断联动"},
]

# ======================= 工具函数 =======================

def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_md_meta(md_path: Path | None) -> dict:
    """从 PRD Markdown 中提取版本号与标题名。"""
    meta = {"version": "V1.0", "name": ""}
    if not md_path or not md_path.exists():
        return meta
    text = read_text(md_path)
    m = re.search(r"^\|\s*版本\s*\|\s*(V[\d.]+)", text, re.M)
    if m:
        meta["version"] = m.group(1)
    m = re.search(r"^#\s+PRD-[A-Z]+-\d+\s+(.+?)\s*$", text, re.M)
    if m:
        meta["name"] = m.group(1).strip()
    return meta


# ======================= 目录 → 模块 / 分组 =======================
MODULE_BY_DIR = {
    "01-基础资料MDM": "MDM",
    "02-订单管理OMS": "OMS",
    "03-运输管理TMS": "TMS",
    "04-结算管理BMS": "BMS",
}
MODULE_ORDER = {"MDM": 0, "OMS": 1, "TMS": 2, "BMS": 3, "APP": 4}
GROUP_ORDER = {
    "MDM": ["合作伙伴", "货物与包装", "地点与设施"],
    "OMS": ["订单中心", "基础资料", "策略管理"],
    "TMS": ["计划管理", "调度执行", "交付回单", "运营监控", "运输基础资料", "策略管理", "入厂协同", "系统设置"],
    "BMS": ["根目录"],
    "APP": ["TMS-APP"],
}
ROOT_GROUP = "根目录"


def module_of(rel: Path) -> str:
    """按源目录顶层文件夹判定模块；TMS-APP 子目录归入司机端 APP。"""
    parts = rel.parts
    top = parts[0] if parts else ""
    if top == "03-运输管理TMS" and "TMS-APP" in parts:
        return "APP"
    return MODULE_BY_DIR.get(top, top)


def group_of(rel: Path) -> str:
    """分组＝模块下的子目录；模块顶层文件归「根目录」。"""
    parts = rel.parts
    return parts[1] if len(parts) > 2 else ROOT_GROUP


def group_rank(module: str, group: str) -> tuple[int, str]:
    order = GROUP_ORDER.get(module, [])
    return (order.index(group) if group in order else len(order), group)


def collect_sources() -> tuple[dict[str, Path], dict[str, Path]]:
    """收集原型与文档；同一 PRD 编号存在多个原型时，首个作为主原型，其余追加 -2/-3 编号。"""
    htmls: dict[str, Path] = {}
    docs: dict[str, Path] = {}
    by_base: dict[str, list[Path]] = {}
    for p in sorted(SRC_PRD.rglob("*-原型*.html")):
        if "（delete）" in p.name:
            continue
        m = re.match(r"^(PRD-[A-Z]+-\d+)", p.name)
        if m:
            by_base.setdefault(m.group(1), []).append(p)
    for base, paths in by_base.items():
        # 主原型优先：文件名不含「二期/周期」的排前面；其余作为扩展原型
        paths.sort(key=lambda p: (1 if ("二期" in p.name or "周期" in p.name) else 0, p.name))
        for i, p in enumerate(paths):
            htmls[base if i == 0 else f"{base}-{i + 1}"] = p
    for p in SRC_PRD.rglob("PRD-*.md"):
        m = re.match(r"^(PRD-[A-Z]+-\d+)", p.name)
        if m and m.group(1) not in docs:
            docs[m.group(1)] = p
    return htmls, docs


def build_entries(htmls: dict[str, Path], docs: dict[str, Path]) -> list[dict]:
    """按源目录扫描全部原型并生成清单；CATALOG 仅补充演示文案。"""
    meta_by_id = {item["id"]: item for item in CATALOG}
    entries: list[dict] = []
    known_modules = {m["code"] for m in MODULES}

    for key, html in htmls.items():
        fm = re.match(r"^(PRD-[A-Z]+-\d+)", html.name)
        base_id = fm.group(1) if fm else key
        md = docs.get(base_id)
        md_meta = parse_md_meta(md)
        rel = html.relative_to(SRC_PRD)
        module = module_of(rel)
        meta = meta_by_id.get(key, {})
        name = meta.get("name") or md_meta["name"] or re.sub(
            r"^PRD-[A-Z]+-\d+-|-原型\.html$", "", html.name)
        desc = meta.get("desc", "")
        if key != base_id and not meta.get("name"):
            suffix = html.stem[len(base_id):].lstrip("-")
            suffix = re.sub(r"-原型.*$", "", suffix)
            if md_meta["name"] and suffix.startswith(md_meta["name"]):
                suffix = suffix[len(md_meta["name"]):].lstrip("-")
            if "二期" in html.name and "二期" not in suffix:
                suffix += "（二期）"
            if suffix:
                name = md_meta["name"] + " · " + suffix
                if not desc:
                    desc = "同编号扩展原型：" + suffix
        entries.append({
            "id": key,
            "name": name,
            "module": module,
            "group": group_of(rel),
            "desc": desc,
            "rules": meta.get("rules", ""),
            "version": md_meta["version"],
            "file": html.name,                       # 原型内 navTo 以文件名发送跳转
            "path": rel.as_posix(),                  # 演示包 prototypes/ 下的相对路径
            "doc": md.relative_to(SRC_PRD).as_posix() if md else "",
            "_src_html": html,
            "_src_md": md,
        })
        if module not in known_modules:
            MODULES.append({
                "code": module, "short": "其他", "name": module, "en": "",
                "accent": "#6B7280", "weak": "#F3F4F6",
                "desc": "未在源目录顶层登记的模块",
            })
            known_modules.add(module)
            print(f"[提示] 自动登记未识别模块目录：{module}")

    for pid in meta_by_id:
        if pid not in htmls:
            print(f"[提示] CATALOG 文案条目无对应原型（不影响打包）：{pid}")

    entries.sort(key=lambda e: (
        MODULE_ORDER.get(e["module"], 99),
        group_rank(e["module"], e["group"]),
        e["id"],
    ))
    return entries


def copy_assets(entries: list[dict]) -> None:
    """按源目录层级复制：prototypes/ 与 docs/ 均镜像 03.PRD管理 目录树。

    目录结构与源一致，原型内的 REL 相对跳转无需改写；app.html 通过 path 打开。
    """
    for e in entries:
        dst = OUT / "prototypes" / e["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        html = e["_src_html"].read_text(encoding="utf-8")
        dst.write_text(html, encoding="utf-8")
        if e["_src_md"]:
            mdst = OUT / "docs" / e["doc"]
            mdst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(e["_src_md"], mdst)


def write_readme(entries: list[dict]) -> None:
    by_mod: dict[str, list[dict]] = {}
    for e in entries:
        by_mod.setdefault(e["module"], []).append(e)

    lines = [
        "OTWB 业务中台 · 原型演示包 " + PKG_VERSION,
        "构建日期：" + BUILD_DATE,
        "",
        "一、这是什么",
        f"- 共 {len(entries)} 个高保真交互原型，覆盖" + "、".join(m["name"] for m in MODULES) + f"，共 {len(MODULES)} 个模块",
        "- 每个原型均为单文件 HTML（CSS / JS 全部内联），零外部依赖，可完全离线演示",
        "- 附带统一登录页 index.html、演示总览 app.html 与对应 PRD 文档（docs/，Markdown 原文）",
        "",
        "二、如何演示",
        "1. 解压整个文件夹（请保留目录结构，不要只拷贝 index.html）",
        "2. 使用 Chrome 或 Edge 双击打开 index.html —— 进入集团物流 OTWB 统一登录页",
        "3. 手机号 / 密码已预填（19999999999 / Leapmotor@123）；任意 11 位手机号 + 任意密码均可登录",
        "4. 登录后进入原型总览：点击卡片或左侧导航切换，右侧内嵌预览",
        "5. 投影演示用右上角【⛶ 全屏】；需要独立窗口时点【新窗口打开】；【退出】返回登录页",
        "",
        "三、快捷操作",
        "← / →      切换上一个 / 下一个原型",
        "☰ 导航     收起 / 展开左侧导航",
        "⛶ 全屏     整页全屏，适合投影",
        "文档       打开该原型对应的 PRD Markdown",
        "搜索框     按编号 / 名称 / 说明 / 分组搜索",
        "退出       清除演示登录身份，返回登录页",
        "",
        "四、演示建议路线",
        "登录：统一登录页（index.html）→ 演示总览（app.html）",
        "基础资料：客户 / 承运商 / 供应商 → 物料 / 包装物料关系 / 托盘 → 地址 / 区域 / 月台 / 工厂",
        "订单：订单管理（接单）→ 订单流程配置",
        "运输基础资料：司机 / 车辆 / 路线",
        "运输：运力池管理（看运力）→ 运输计划（合单计划 / 配载）→ 运输任务 → 回单",
        "策略与参数：路线匹配规则 → 承运商分配规则 → 系统参数配置",
        "运营监控：运输异常池（异常跟踪与闭环）→ 循环组单监控（组单批次、逐单判定明细与手动组单）",
        "结算：计费规则配置（按重量 / 体积 / 里程 / 趟次）→ 运费试算 → 结算单（任务/计划/订单三视图核对）",
        "司机端：登录 → 工作台（底部导航：预约 / 执行 / 消息 / 我的）→ 预约（待入厂/排队中、需预约未预约）→ 执行（执行中/未执行）",
        "",
        "五、注意事项",
        "- 登录页为演示 Mock：不校验账号密码，登录态仅写入浏览器 localStorage，不产生真实认证",
        "- 原型为静态 Mock 数据，不依赖后台服务，所有操作不产生真实业务数据",
        "- 部分浏览器会限制本地文件的 iframe 内嵌；若右侧空白，请使用【新窗口打开】",
        "- docs/ 内为 PRD Markdown 原文，浏览器以纯文本展示，便于对照字段与规则",
        "- 重新构建：在仓库根目录运行  python 04.演示包/build-demo.py",
        "",
        "六、原型清单",
    ]
    for m in MODULES:
        items = by_mod.get(m["code"], [])
        lines.append("")
        lines.append(f"{m['name']}（{len(items)} 个）")
        for e in items:
            doc = "，含 PRD 文档" if e["doc"] else ""
            lines.append(f"  - {e['id']}  {e['name']}  {e['version']}{doc}")
    lines.append("")
    (OUT / "README.txt").write_text("\r\n".join(lines), encoding="utf-8")


def write_zip() -> None:
    """生成压缩包。文件被其他进程占用（无法删除/替换）时退回原地覆盖，避免构建中断。"""
    tmp = ZIP.with_name(ZIP.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(OUT.rglob("*")):
            if f.is_file():
                zf.write(f, arcname=f"{OUT_NAME}/{f.relative_to(OUT).as_posix()}")
    try:
        tmp.replace(ZIP)
    except PermissionError:
        with open(ZIP, "wb") as dst, open(tmp, "rb") as src:
            shutil.copyfileobj(src, dst)
        tmp.unlink()
        print(f"[提示] 压缩包被占用，已原地覆盖：{ZIP.name}")


# ======================= 演示入口模板 =======================
INDEX_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>OTWB 业务中台 · 原型演示</title>
<style>
  :root {
    --bg: #F5F6F5; --panel: #FFFFFF;
    --ink: #0A0E0A; --sub: #3B3E3B; --muted: #9D9F9D;
    --line: #E6E6E5; --line-soft: #F6F6F5;
    --brand: #009100; --brand-hover: #00A800; --brand-dark: #007400;
    --brand-weak: #E9FAEB; --brand-edge: #B7E0B9;
    --blue: #2261DD; --blue-weak: #E9EEF9;
    --yellow-weak: #FAF6EA;
    --shadow-sm: 0 1px 2px rgba(10, 14, 10, .06);
    --shadow-md: 0 8px 22px rgba(10, 14, 10, .10);
    --radius: 8px; --radius-sm: 4px; --radius-pill: 999px;
    --t-fast: .15s ease;
  }
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  [hidden] { display: none !important; }
  html, body { height: 100%; }
  body { color: var(--sub); background: var(--bg); line-height: 1.5; overflow: hidden;
         font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
         font-size: 14px; }
  button, input { font: inherit; color: inherit; }
  button { cursor: pointer; }
  button:disabled { cursor: not-allowed; opacity: .42; }

  /* ===== 顶栏 ===== */
  .topbar { height: 60px; flex-shrink: 0; background: var(--panel); border-bottom: 1px solid var(--line);
            display: flex; align-items: center; gap: 14px; padding: 0 16px; position: relative; z-index: 10; }
  .brand { display: flex; align-items: center; gap: 10px; min-width: 0; border: 0; background: none; padding: 0; text-align: left; }
  .brand-mark { width: 34px; height: 34px; border-radius: var(--radius); display: grid; place-items: center;
                color: #fff; font-weight: 700; font-size: 13px; letter-spacing: .5px;
                background: linear-gradient(135deg, var(--brand), #00B512); flex-shrink: 0; box-shadow: var(--shadow-sm); }
  .brand-t { display: block; font-size: 15px; font-weight: 700; color: var(--ink); line-height: 1.2; white-space: nowrap; }
  .brand-s { display: block; font-size: 11.5px; color: var(--muted); white-space: nowrap; }
  .divider { width: 1px; height: 26px; background: var(--line); flex-shrink: 0; }
  .current { min-width: 0; flex: 1; }
  .current-t { font-size: 14px; font-weight: 600; color: var(--ink); line-height: 1.3;
               white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .current-m { font-size: 11.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .actions { margin-left: auto; display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .user-chip { display: inline-flex; align-items: center; gap: 6px; padding: 0 2px;
               font-size: 12px; color: var(--sub); white-space: nowrap; }
  .user-chip .uava { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center;
                     color: #fff; font-size: 10px; font-weight: 700; letter-spacing: .3px;
                     background: linear-gradient(135deg, var(--brand), #00B512); flex-shrink: 0; }
  .btn { height: 30px; padding: 0 11px; border: 1px solid var(--line); border-radius: 6px;
         color: var(--sub); background: #fff; display: inline-flex; align-items: center; gap: 5px;
         font-size: 12.5px; line-height: 1; transition: all var(--t-fast); white-space: nowrap; }
  .btn:hover:not(:disabled) { border-color: var(--brand); color: var(--brand); }
  .btn.primary { color: #fff; border-color: var(--brand); background: var(--brand); }
  .btn.primary:hover:not(:disabled) { background: var(--brand-hover); border-color: var(--brand-hover); color: #fff; }
  .btn.icon { padding: 0; width: 30px; justify-content: center; font-size: 16px; }
  .stepper { display: inline-flex; }
  .stepper .btn:first-child { border-radius: 6px 0 0 6px; }
  .stepper .btn:last-child { border-radius: 0 6px 6px 0; margin-left: -1px; }

  /* ===== 主体布局 ===== */
  .layout { height: calc(100vh - 60px); display: grid; grid-template-columns: 276px minmax(0, 1fr);
            transition: grid-template-columns .2s ease; }
  .layout.nav-hidden { grid-template-columns: 0 minmax(0, 1fr); }
  .layout.nav-hidden .sidebar { opacity: 0; pointer-events: none; }

  /* ===== 左侧导航 ===== */
  .sidebar { background: var(--panel); border-right: 1px solid var(--line); display: flex; flex-direction: column;
             min-width: 0; overflow: hidden; opacity: 1; transition: opacity .15s ease; }
  .side-top { padding: 12px 12px 0; flex-shrink: 0; }
  .mods { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; background: var(--line-soft);
          border: 1px solid var(--line); border-radius: 8px; padding: 4px; margin-bottom: 8px; }
  .mod { height: 26px; border: 0; background: none; border-radius: 5px; font-size: 11.5px; color: var(--sub);
         display: inline-flex; align-items: center; justify-content: center; gap: 3px; padding: 0 2px; }
  .mod b { font-size: 10px; color: var(--muted); font-weight: 600; }
  .mod:hover { color: var(--brand-dark); }
  .mod.active { background: #fff; color: var(--ink); font-weight: 600; box-shadow: var(--shadow-sm); }
  .mod.active b { color: var(--brand-dark); }
  .side-search input { width: 100%; height: 32px; padding: 0 12px; border: 1px solid var(--line);
                       border-radius: 6px; font-size: 13px; color: var(--ink); background: #fff;
                       outline: none; transition: border-color var(--t-fast); }
  .side-search input:focus { border-color: var(--brand); }
  .side-search input::placeholder { color: var(--muted); }
  .nav { flex: 1; overflow-y: auto; padding: 0 8px 12px; }
  .nav-group { margin-top: 12px; }
  .nav-group-t { padding: 0 8px 4px; font-size: 12px; color: var(--muted); font-weight: 700;
                 display: flex; align-items: center; justify-content: space-between; }
  .nav-group-t span { font-weight: 400; }
  .nav-sub { padding: 6px 8px 3px; font-size: 10.5px; color: var(--muted); letter-spacing: .3px;
             display: flex; align-items: center; gap: 6px; cursor: pointer; user-select: none; border-radius: 4px; }
  .nav-sub:hover { color: var(--brand); background: var(--line-soft); }
  .nav-sub .arr { font-size: 9px; display: inline-block; transition: transform var(--t-fast); }
  .nav-sub.open .arr { transform: rotate(90deg); }
  .nav-sub .cnt { margin-left: auto; font-weight: 400; }
  .nav-subs.collapsed { display: none; }
  .nav-item { width: 100%; text-align: left; background: none; border: 0; border-radius: 6px;
              padding: 8px 10px; display: block; transition: background var(--t-fast); margin-bottom: 2px; }
  .nav-item:hover { background: var(--line-soft); }
  .nav-item.active { background: var(--brand-weak); }
  .nav-row1 { display: flex; align-items: center; gap: 6px; min-width: 0; }
  .nav-name { font-size: 13px; font-weight: 600; color: var(--ink); white-space: nowrap;
              overflow: hidden; text-overflow: ellipsis; }
  .nav-item.active .nav-name { color: var(--brand-dark); }
  .nav-id { font-size: 10.5px; font-family: "SF Mono", Consolas, monospace; color: var(--muted); margin-left: auto; white-space: nowrap; }
  .nav-desc { font-size: 11px; color: var(--muted); margin-top: 3px; line-height: 1.45;
              display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .ver { display: inline-flex; align-items: center; height: 17px; padding: 0 6px; border-radius: var(--radius-pill);
         font-size: 10.5px; font-weight: 600; color: var(--brand-dark); background: var(--brand-weak);
         border: 1px solid var(--brand-edge); flex-shrink: 0; }
  .side-foot { padding: 10px 12px 12px; border-top: 1px solid var(--line-soft); font-size: 11.5px; color: var(--muted); line-height: 1.6; flex-shrink: 0; }
  .side-foot b { color: var(--sub); font-weight: 600; }

  /* ===== 预览区 ===== */
  .viewer { min-width: 0; display: flex; flex-direction: column; background: var(--bg); }
  .hint { flex-shrink: 0; display: flex; align-items: center; gap: 8px; padding: 7px 12px;
          background: var(--yellow-weak); border-bottom: 1px solid #EFE3BF; color: #8C6D12; font-size: 12px; }
  .hint a { color: var(--blue); text-decoration: none; }
  .hint a:hover { text-decoration: underline; }
  .hint .close { margin-left: auto; border: 0; background: none; color: #8C6D12; font-size: 15px; line-height: 1; }
  .hint .kbd { font-family: "SF Mono", Consolas, monospace; background: #fff; border: 1px solid #E5D6AE;
               border-radius: 3px; padding: 0 4px; font-size: 10.5px; }
  #frameWrap { flex: 1; min-height: 0; background: var(--bg); position: relative; overflow: auto; }
  #frameWrap.viewing { overflow: hidden; background: #fff; }
  #frameWrap iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; display: block; background: #fff; }

  /* ===== 总览页 ===== */
  .overview { max-width: 1200px; margin: 0 auto; padding: 24px 28px 60px; }
  .hero { position: relative; overflow: hidden; border: 1px solid var(--line); border-radius: 14px;
          padding: 26px 30px 24px; background: linear-gradient(120deg, #fff 0%, #F2FAF3 52%, #EDF3FC 100%); }
  .hero::after { content: ""; position: absolute; right: -50px; top: -70px; width: 240px; height: 240px;
                 border-radius: 50%; background: radial-gradient(circle, rgba(0,145,0,.12), transparent 68%); }
  .hero-eyebrow { font-size: 11.5px; font-weight: 700; letter-spacing: 1.5px; color: var(--brand-dark); }
  .hero h1 { font-size: 24px; line-height: 1.32; color: var(--ink); font-weight: 700; margin: 8px 0 6px; }
  .hero-sub { font-size: 13px; color: var(--sub); max-width: 800px; }
  .hero-stats { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
  .stat { background: #fff; border: 1px solid var(--line); border-radius: var(--radius-pill);
          padding: 5px 12px; font-size: 12px; color: var(--sub); }
  .stat b { color: var(--ink); font-weight: 700; margin-right: 3px; }
  .mod-sec { margin-top: 28px; }
  .mod-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
  .mod-badge { width: 36px; height: 36px; border-radius: 9px; display: grid; place-items: center;
               color: #fff; font-weight: 700; font-size: 12px; letter-spacing: .5px; flex-shrink: 0; }
  .mod-info { min-width: 0; }
  .mod-title { font-size: 15px; font-weight: 700; color: var(--ink); line-height: 1.3; }
  .mod-en { font-size: 11px; font-weight: 400; color: var(--muted); margin-left: 5px; }
  .mod-desc { font-size: 12px; color: var(--muted); margin-top: 2px; }
  .mod-count { margin-left: auto; flex-shrink: 0; font-size: 12px; color: var(--muted); background: #fff;
               border: 1px solid var(--line); padding: 2px 10px; border-radius: var(--radius-pill); }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(268px, 1fr)); gap: 12px; }
  .tile { text-align: left; background: #fff; border: 1px solid var(--line); border-radius: 10px;
          padding: 13px 14px 12px; display: flex; flex-direction: column; gap: 6px;
          transition: border-color var(--t-fast), box-shadow var(--t-fast), transform var(--t-fast); }
  .tile:hover { border-color: var(--c); box-shadow: var(--shadow-md); transform: translateY(-1px); }
  .tile-top { display: flex; align-items: center; gap: 8px; }
  .tile-id { font-family: "SF Mono", Consolas, monospace; font-size: 10.5px; color: var(--muted); }
  .tile-top .ver { margin-left: auto; }
  .tile-name { font-size: 14px; font-weight: 700; color: var(--ink); }
  .tile-desc { font-size: 12px; color: var(--muted); line-height: 1.55; min-height: 37px;
               display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .tile-foot { display: flex; align-items: center; gap: 8px; margin-top: 2px; }
  .tile-group { font-size: 10.5px; color: var(--muted); background: var(--line-soft); border-radius: 4px; padding: 1px 6px; }
  .tile-go { margin-left: auto; font-size: 11.5px; font-weight: 600; color: var(--c); }
  .overview-tip { margin-top: 30px; padding: 14px 18px; background: #fff; border: 1px dashed var(--line);
                  border-radius: 10px; font-size: 12.5px; color: var(--muted); line-height: 1.8; }
  .overview-tip b { color: var(--sub); }
  .overview-tip .kbd { font-family: "SF Mono", Consolas, monospace; background: var(--line-soft);
                       border: 1px solid var(--line); border-radius: 3px; padding: 0 5px; font-size: 11px; color: var(--sub); }

  /* ===== 空状态 ===== */
  .empty { display: grid; place-items: center; text-align: center; padding: 48px 24px; }
  .empty h3 { font-size: 14px; color: var(--sub); margin-bottom: 4px; }
  .empty p { font-size: 12.5px; color: var(--muted); }

  /* ===== 窄屏 ===== */
  @media (max-width: 1180px) {
    .brand-s { display: none; }
    .btn { padding: 0 8px; }
  }
  @media (max-width: 980px) {
    .layout { grid-template-columns: 230px minmax(0, 1fr); }
    .current { display: none; }
    .divider { display: none; }
  }
</style>
</head>
<body>

<div class="topbar">
  <button class="brand" id="brandBtn" title="返回总览">
    <span class="brand-mark">OT</span>
    <span>
      <span class="brand-t">OTWB 业务中台 · 原型演示</span>
      <span class="brand-s" id="brandSub">统一演示入口</span>
    </span>
  </button>
  <div class="divider"></div>
  <div class="current">
    <div class="current-t" id="currentTitle">原型总览</div>
    <div class="current-m" id="currentMeta"></div>
  </div>
  <div class="actions">
    <span class="user-chip" id="userChip" hidden></span>
    <button class="btn" id="btnHome" title="返回原型总览">⌂ 总览</button>
    <div class="stepper">
      <button class="btn icon" id="btnPrev" title="上一个原型（←）" disabled>‹</button>
      <button class="btn icon" id="btnNext" title="下一个原型（→）" disabled>›</button>
    </div>
    <button class="btn" id="btnToggle" title="显示 / 隐藏左侧导航">☰ 导航</button>
    <button class="btn" id="btnFull" title="全屏演示">⛶ 全屏</button>
    <button class="btn" id="btnRefresh" title="重新加载当前原型" disabled>⟳ 刷新</button>
    <button class="btn" id="btnDoc" title="打开对应 PRD 文档（Markdown）" disabled>文档</button>
    <button class="btn primary" id="btnNew" title="在新标签页打开当前原型" disabled>新窗口打开</button>
    <button class="btn" id="btnLogout" title="退出登录，返回登录页">退出</button>
  </div>
</div>

<div class="layout" id="layout">
  <aside class="sidebar">
    <div class="side-top">
      <div class="mods" id="mods"></div>
      <div class="side-search">
        <input type="text" id="search" placeholder="搜索编号 / 名称 / 说明…" autocomplete="off">
      </div>
    </div>
    <nav class="nav" id="nav"></nav>
    <div class="side-foot" id="sideFoot"></div>
  </aside>

  <section class="viewer">
    <div class="hint" id="hint" hidden>
      <span>正在内嵌预览，部分浏览器可能限制本地文件内嵌；如右侧空白请点【新窗口打开】。</span>
      <a href="javascript:;" id="hintOpen">新窗口打开</a>
      <span><span class="kbd">←</span> <span class="kbd">→</span> 切换原型</span>
      <button class="close" id="hintClose" title="关闭提示">✕</button>
    </div>
    <div id="frameWrap">
      <div class="overview" id="overview"></div>
    </div>
  </section>
</div>

<script>
/* ================= 数据（由 build-demo.py 生成） ================= */
const DATA = /*__DATA__*/;

const PROTOS = DATA.protos;

/* 原型内左侧菜单跳转：原型内 navTo() 以文件名通知父窗口，
   由父窗口按文件名匹配后切换 iframe（目录分层不影响匹配） */
window.navFromProto = function (file) {
  const i = PROTOS.findIndex(p => p.file === file);
  if (i >= 0) load(i);
  else console.warn('[演示包] 未找到原型：' + file);
};

/* 跨 iframe（file:// 下父窗口不可直连）时由原型内 navTo 发 postMessage 通知切换 */
window.addEventListener('message', function (ev) {
  const d = ev.data || {};
  if (d && d.otwbNav) window.navFromProto(d.otwbNav);
});
const MODULES = DATA.modules;
const MOD = Object.fromEntries(MODULES.map(m => [m.code, m]));

const $ = id => document.getElementById(id);
let current = -1;
let moduleFilter = 'all';
let keyword = '';
const collapsedGroups = new Set();   /* 折叠的分组：key = 模块码|分组名 */

const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));

function match(p, kw) {
  if (!kw) return true;
  return (p.id + ' ' + p.name + ' ' + p.desc + ' ' + p.group).toLowerCase().includes(kw);
}

function groupsOf(list) {
  const out = [];
  list.forEach(p => { if (!out.includes(p.group)) out.push(p.group); });
  return out;
}

/* ================= 模块切换 ================= */
function renderTabs() {
  const wrap = $('mods');
  const tabs = [{ code: 'all', short: '全部' }].concat(MODULES);
  wrap.innerHTML = tabs.map(m => {
    const count = m.code === 'all' ? PROTOS.length : PROTOS.filter(p => p.module === m.code).length;
    return `<button class="mod ${moduleFilter === m.code ? 'active' : ''}" data-mod="${esc(m.code)}">${esc(m.short)}<b>${count}</b></button>`;
  }).join('');
  wrap.querySelectorAll('.mod').forEach(btn => btn.addEventListener('click', () => {
    moduleFilter = btn.dataset.mod;
    renderTabs();
    renderNav();
    renderOverview();
  }));
}

/* ================= 左侧导航 ================= */
function renderNav() {
  const nav = $('nav');
  const kw = keyword.trim().toLowerCase();
  const mods = moduleFilter === 'all' ? MODULES : MODULES.filter(m => m.code === moduleFilter);
  let html = '';
  let total = 0;

  mods.forEach(m => {
    const list = PROTOS.map((p, i) => ({ p, i }))
      .filter(x => x.p.module === m.code && match(x.p, kw));
    if (!list.length) return;
    total += list.length;
    html += `<div class="nav-group"><div class="nav-group-t">${esc(m.name)}<span>${list.length}</span></div>`;
    groupsOf(list.map(x => x.p)).forEach(g => {
      const items = list.filter(x => x.p.group === g);
      const key = m.code + '|' + g;
      const hasActive = items.some(x => x.i === current);
      /* 搜索时全部展开；正在浏览原型时仅当前分组展开；总览时按用户手动折叠状态 */
      const isCollapsed = kw ? false
        : (current >= 0 ? !hasActive : collapsedGroups.has(key));
      html += `<div class="nav-sub${isCollapsed ? '' : ' open'}" data-key="${esc(key)}">
                 <span class="arr">▶</span>${esc(g)}<span class="cnt">${items.length}</span></div>`;
      html += `<div class="nav-subs${isCollapsed ? ' collapsed' : ''}">` + items.map(({ p, i }) => `
        <button class="nav-item ${i === current ? 'active' : ''}" data-idx="${i}" title="${esc(p.id)} ${esc(p.name)}">
          <div class="nav-row1">
            <span class="nav-name">${esc(p.name)}</span>
            <span class="ver">${esc(p.version)}</span>
            <span class="nav-id">${esc(p.id.replace(/^PRD-/, ''))}</span>
          </div>
          <div class="nav-desc">${esc(p.desc)}</div>
        </button>`).join('') + `</div>`;
    });
    html += '</div>';
  });

  if (!total) {
    html = `<div class="empty"><div><h3>未找到匹配的原型</h3><p>请调整搜索关键词或模块筛选</p></div></div>`;
  }
  nav.innerHTML = html;
  nav.querySelectorAll('.nav-item').forEach(btn => btn.addEventListener('click', () => load(+btn.dataset.idx)));
  nav.querySelectorAll('.nav-sub').forEach(h => h.addEventListener('click', () => {
    const wrap = h.nextElementSibling;
    if (!wrap || !wrap.classList.contains('nav-subs')) return;
    const key = h.dataset.key;
    const willCollapse = !wrap.classList.contains('collapsed');
    wrap.classList.toggle('collapsed', willCollapse);
    h.classList.toggle('open', !willCollapse);
    willCollapse ? collapsedGroups.add(key) : collapsedGroups.delete(key);
  }));
  const active = nav.querySelector('.nav-item.active');
  if (active) active.scrollIntoView({ block: 'nearest' });
}

/* ================= 总览页 ================= */
function renderOverview() {
  const ov = $('overview');
  if (current >= 0) return; /* 正在看原型时不重建总览 */
  const kw = keyword.trim().toLowerCase();
  const mods = moduleFilter === 'all' ? MODULES : MODULES.filter(m => m.code === moduleFilter);
  let html = `
    <div class="hero">
      <div class="hero-eyebrow">OTWB 业务中台 · 产品原型</div>
      <h1>一体化物流业务中台 · 高保真原型演示</h1>
      <p class="hero-sub">覆盖基础资料、订单、运输、结算四大服务；${PROTOS.length} 个交互原型全部为单文件 HTML，CSS / JS 内联、零外部依赖，可完全离线演示。</p>
      <div class="hero-stats">
        <span class="stat"><b>${MODULES.length}</b>个业务模块</span>
        <span class="stat"><b>${PROTOS.length}</b>个高保真原型</span>
        <span class="stat"><b>100%</b>离线可运行</span>
        <span class="stat"><b>${esc(DATA.package.version)}</b>演示包 · ${esc(DATA.package.built)} 构建</span>
      </div>
    </div>`;

  let shown = 0;
  mods.forEach(m => {
    const list = PROTOS.map((p, i) => ({ p, i }))
      .filter(x => x.p.module === m.code && match(x.p, kw));
    if (!list.length) return;
    shown += list.length;
    html += `
      <section class="mod-sec">
        <div class="mod-head">
          <span class="mod-badge" style="background:${esc(m.accent)}">${esc(m.code)}</span>
          <div class="mod-info">
            <div class="mod-title">${esc(m.name)}<span class="mod-en">${esc(m.en)}</span></div>
            <div class="mod-desc">${esc(m.desc)}</div>
          </div>
          <span class="mod-count">${list.length} 个原型</span>
        </div>
        <div class="tiles">
          ${list.map(({ p, i }) => `
            <button class="tile" data-idx="${i}" style="--c:${esc(m.accent)}">
              <div class="tile-top"><span class="tile-id">${esc(p.id)}</span><span class="ver">${esc(p.version)}</span></div>
              <div class="tile-name">${esc(p.name)}</div>
              <div class="tile-desc">${esc(p.desc)}</div>
              <div class="tile-foot"><span class="tile-group">${esc(p.group)}</span><span class="tile-go">打开原型 →</span></div>
            </button>`).join('')}
        </div>
      </section>`;
  });

  if (!shown) {
    html = `<div class="empty" style="padding-top:120px"><div><h3>未找到匹配的原型</h3><p>请调整搜索关键词或模块筛选</p></div></div>`;
  } else if (!kw && moduleFilter === 'all') {
    html += `
      <div class="overview-tip">
        <b>演示提示：</b>点击任意卡片进入原型；左侧可切换模块与搜索。投影演示建议使用 <span class="kbd">⛶ 全屏</span>，
        并用 <span class="kbd">←</span> <span class="kbd">→</span> 按顺序切换原型。原型均为静态 Mock 数据，无需后台服务。
      </div>`;
  }
  ov.innerHTML = html;
  ov.querySelectorAll('.tile').forEach(t => t.addEventListener('click', () => load(+t.dataset.idx)));
}

/* ================= 打开 / 返回 ================= */
function setProtoButtons(on) {
  ['btnPrev', 'btnNext', 'btnRefresh', 'btnDoc', 'btnNew'].forEach(id => { $(id).disabled = !on; });
  if (on) {
    $('btnDoc').disabled = !PROTOS[current].doc;
  }
}

function load(idx, pushHash) {
  const p = PROTOS[idx];
  if (!p) return;
  current = idx;

  const ov = $('overview');
  ov.hidden = true;
  ov.innerHTML = '';
  const wrap = $('frameWrap');
  wrap.classList.add('viewing');
  wrap.querySelectorAll('iframe').forEach(f => f.remove());

  const f = document.createElement('iframe');
  f.src = 'prototypes/' + p.path;
  f.title = p.id + ' ' + p.name;
  f.setAttribute('allowfullscreen', 'true');
  wrap.appendChild(f);

  $('currentTitle').textContent = p.name;
  $('currentMeta').textContent = [p.id, p.version, p.rules || p.group].filter(Boolean).join(' · ');
  document.title = p.name + ' · OTWB 原型演示';
  $('hint').hidden = false;
  setProtoButtons(true);
  renderNav();

  if (pushHash !== false) {
    try { history.replaceState(null, '', '#' + p.id); } catch (e) {}
  }
}

function showHome(pushHash) {
  current = -1;
  const wrap = $('frameWrap');
  wrap.classList.remove('viewing');
  wrap.querySelectorAll('iframe').forEach(f => f.remove());
  const ov = $('overview');
  ov.hidden = false;
  renderOverview();

  $('currentTitle').textContent = '原型总览';
  $('currentMeta').textContent = MODULES.length + ' 个模块 · ' + PROTOS.length + ' 个原型';
  document.title = 'OTWB 业务中台 · 原型演示';
  $('hint').hidden = true;
  setProtoButtons(false);
  renderNav();

  if (pushHash !== false) {
    try { history.replaceState(null, '', '#home'); } catch (e) {}
  }
}

/* ================= 顶部操作 ================= */
$('brandBtn').addEventListener('click', () => showHome());
$('btnHome').addEventListener('click', () => showHome());
$('btnPrev').addEventListener('click', () => {
  if (current < 0) return;
  load((current - 1 + PROTOS.length) % PROTOS.length);
});
$('btnNext').addEventListener('click', () => {
  if (current < 0) return;
  load((current + 1) % PROTOS.length);
});
$('btnRefresh').addEventListener('click', () => { if (current >= 0) load(current, false); });
$('btnDoc').addEventListener('click', () => {
  const p = PROTOS[current];
  if (p && p.doc) window.open('docs/' + p.doc, '_blank');
});
$('btnNew').addEventListener('click', () => {
  const p = PROTOS[current];
  if (p) window.open('prototypes/' + p.path, '_blank');
});
$('hintOpen').addEventListener('click', () => {
  const p = PROTOS[current];
  if (p) window.open('prototypes/' + p.path, '_blank');
});
$('hintClose').addEventListener('click', () => { $('hint').hidden = true; });
$('btnLogout').addEventListener('click', () => {
  try { localStorage.removeItem('otwb_demo_user'); } catch (e) {}
  location.href = 'index.html';
});
$('btnToggle').addEventListener('click', () => {
  $('layout').classList.toggle('nav-hidden');
});
$('btnFull').addEventListener('click', () => {
  try {
    if (!document.fullscreenElement) {
      if (document.documentElement.requestFullscreen) {
        const p = document.documentElement.requestFullscreen();
        if (p && p.catch) p.catch(function(){});
      }
    } else if (document.exitFullscreen) {
      const p = document.exitFullscreen();
      if (p && p.catch) p.catch(function(){});
    }
  } catch (e) {}
});
document.addEventListener('fullscreenchange', () => {
  $('btnFull').textContent = document.fullscreenElement ? '⛶ 退出全屏' : '⛶ 全屏';
});
$('search').addEventListener('input', function () {
  keyword = this.value;
  renderNav();
  renderOverview();
});

/* 键盘：← / → 切换原型 */
document.addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.target.closest('input, textarea, select')) return;
  if (e.key === 'ArrowRight') {
    e.preventDefault();
    if (!PROTOS.length) return;
    load(current < 0 ? 0 : (current + 1) % PROTOS.length);
  } else if (e.key === 'ArrowLeft') {
    e.preventDefault();
    if (current < 0) return;
    load((current - 1 + PROTOS.length) % PROTOS.length);
  } else if (e.key === 'Escape' && current >= 0) {
    showHome();
  }
});

/* ================= 初始化（支持 #PRD-xx-xxx 深链） ================= */
(function init() {
  /* 登录用户（登录页写入 localStorage，仅用于演示身份展示） */
  try {
    const phone = localStorage.getItem('otwb_demo_user') || '';
    if (/^1\d{10}$/.test(phone)) {
      const chip = $('userChip');
      chip.hidden = false;
      chip.innerHTML = '<span class="uava">LP</span>' + phone.slice(0, 3) + '****' + phone.slice(7);
    }
  } catch (e) {}

  $('brandSub').textContent = '统一演示入口 · ' + PROTOS.length + ' 个原型 · 离线可运行';
  $('sideFoot').innerHTML = `<b>演示提示：</b>左侧切换原型，右侧内嵌预览；投影演示请用【⛶ 全屏】。<br>` +
    `<span style="white-space:nowrap">${esc(DATA.package.name)} ${esc(DATA.package.version)}</span> · ${esc(DATA.package.built)}`;
  renderTabs();
  const hash = decodeURIComponent((location.hash || '').replace(/^#/, '').toLowerCase());
  const found = PROTOS.findIndex(p => p.id.toLowerCase() === hash);
  if (found >= 0) {
    load(found, false);
  } else {
    showHome(false);
  }
})();
</script>
</body>
</html>
"""


def write_index(entries: list[dict]) -> None:
    data = {
        "package": {"name": "OTWB 业务中台 · 原型演示", "version": PKG_VERSION, "built": BUILD_DATE},
        "modules": MODULES,
        "protos": [
            {
                "id": e["id"], "name": e["name"], "module": e["module"], "group": e["group"],
                "desc": e["desc"], "rules": e["rules"], "version": e["version"],
                "file": e["file"], "path": e["path"], "doc": e["doc"],
            }
            for e in entries
        ],
    }
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    html = INDEX_TEMPLATE.replace("/*__DATA__*/", payload)
    (OUT / "app.html").write_text(html, encoding="utf-8")


def write_login() -> None:
    """登录原型 → 演示包入口 index.html；登录后跳转同级 app.html 总览。"""
    if not LOGIN_SRC.exists():
        sys.exit(f"[错误] 未找到登录页原型：{LOGIN_SRC}")
    html = LOGIN_SRC.read_text(encoding="utf-8")
    # 源码中 next 指向演示包总览，打包后与总览同级，改写为 app.html
    html, n = re.subn(r"next:\s*'[^']*'", "next: 'app.html'", html, count=1)
    if not n:
        sys.exit("[错误] 登录页缺少 LOGIN_CFG.next 配置，无法改写跳转目标")
    (OUT / "index.html").write_text(html, encoding="utf-8")


def clean_stale(entries: list[dict]) -> None:
    """原地清理：删除本次产物之外的文件与空目录，保持输出目录始终可用。"""
    expected: set[Path] = set()
    for e in entries:
        expected.add((OUT / "prototypes" / e["path"]).resolve())
        if e["_src_md"]:
            expected.add((OUT / "docs" / e["doc"]).resolve())
    expected.update([
        (OUT / "index.html").resolve(),
        (OUT / "app.html").resolve(),
        (OUT / "README.txt").resolve(),
    ])
    removed = 0
    for sub in ("prototypes", "docs"):
        base = OUT / sub
        if not base.exists():
            continue
        for f in sorted(base.rglob("*"), reverse=True):
            if f.is_file() and f.resolve() not in expected:
                f.unlink()
                removed += 1
        for d in sorted((x for x in base.rglob("*") if x.is_dir()), key=lambda x: len(x.parts), reverse=True):
            try:
                d.rmdir()
            except OSError:
                pass
    for f in OUT.iterdir():
        if f.is_file() and f.resolve() not in expected:
            f.unlink()
            removed += 1
    print(f"[清理] 原地更新完成，移除过期文件 {removed} 个")


def main() -> None:
    if not SRC_PRD.exists():
        sys.exit(f"[错误] 未找到源目录：{SRC_PRD}")
    htmls, docs = collect_sources()
    if not htmls:
        sys.exit("[错误] 未发现任何 *-原型.html 文件")

    entries = build_entries(htmls, docs)
    # V1.8：改为「原地覆盖 + 清理过期文件」，不再整目录删除重建——
    # 避免构建瞬间目录消失导致已打开的 index.html / 浏览器标签出现“无法访问您的文件”。
    OUT.mkdir(parents=True, exist_ok=True)
    copy_assets(entries)
    write_index(entries)
    write_login()
    write_readme(entries)
    clean_stale(entries)
    write_zip()

    print("")
    print(f"[完成] 演示包 {PKG_VERSION} · {len(entries)} 个原型")
    for m in MODULES:
        n = len([e for e in entries if e["module"] == m["code"]])
        print(f"        {m['name']}: {n}")
    print(f"        文件夹：{OUT}")
    print(f"        压缩包：{ZIP}")


if __name__ == "__main__":
    main()
