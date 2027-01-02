"""Human-readable view of a validated local ledger. No grading or calls here."""
from collections import Counter
import html
import re

from briefbench import acceptance as a


def literal(value):
    # Keep source labels and worker evidence inert in private Markdown reports.
    line = html.escape(" ".join(str(value).split()), quote=False)
    return re.sub(r"([\\|*\[\]{}\x60_!])", r"\\\1", line)


def render(report):
    studies = report["studies"]
    rows = [r for s in studies.values() for r in s["cases"].values()]
    pairs = sum(len(row["delivered"]) == 2 for row in rows)
    quality = sum(r["state"]=="both pass" for r in rows)
    targets = [r for r in rows if r["role"]=="target"]
    comparable = sum(r["state"]=="both pass" for r in targets)
    products = Counter(r[arm] for r in rows for arm in a.ARMS)
    missing = [key for key,s in studies.items() if not s["target_quality_observed"]]
    uncertain = [key for key,s in studies.items() if s["decision"]=="uncertain"]
    target_counts = Counter(a.qualification(r["ordinary"],r["advice"]) for r in targets)
    state = "完成" if report["complete"] else "未完成"
    lines = [
        "# 本机成品对照验收",
        "",
        f"**流程{state}**　共 {report['total']} 项，完成交付与评审 {report['finished']} 项。"
        f"双侧交付 {pairs}/{len(rows)} 对，两份均合格并比较质量 {quality} 对。",
        f"按分配的 {2*len(rows)} 份统计，合格 {products[True]} 份，失败 {products[False]} 份，未知 {products[None]} 份。",
        f"其中主要场景 {len(targets)} 对，双方均合格 {target_counts['both pass']} 对，已比较质量 {comparable} 对。"
        "保护题和边界题另看，缺失的一侧不计平局。",
        f"主要场景仅技巧组合格 {target_counts['advice only']} 对，仅普通组合格 {target_counts['ordinary only']} 对。"
        "单侧合格只说明能否交付，不能比较两份合格成品的质量。",
        *(["**主要场景质量无法比较**　"+literal("、".join(missing))+"。"] if missing else []),
        *(["**结论不确定**　"+literal("、".join(uncertain))+"。"] if uncertain else []),
        "",
        "各项对应一项预先指定的比较。文章的其他内容仍需单独判断。"
        "这份报告未衡量当前日用版的增益，也不批准变更。",
        "",
    ]
    flags = {"image units":"缺少统一的图像尺度记录，像素误差不能直接归因于技巧",
             "target quality unavailable":"主要场景缺少有效的质量比较，无法判断质量增益",
             "check reported use against receipt":"系统有回执，但成品提示操作受限，需核对回执对应的步骤和版本"}
    if report.get("review_required"):
        lines += ["**结论受限**　"+"、".join(report["review_required"])+
                  " 的测量条件或交付需要复核。以下保留原始评分。", ""]
    end = report.get("receipt")
    if end:
        lines += [f"启动 {end['started']} 次，取得计量 {end['finished']} 次。"
                  f"已核对 {end['tokens']:,} 个处理 token。", ""]
    lines += ["| 项目 | 流程 | 双侧交付 | 双合格 | 质量可比 | 仅普通合格 | 仅技巧合格 | 双失败 | 普通更好 | 技巧更好 | 持平 | 分歧 |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for key, s in studies.items():
        counts = Counter(s["correctness"])
        marks = Counter(s["quality"])
        paired = sum(len(c["delivered"]) == 2 for c in s["cases"].values())
        status = "完成" if s["complete"] else "未完成"
        lines.append(f"| {key} | {status} | {paired}/{len(s['cases'])} | {counts['both pass']} | "
                     f"{sum(marks.values())} | {counts['ordinary only']} | {counts['advice only']} | {counts['both fail']} | "
                     f"{marks['ordinary']} | {marks['advice']} | {marks['tie']} | {marks['disputed']} |")
    grade = {True:"合格",False:"失败",None:"未知"}
    statuses = {
        "both pass":"两份均合格", "both fail":"两份均失败",
        "ordinary only":"仅普通组合格", "advice only":"仅技巧组合格",
        "missing side":"缺成品", "missing reader":"缺评审", "unverified reader":"评审校验不足",
        "qualification disputed":"是否合格有分歧", "quality missing":"缺质量记录",
        "insufficient qualified comparisons":"双合格比较不足",
    }
    marks = {"ordinary":"普通组更好", "advice":"技巧组更好", "tie":"持平", "disputed":"分歧",
             "ineligible":"未进入双合格比较"}
    decisions = {
        "repair measurement":"证据不足，保留未完成状态",
        "retain ordinary":"出现退步，保留普通做法",
        "uncertain":"结论不确定",
        "investigate separately":"主要场景出现重复收益，仍需另验成本与适用性",
        "insufficient incremental evidence":"未观察到足够的重复收益",
    }
    for key, s in studies.items():
        lines += ["", f"## {key}　{literal(s['subject'])}", "",
                  literal(s["action"]), "", literal(s["limit"]), "",
                  literal(s["quality_question"]), "", "**"+decisions[s["decision"]]+"**", ""]
        scopes = {v.get("scope") for v in report.get("comparison",{}).get(key,{}).values()}
        if "wording and resolution" in scopes:
            lines += ["图像题同时改变措辞和分辨率，不能把差异单独归因于清晰度。", ""]
        if any(scope and "fixed reply" in scope for scope in scopes):
            lines += ["两组都得到提问提示，任何非空问题都换来同一条固定回复。"
                      "只能据此观察最终交付，不能证明会主动发现缺口、问得准或减少打扰。", ""]
        if s.get("measurement_flags"):
            lines += ["**暂缓据此推荐**　"+"。".join(flags[f] for f in s["measurement_flags"])+"。", ""]
        if not s["verified_reading"]:
            lines += ["原始阅读记录缺失或不合格。", ""]
        if not s["quality_observed"]:
            lines += ["没有足够的证据比较两份合格成品的质量。", ""]
        elif not s["target_quality_observed"]:
            lines += ["主要场景缺少有效的质量比较，其他场景的质量结果不能外推。", ""]
        costs = s.get("cost", {})
        for arm, label in [("ordinary","普通组"),("advice","技巧组"),("private","阅读与盲评")]:
            if arm in costs:
                v = costs[arm]
                lines.append(f"- {label}用量为 {v['tokens']:,} token，"
                             f"累计调用 {v['seconds']:.1f} 秒，缺计量 {v['unverified']} 次。")
        for name, c in s["cases"].items():
            role = {"target":"主要","guard":"保护","boundary":"边界"}[c["role"]]
            result = statuses[c["state"]]
            if not c["complete"]:
                result += f"，普通组{grade[c['ordinary']]}，技巧组{grade[c['advice']]}"
            if "quality" in c:
                result += "，"+marks[c["quality"]]
            lines += ["",f"### {role} · {literal(name)}　{result}", ""]
            comparison = report.get("comparison",{}).get(key,{}).get(name,{})
            for basis,matches in comparison.get("shared",{}).items():
                kind = "请求" if basis=="request" else "查询题型"
                lines.append(f"- 与 {literal('、'.join(matches))} 共用{kind}，外推前另查不同条件。")
            facts = comparison.get("observed",{})
            for arm,label in (("ordinary","普通组"),("advice","技巧组")):
                if arm+"_sample" in facts:
                    check = "通过" if facts[arm+"_sample"]=="passed" else "未通过"
                    change = "相同" if facts[arm+"_query"]=="same text" else "不同"
                    lines.append(f"- {label}初稿样例检查{check}，交付查询和初稿文本{change}。回执仅对应初稿。")
                if arm+"_lookup" in facts:
                    lines.append(f"- {label}取得资料回执，交付是否正确使用资料需另查。")
            for n, vote in enumerate(c["reviews"].values(),1):
                flag = "" if vote["calibrated"] else "（校验未通过，不计票）"
                text = marks.get(vote.get("better"),"待核")
                if not vote["ordinary"] or not vote["advice"]:
                    text = "合格判断"
                first = "普通" if vote.get("display_first")=="ordinary" else "技巧"
                lines.append(f"- 评审 {n}{flag}（第一件为{first}组）· {text}　{literal(vote['evidence'])}")
    return "\n".join(lines)
