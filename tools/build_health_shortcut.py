"""Builds the LiftPlan Daily shortcut, which copies recent Health readings for LiftPlan to paste.

    python tools/build_health_shortcut.py OUT.shortcut

The file is unsigned. iPhone only opens signed shortcuts: sign it at https://sign.shortcuty.app, or run `shortcuts sign --mode anyone` on a Mac.
It reads Health and copies text to the clipboard. It has no network action and holds no personal data.
Keep the list short: asking for 30 readings took too long to be usable.
"""
import plistlib
import sys
import uuid

SLOT = "\ufffc"
# Health's name for the reading, the heading LiftPlan looks for, and how many days back to look.
# One search that finds nothing stops the whole shortcut, so each looks back far enough to always find something. LiftPlan skips what it already has.
# The ones marked ## come first and also list units and sources, so the app can tell a phone's steps from a watch's.
READINGS = [("Steps", "## Steps", 3), ("Active Calories", "## Active Calories", 3), ("Walking + Running Distance", "## Walking + Running Distance", 3), ("Flights Climbed", "## Flights Climbed", 30),
            ("Resting Heart Rate", "## Resting Heart Rate", 14), ("Heart Rate Variability", "## HRV", 14), ("Walking Heart Rate Average", "## Walking Heart Rate Average", 30),
            ("Sleep", "# Sleep", 7), ("Heart Rate", "# Heart", 2), ("Respiratory Rate", "# Breathing", 7), ("Oxygen Saturation", "# Oxygen", 7), ("Weight", "# Weight", 90), ("Body Fat Percentage", "# Fat", 90)]


def uid():
    return str(uuid.uuid4()).upper()


def action(name, **params):
    return {"WFWorkflowActionIdentifier": "is.workflow.actions." + name, "WFWorkflowActionParameters": params}


def attach(ident, name):
    return {"Value": {"Type": "ActionOutput", "OutputUUID": ident, "OutputName": name}, "WFSerializationType": "WFTextTokenAttachment"}


def find(label, days, ident):
    rows = [
        {"Property": "Type", "Operator": 4, "Bounded": True, "Removable": False,
         "Values": {"Enumeration": {"Value": label, "WFSerializationType": "WFStringSubstitutableState"}}},
        {"Property": "Start Date", "Operator": 1001, "Bounded": True, "Removable": False, "Values": {"Number": str(days), "Unit": 16}},
    ]
    return action("filter.health.quantity", UUID=ident, WFContentItemLimitEnabled=False, WFContentItemFilter={
        "Value": {"WFActionParameterFilterPrefix": 1, "WFContentPredicateBoundedDate": False, "WFActionParameterFilterTemplates": rows},
        "WFSerializationType": "WFContentPredicateTableTemplate"})


def lines(found):
    """Under each heading, every start date, then every value. Sleep also has its end dates, in between; ## ones add units and sources."""
    text, refs = "", {}
    for heading, ident in found:
        text += heading + "\n"
        for name in ["Start Date", "Value", "Unit", "Source"] if heading[:2] == "##" else ["Start Date", "End Date", "Value"] if heading == "# Sleep" else ["Start Date", "Value"]:
            extra = [{"Type": "WFPropertyVariableAggrandizement", "PropertyName": name}]
            if "Date" in name:
                extra.append({"Type": "WFDateFormatVariableAggrandizement", "WFDateFormatStyle": "ISO 8601", "WFISO8601IncludeTime": True})
            refs["{%d, 1}" % len(text)] = {"Type": "ActionOutput", "OutputUUID": ident, "OutputName": "Health Samples", "Aggrandizements": extra}
            text += SLOT + "\n"
    return {"Value": {"string": text, "attachmentsByRange": refs}, "WFSerializationType": "WFTextTokenString"}


def build():
    acts = [action("comment", WFCommentActionText="Copies your recent Health readings so you can paste them into LiftPlan. Nothing is sent anywhere.")]
    found = [(heading, uid()) for _, heading, _ in READINGS]
    acts += [find(label, days, ident) for (label, _, days), (_, ident) in zip(READINGS, found)]
    ident = uid()
    acts += [action("gettext", UUID=ident, WFTextActionText=lines(found)), action("setclipboard", WFInput=attach(ident, "Text"))]
    return {
        "WFWorkflowName": "LiftPlan Daily", "WFWorkflowActions": acts, "WFWorkflowClientVersion": "2700.0.4",
        "WFWorkflowMinimumClientVersion": 900, "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": 463140863, "WFWorkflowIconGlyphNumber": 59446},
        "WFWorkflowImportQuestions": [], "WFWorkflowTypes": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowHasOutputFallback": False, "WFWorkflowHasShortcutInputVariables": False,
    }


if __name__ == "__main__":
    with open(sys.argv[1], "wb") as f:
        plistlib.dump(build(), f, fmt=plistlib.FMT_BINARY)
    print(f"{sys.argv[1]}: {len(READINGS)} readings, unsigned")
