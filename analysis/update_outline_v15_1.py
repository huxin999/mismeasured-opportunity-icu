"""Create V15.1 of the study outline with locked D01/D03/D04 decisions."""

from __future__ import annotations

import copy
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "重症康复机会损失_SCI论文详细大纲_V15.docx"
OUTPUT = ROOT / "重症康复机会损失_SCI论文详细大纲_V15.1_2026-12-20.docx"


def set_paragraph_text(paragraph, text: str) -> None:
    """Replace text while retaining paragraph and first-run formatting."""
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def replace_paragraph(document: Document, old_prefix: str, new_text: str) -> None:
    matches = [
        p for p in document.paragraphs if p.text.strip().startswith(old_prefix)
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one paragraph starting {old_prefix!r}; found {len(matches)}"
        )
    set_paragraph_text(matches[0], new_text)


def find_row(table, first_cell: str):
    for row in table.rows:
        if row.cells[0].text.strip() == first_cell:
            return row
    raise RuntimeError(f"Table row not found: {first_cell!r}")


def set_row(row, values: list[str]) -> None:
    if len(row.cells) != len(values):
        raise RuntimeError(f"Row has {len(row.cells)} cells; got {len(values)} values")
    for cell, value in zip(row.cells, values):
        set_paragraph_text(cell.paragraphs[0], value)
        for extra in cell.paragraphs[1:]:
            set_paragraph_text(extra, "")


def clone_row_after(table, template_row, values: list[str]):
    new_tr = copy.deepcopy(template_row._tr)
    table._tbl.append(new_tr)
    row = table.rows[-1]
    set_row(row, values)
    return row


def reorder_data_rows(table, desired_first_cells: list[str]) -> None:
    rows = {row.cells[0].text.strip(): row for row in table.rows[1:]}
    if set(rows) != set(desired_first_cells):
        raise RuntimeError(
            f"Cannot reorder rows: current={list(rows)} desired={desired_first_cells}"
        )
    header = table.rows[0]._tr
    for row in list(table.rows)[1:]:
        table._tbl.remove(row._tr)
    for label in desired_first_cells:
        table._tbl.append(rows[label]._tr)
    # Header remains first because it was never removed.
    if table.rows[0]._tr is not header:
        raise RuntimeError("Header row moved unexpectedly")


