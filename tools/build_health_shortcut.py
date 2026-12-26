"""Builds the LiftPlan Health shortcut from HK_SETS in index.html, so the app and the shortcut always ask for the same metrics.

    python tools/build_health_shortcut.py OUT.shortcut [--all]

The file is unsigned. iPhone only opens shortcuts signed by Apple's tool: `shortcuts sign --mode anyone` on a Mac signed in to iCloud.
It reads Health and copies text to the clipboard. It has no network action and holds no personal data.
"""
import json
import pathlib
import plistlib
import re
import sys
import uuid

HTML = pathlib.Path(__file__).resolve().parent.parent / "index.html"
SLOT = "\ufffc"
VAR = "Health"
COLUMNS = ["Type", "Start Date", "End Date", "Value", "Unit", "Source"]


def types(everything):
    sets = json.loads(re.search(r"^const HK_SETS=(\[.*\]);$", HTML.read_text(encoding="utf-8"), re.M)[1])
    names = [t for _, _, on, group in sets if on or everything for t in group]
    return sorted(names, key=lambda t: t == "Sleep")  # last: it has no unit


def uid():
    return str(uuid.uuid4()).upper()


def action(name, **params):
    return {"WFWorkflowActionIdentifier": "is.workflow.actions." + name, "WFWorkflowActionParameters": params}


def attach(ident, name):
    return {"Value": {"Type": "ActionOutput", "OutputUUID": ident, "OutputName": name}, "WFSerializationType": "WFTextTokenAttachment"}


def find(label, ident):
    rows = [
        {"Property": "Type", "Operator": 4, "Bounded": True, "Removable": False,
         "Values": {"Enumeration": {"Value": label, "WFSerializationType": "WFStringSubstitutableState"}}},
        {"Property": "Start Date", "Operator": 1001, "Bounded": True, "Removable": False, "Values": {"Number": "2", "Unit": 16}},
    ]
    return action("filter.health.quantity", UUID=ident, WFContentItemLimitEnabled=False, WFContentItemFilter={
        "Value": {"WFActionParameterFilterPrefix": 1, "WFContentPredicateBoundedDate": False, "WFActionParameterFilterTemplates": rows},
        "WFSerializationType": "WFContentPredicateTableTemplate"})


def columns():
    text, refs = "", {}
    for name in COLUMNS:
        text += name + "\n"
        extra = [{"Type": "WFPropertyVariableAggrandizement", "PropertyName": name}]
        if "Date" in name:
            extra.append({"Type": "WFDateFormatVariableAggrandizement", "WFDateFormatStyle": "ISO 8601", "WFISO8601IncludeTime": True})
        refs["{%d, 1}" % len(text)] = {"Type": "Variable", "VariableName": VAR, "Aggrandizements": extra}
        text += SLOT + "\n"
    return {"Value": {"string": text, "attachmentsByRange": refs}, "WFSerializationType": "WFTextTokenString"}


def build(names):
    acts = [action("comment", WFCommentActionText="Copies the last two days of your Health readings so you can paste them into LiftPlan. Nothing is sent anywhere. If you see No Samples Found, tap OK.")]
    for label in names:
        ident = uid()
        acts += [find(label, ident), action("appendvariable", WFVariableName=VAR, WFInput=attach(ident, "Health Samples"))]
    ident = uid()
    acts += [action("gettext", UUID=ident, WFTextActionText=columns()), action("setclipboard", WFInput=attach(ident, "Text"))]
    return {
        "WFWorkflowName": "LiftPlan Health", "WFWorkflowActions": acts, "WFWorkflowClientVersion": "2700.0.4",
        "WFWorkflowMinimumClientVersion": 900, "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": 463140863, "WFWorkflowIconGlyphNumber": 59446},
        "WFWorkflowImportQuestions": [], "WFWorkflowTypes": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowHasOutputFallback": False, "WFWorkflowHasShortcutInputVariables": False,
    }


if __name__ == "__main__":
    out = [a for a in sys.argv[1:] if not a.startswith("--")][0]
    names = types("--all" in sys.argv)
    with open(out, "wb") as f:
        plistlib.dump(build(names), f, fmt=plistlib.FMT_BINARY)
    print(f"{out}: {len(names)} metrics, unsigned")
