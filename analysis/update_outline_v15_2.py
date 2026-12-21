"""Create V15.2 with locked D02/D05/D06 and the activated G1 downgrade."""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from update_outline_v15_1 import (  # noqa: E402
    clone_row_after,
    find_row,
    reorder_data_rows,
    replace_paragraph,
    set_row,
)


SOURCE = ROOT / "重症康复机会损失_SCI论文详细大纲_V15.1_2026-12-20.docx"
OUTPUT = ROOT / "重症康复机会损失_SCI论文详细大纲_V15.2_2026-12-20.docx"


def main() -> None:
    doc = Document(SOURCE)

    replace_paragraph(
        doc,
        "SCI 论文详细写作大纲 · V15.1",
        "SCI 论文详细写作大纲 · V15.2",
    )
    replace_paragraph(
        doc,
        "版本　V15.1",
        "版本　V15.2（D01–D06 全部锁定；G1 50.94% 触发记录完整亚组主分析；"
        "229321 主字段与 S8；双 DAOOH 正式判定规则；2026-12-20）",
    )
    replace_paragraph(
        doc,
        "被浪费的康复机会",
        "利用不足的康复机会",
    )
    replace_paragraph(
        doc,
        "Mismeasured Opportunity: How Exposure Definition",
        "Mismeasured Opportunity: How Exposure Definition\n"
        "Shapes Estimates of Underused ICU Rehabilitation",
    )
    replace_paragraph(
        doc,
        "数据来源　MIMIC-IV v3.1",
        "数据来源　MIMIC-IV v3.1（唯一数据源）。eICU-CRD v2.0 不用于外部验证，"
        "因其缺少 DAOOH90 所需的长期死亡随访与跨院再入院字段；该限制写入补充材料。",
    )

    replace_paragraph(
        doc,
        "三种落点的完整方案提前写死",
        "G1 现为 4,226/8,296＝50.94%，已实际落入预先写定的 40%—60% 档，因此降级"
        "路径成为当前主路径：主分析收缩到自身 TEAM 达标日中 229321 记录比例至少 40% "
        "的 stays；题目中的“浪费”改为“利用不足”；摘要结果句必须报告记录完整亚组"
        "占全队列的比例。初步计数为 3,063 个 stays，占 TEAM 可用日队列 6,135 个 "
        "stays 的 49.93%，并占全部 14,446 个 TEAM 审计 episodes 的 21.20%；最终分析"
        "队列形成后按同一规则重算。全队列 G1 50.94% 必须保留，不得因主分析收缩而隐藏。",
    )

    replace_paragraph(
        doc,
        "四套标准并行",
        "四套标准并行，是因为它们的差别足以改变结论。主分析锁定 TEAM 阈值并加入 "
        "8 小时可及层；Patel/Chicago、Green 和 Yellow 作并列标准比较。D05 同时锁定"
        "活动主字段为 229321，229319 不并入主暴露，只作为 S8 记录渠道审计。真实年份"
        "审计显示 229319 只存在于 2008—2016 年组，2017—2022 为 0；仅 229319 渠道的 "
        "S8-G1 为 98/104＝94.23%，显著高于主渠道 50.94%。",
    )

    replace_paragraph(
        doc,
        "S5 仅保留为再入院捕捉不完全",
        "D06 已锁定正式规则：若本系统后续入院导致成对差值非零的比例 ≥10%，或平均"
        "减少天数 ≥1 天，则急症系统口径与仅本次住院口径必须并列进入主表和摘要；"
        "两条都未触发时，院内口径进入补充材料。当前 90 天结果为 22.51% 与 2.02 天，"
        "两条均触发，因此两口径并列；主结局始终是可直接观测的急症系统外存活天数，"
        "不得切换为院内口径。护理机构包络宽度与再入院口径差异分开报告。",
    )

    replace_paragraph(
        doc,
        "结构式，250词以内",
        "结构式，250 词以内。背景两句：剂量报告口径不一导致结论不稳，而多数病人"
        "入院 72 小时内即达活动阈值。方法三句：数据源与人群；主定义为同一 24 小时 "
        "ICU 日内至少连续 4 个 TEAM 合格小时，并特别点明无记录不计入分子；主结局为"
        " 90 天内本系统急症医院外存活天数，护理机构边界以部分识别包络报告，并按 D06 "
        "并列报告仅本次住院口径。结果句必须同时给出记录完整亚组占全队列的比例、"
        "两口径 DAOOH 结果、落差与阴性对照结论。结论两句：一句说利用不足的代价，"
        "一句说配置含义。",
    )
    replace_paragraph(
        doc,
        "摘要的方法句必须明确写出",
        "摘要的方法句必须明确写出：达标日定义为同一 24 小时 ICU 日内至少连续 4 个 "
        "TEAM 合格小时，且窗口完整落在同一 ICU 日；连续 1 小时只作为机会上界。摘要"
        "结果句必须写明 G1 触发记录完整亚组，并报告初步 49.93% 的 TEAM 可用日队列"
        "占比（最终队列后更新）。“无记录的日子不计入分子”必须保留。主结局称本系统"
        "急症医院外存活天数，护理机构以包络报告，并按 D06 并列报告院内口径。",
    )
    replace_paragraph(
        doc,
        "主定义与 S2a/S2b 是这一版的重点",
        "主定义与 S2a/S2b 是这一版的重点：连续 4 小时是临床上可执行的准备与转移"
        "窗口，并有 ATS 2026 外部锚；连续 1 小时作为机会上界，连续 8 小时作为更严"
        "下界，跨 ICU 日界的 14.96% 已按预设阈值启用 S2c。D05 的 S8 只在仅由 "
        "229319 记录的渠道人群内计算 G1，不与主暴露合并。S6 继续作为记录可信度校准。",
    )

    outcome_table = doc.tables[8]
    set_row(
        find_row(outcome_table, "MRO-days"),
        [
            "MRO-days",
            "TEAM 主定义达标且 229321 记录为卧床（状态 S1）的天数；主分析总体须满足"
            "患者自身达标日记录比例 ≥40%",
            "主暴露",
        ],
    )

    sens_table = doc.tables[10]
    template = sens_table.rows[-1]
    clone_row_after(
        sens_table,
        template,
        [
            "S8",
            "仅限 229319 记录渠道人群内，以 229319 计算 TEAM 主定义达标日 G1",
            "记录渠道审计；不并入主暴露；初步 98/104＝94.23%",
        ],
    )
    reorder_data_rows(
        sens_table,
        [
            "主定义",
            "S2a",
            "S2b",
            "S2c",
            "S1",
            "S3",
            "S4",
            "S5",
            "S6",
            "S7",
            "S8",
            "D04 包络",
        ],
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
