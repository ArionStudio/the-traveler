"""Audit planner references against a private copied native journal index.

Read-only structural analysis. It does not validate game decision semantics.
"""
from pathlib import Path
import argparse
import collections
import datetime
import hashlib
import json


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(project, journal_path):
    world_path = project / "app/src/world.json"
    rules_path = project / "app/src/save-choice-rules.json"
    world, rules, native = load(world_path), load(rules_path), load(journal_path)
    errors = []
    quests = {q["key"]: q for q in world["quests"]}
    decisions = {}
    checkpoints = {}
    for quest in world["quests"]:
        for decision in quest.get("decisions", []):
            if decision["id"] in decisions:
                errors.append({"kind": "duplicate-decision", "id": decision["id"]})
            decisions[decision["id"]] = (quest, decision)
        for checkpoint in quest["checkpoints"]:
            if checkpoint["id"] in checkpoints:
                errors.append({"kind": "duplicate-checkpoint", "id": checkpoint["id"]})
            checkpoints[checkpoint["id"]] = quest["key"]

    by_guid = collections.defaultdict(list)
    for node in native:
        guid = node["props"].get("guid")
        if isinstance(guid, str):
            by_guid[guid.replace("-", "").lower()].append(node)
    reference_classes = collections.Counter()
    users = collections.defaultdict(list)
    analyzed_rules = []
    for rule in rules:
        pair = decisions.get(rule["decisionId"])
        if not pair or rule["optionId"] not in {o["id"] for o in pair[1]["options"]}:
            errors.append({"kind": "unknown-option", "rule": rule})
        references = []
        for field in ["journalAny", "journalAll", "successAny"]:
            for guid in rule.get(field, []):
                nodes = by_guid.get(guid, [])
                if len(nodes) != 1:
                    errors.append({"kind": "non-unique-native-guid", "guid": guid,
                                   "matches": len(nodes)})
                users[guid].append({"decisionId": rule["decisionId"],
                                    "optionId": rule["optionId"], "field": field})
                for node in nodes:
                    reference_classes[node["class"]] += 1
                    references.append({"guid": guid, "field": field,
                                       "class": node["class"], "file": node["file"],
                                       "entry": node["props"].get("baseName"),
                                       "nativeIndex": node["index"]})
        analyzed_rules.append({"decisionId": rule["decisionId"],
                               "optionId": rule["optionId"],
                               "references": references,
                               "requiresQuestActivationTest": any(
                                   r["class"] != "CJournalQuestDescriptionEntry"
                                   for r in references),
                               "semanticsValidated": False})

    def check_dependency(dep, owner):
        other = decisions.get(dep["decisionId"])
        available = {o["id"] for o in other[1]["options"]} if other else set()
        if not other or not set(dep["optionIds"]).issubset(available):
            errors.append({"kind": "invalid-choice-dependency", "owner": owner,
                           "dependency": dep})

    effects = []
    deadlines = []
    for quest in world["quests"]:
        for deadline in quest.get("deadlines", []):
            for key in [deadline["beforeQuestKey"]] + deadline.get("beforeAllQuestKeys", []):
                if key not in quests:
                    errors.append({"kind": "unknown-deadline-quest", "key": key})
            for checkpoint in deadline.get("checkpointIds", []) + deadline.get("unlessCheckpointIds", []):
                if checkpoint not in checkpoints:
                    errors.append({"kind": "unknown-deadline-checkpoint", "id": checkpoint})
            deadlines.append({"questKey": quest["key"], "questName": quest["name"],
                              "rule": deadline, "nativeCutoffValidated": False})
        for decision in quest.get("decisions", []):
            for dep in decision.get("requires", []):
                check_dependency(dep, decision["id"])
            for option in decision["options"]:
                for effect in option.get("effects", []):
                    if effect["questKey"] not in quests:
                        errors.append({"kind": "unknown-effect-quest", "key": effect["questKey"]})
                    for checkpoint in effect.get("checkpointIds", []):
                        if checkpoint not in checkpoints:
                            errors.append({"kind": "unknown-effect-checkpoint", "id": checkpoint})
                        elif checkpoints[checkpoint] != effect["questKey"]:
                            errors.append({"kind": "effect-checkpoint-wrong-quest",
                                           "id": checkpoint, "quest": effect["questKey"]})
                    for dep in effect.get("requires", []):
                        check_dependency(dep, decision["id"] + "/" + option["id"])
                    effects.append({"decisionId": decision["id"], "optionId": option["id"],
                                    "effect": effect, "nativeOutcomeValidated": False})

    reused = [{"guid": guid, "users": entries} for guid, entries in users.items()
              if len({(e["decisionId"], e["optionId"]) for e in entries}) > 1]
    return {
        "format": "witcher-planner-structural-audit-v1",
        "atUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sources": [{"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                    for p in [world_path, rules_path, journal_path, Path(__file__)]],
        "scope": "Existing planner catalogue and cached native journal index; current native build and complete game coverage are not proven.",
        "counts": {"quests": len(quests), "decisions": len(decisions), "options": sum(
            len(d["options"]) for _, d in decisions.values()), "rules": len(rules),
            "uniqueRuleGuids": len(users), "nativeReferenceClasses": dict(reference_classes),
            "rulesNeedingQuestActivationTest": sum(r["requiresQuestActivationTest"] for r in analyzed_rules),
            "sharedGuids": len(reused), "questsWithDeadlines": len({d["questKey"] for d in deadlines}),
            "deadlineRules": len(deadlines), "effects": len(effects),
            "optionsWithEffects": len({(e["decisionId"], e["optionId"]) for e in effects})},
        "referenceErrors": errors,
        "rules": analyzed_rules, "sharedEvidence": reused, "deadlines": deadlines,
        "effects": effects, "nativeRuntimeTested": False,
        "semanticValidationComplete": False,
        "next": "Verify quest graph activation conditions, opposite-choice save pairs and each native cutoff. Shared evidence can be valid but is not an independent second decision proof."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--journals", type=Path, required=True,
                        help="Private parsed native journals.json; raw game content is not included")
    args = parser.parse_args()
    print(json.dumps(audit(args.project.resolve(), args.journals.resolve()),
                     ensure_ascii=False, indent=2))