def main() -> None:
    doc = Document(SOURCE)

    replace_paragraph(
        doc,
        "SCI 论文详细写作大纲 · V15.0",
        "SCI 论文详细写作大纲 · V15.1",
    )
    replace_paragraph(
        doc,
        "版本　V15.0",
        "版本　V15.1（TEAM 主规则；ICU 日内连续 4 小时主定义；1/8 小时机会梯度；"
        "DAOOH90 护理机构包络；2026-12-20）",
    )

    replace_paragraph(
        doc,
        "四套并行不是求全",
        "四套标准并行，是因为它们的差别足以改变结论。ATS 2026 的量化结果表明，同一批病人"
        "采用不同标准会得到不同的可活动池。主分析现已锁定 TEAM；Patel/Chicago、Green 和 "
        "Yellow 逐一作为并列标准比较，并在补充材料给出四套标准的逐小时及逐 ICU 日一致性矩阵。"
        "由于主分析增加 8 小时可及上限，正式标签写明为“TEAM 阈值 + 8 小时可及层”，不得写成"
        "公开 TEAM 代码的精确复现。",
    )
    replace_paragraph(
        doc,
        "逐日重算的具体口径",
        "逐日重算现已锁定：以入 ICU 时刻为原点的完整 24 小时 ICU 日为一个 bin；主定义为同一 "
        "bin 内至少有连续 4 个合格小时，且该 4 小时窗口完整落在同一 bin。每个小时必须位于插管后"
        "前 72 小时、排除最初 4 小时、落在 08:00—16:59、无气管切开或肌松阻滞，并满足全部 TEAM "
        "生理阈值；每个连续变量最多携带 8 小时，超出仍无近期证据即不合格。连续 1 小时作为机会"
        "上界 S2a，连续 8 小时作为更严下界 S2b。跨 ICU 日界的 4 小时窗口单独量化；本库预试为 "
        "4,424/29,581（14.96%），超过预先写死的 10%，因此启用按窗口中点归日的 S2c。选择连续 "
        "4 小时是由于临床可工作窗口和 ATS 外部锚，不依据 G1 高低；A、B 两版 G1 必须并列报告。",
    )
    replace_paragraph(
        doc,
        "同理，资格判定中的缺失填充上限",
        "同理，TEAM 的每个连续生理组件最多携带 8 小时，超出仍无近期证据即视为不合格。这一层"
        "替换公开代码的无上限前向填充与部分缺失即通过逻辑，因此属于本研究预声明的“TEAM 阈值 + "
        "8 小时可及层”。血管活性药按 inputevents 区间解释：某小时没有任何活动性输注区间时，"
        "该小时当前记录剂量为 0；TEAM 的 6 小时快速上调限制仍然保留。",
    )

    replace_paragraph(
        doc,
        "DAOOH90 的算法要写成公式",
        "D04 已锁定：主结局是可直接观测的“入 ICU 后 0—90 日内，存活且不在任何已观察到的本医疗"
        "系统急症医院内的天数”。它不声称已经扣除无法逐日观测的护理机构天数，并且作为记录锚定"
        "护理机构包络的上界。院内死亡者死亡后各日记 0；回家及家庭访视均默认在外。",
    )
    replace_paragraph(
        doc,
        "两个口径必须并排写出",
        "护理机构边界不再作为普通敏感性，而作为部分识别包络 [下界, 上界]。上界等于上述可直接"
        "观测的急症系统外存活天数，即假设护理机构日数为 0。下界从已记录的 SNF、康复或慢性/"
        "长期急性护理机构出院开始，把之后每个未知存活日都按机构日扣除，直到下一次已观察到的"
        "本系统急症住院、死亡或第 90 天；后续出院回家则终止强制机构区间。90 天行政预试中，"
        "包络下界均值 35.60 天、上界均值 60.76 天、平均宽度 25.16 天，40.59% 的 stays 宽度为正。",
    )
    replace_paragraph(
        doc,
        "正因为是嵌套，S5 检验的",
        "S5 仅保留为再入院捕捉不完全的嵌套口径比较；D06 尚未裁决，成对差值的中位数不得作为"
        "切换主定义的判定线。包络宽度与受影响比例必须与 S5 分开报告，不能把 0 天中位宽度写成"
        "护理机构边界可以忽略。",
    )
    replace_paragraph(
        doc,
        "另有一条必须自己先说出来的局限",
        "记录锚定包络仍有一条外部局限：若患者出院回家后进入完全未与本系统任何记录出院相连的"
        "院外护理机构，MIMIC-IV 无法为其构造下界。因此正文必须写明包络只覆盖可由已记录出院"
        "去向锚定的护理机构时间；这一说明不同于“转去外院再入院不可见”的 S5 局限。",
    )

    # 表 9（索引 8）：暴露与结局操作定义
    outcome_table = doc.tables[8]
    set_row(
        find_row(outcome_table, "MRO-days"),
        [
            "MRO-days",
            "达标而记录为卧床（S1）的天数，连续变量；达标日主定义为同一 24 小时 ICU bin 内至少连续 4 个 TEAM 合格小时",
            "主暴露",
        ],
    )
    set_row(
        find_row(outcome_table, "DAOOH90（本系统口径）"),
        [
            "DAOOH90（可观测急症系统口径）",
            "入 ICU 后 90 天内，存活且不在任何已观察到的本系统急症医院内的天数；死亡后各日记 0；外院住院不可见；同时是护理机构包络上界",
            "主结局",
        ],
    )
    set_row(
        find_row(outcome_table, "DAOOH90-院内"),
        [
            "DAOOH90-院内",
            "90 减本次住院天数（含入 ICU 前与出 ICU 后至出院），再减死亡后剩余天数；不扣任何再入院",
            "S5：再入院捕捉敏感性",
        ],
    )
    template = outcome_table.rows[-1]
    clone_row_after(
        outcome_table,
        template,
        [
            "DAOOH90 护理机构包络",
            "[下界, 上界]：上界等于可观测急症系统口径；下界从已记录的 SNF/康复/长期急性护理出院起，把之后未知存活日按机构日扣除，至下次本系统急症住院、死亡或第 90 天",
            "D04 部分识别包络（不是普通敏感性）",
        ],
    )

    # 表 11（索引 10）：资格梯度、包络与敏感性
    sens_table = doc.tables[10]
    set_row(sens_table.rows[0], ["编号", "规则/分析", "角色/回应的质疑"])
    set_row(
        sens_table.rows[1],  # 原 S1 行暂作克隆模板
        [
            "主定义",
            "同一 24 小时 ICU bin 内至少连续 4 个 TEAM 合格小时，窗口须完整落在该 bin",
            "主分析；连续 1 小时 S2a 为上界、连续 8 小时 S2b 为下界",
        ],
    )
    template_row = sens_table.rows[-1]
    new_rows = [
        [
            "S2a",
            "同一 ICU 日内至少 1 个 TEAM 合格小时",
            "机会上界；只说明最多可能有多少机会，不作主定义",
        ],
        [
            "S2b",
            "同一 ICU 日内至少连续 8 个 TEAM 合格小时",
            "更严下界；与主定义和 S2a 构成 1/4/8 小时梯度",
        ],
        [
            "S2c",
            "跨 ICU 日界的连续 4 小时合格窗口按窗口中点归日",
            "预试跨界占 14.96%>10%，按预先规则启用；主分析仍要求完整落在同一 bin",
        ],
        [
            "D04 包络",
            "DAOOH90 护理机构记录锚定包络 [下界, 上界]",
            "部分识别；与点识别的急症系统主结局并列报告",
        ],
        [
            "S1",
            "状态 S2（达标但无活动记录）并入状态 S1 或 S0 两种极端",
            "记录偏倚",
        ],
    ]
    for values in new_rows:
        clone_row_after(sens_table, template_row, values)
    set_row(
        find_row(sens_table, "S1"),
        [
            "S1",
            "状态 S2（达标但无活动记录）并入状态 S1 或 S0 两种极端",
            "记录偏倚",
        ],
    )
    old_s2 = find_row(sens_table, "S2")
    sens_table._tbl.remove(old_s2._tr)
    reorder_data_rows(
        sens_table,
        ["主定义", "S2a", "S2b", "S2c", "S1", "S3", "S4", "S5", "S6", "S7", "D04 包络"],
    )

    replace_paragraph(
        doc,
        "表11　七项敏感性分析",
        "表11　资格梯度、DAOOH90 包络与敏感性分析",
    )
    replace_paragraph(
        doc,
        "S2 与 S6 是这一版的重点",
        "主定义与 S2a/S2b 是这一版的重点：连续 4 小时是临床上可执行的准备与转移窗口，并有 ATS "
        "2026 外部锚；连续 1 小时只作为机会上界，连续 8 小时作为更严下界。跨 ICU 日界诊断已按"
        "预先阈值触发 S2c。S6 继续作为记录可信度校准，不得因新的时间窗口定义而改变仲裁样本。",
    )
    replace_paragraph(
        doc,
        "摘要里必须出现“无记录的日子不计入分子”",
        "摘要的方法句必须明确写出：达标日定义为同一 24 小时 ICU 日内至少连续 4 个 TEAM 合格小时，"
        "且该窗口完整落在同一 ICU 日；连续 1 小时只作为机会上界。摘要里还必须保留“无记录的日子"
        "不计入分子”这句话。主结局称为本系统急症医院外存活天数，护理机构边界以部分识别包络报告，"
        "不能写成已完成全球 DAOOH90 测量的点估计。",
    )
    replace_paragraph(
        doc,
        "结构式，250 词以内。背景两句",
        "结构式，250词以内。背景两句：剂量报告口径不一导致结论不稳，而多数病人入院 72 "
        "小时内即达活动阈值。方法三句：数据源与人群；主定义为同一 24 小时 ICU 日内至少连续 "
        "4 个 TEAM 合格小时，并特别点明无记录不计入分子；主结局为 90 天内本系统急症医院外"
        "存活天数（护理机构边界以部分识别包络报告），另报 30 天窗同指标。结果四句：例数、"
        "落差中位数、天数差与区间、阴性对照结论。结论两句：一句说代价，一句说配置含义。",
    )

    # 表 12（索引 11）的图 3 规格
    figure_table = doc.tables[11]
    figure3 = find_row(figure_table, "图 3")
    set_row(
        figure3,
        [
            "图 3",
            "两面板：A 主效应（天数差，含 95%CI）与三个次要结局的森林图；B 剂量反应样条与断点",
            "A 三种分析并列；B 标注断点与 bootstrap 区间；图注方法句写明主定义是同一 ICU 日内"
            "连续 4 个 TEAM 合格小时，并标注 S2a 为上界、S2b 为下界、S2c 为跨界中点版本",
        ],
    )
    table3 = find_row(figure_table, "表 3")
    set_row(
        table3,
        [
            "表 3",
            "资格梯度、D04 包络、其他敏感性与四个亚组",
            "亚组限定为病情严重度、机械通气、入院来源、是否手术后",
        ],
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
