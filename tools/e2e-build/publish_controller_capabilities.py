#!/usr/bin/env python3
"""Publish built-in menu capabilities; does not create sandboxes or copy credentials."""

from pathlib import Path
import argparse, json, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.e2e.controller_catalog import chatgpt_desktop_profile, controller_catalog, profiles_from_catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controller-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--template", help="explicit template (otherwise use the per-client execution defaults)")
    parser.add_argument("--chatgpt-desktop-template", help="publish an independently registered Desktop template")
    parser.add_argument("--chatgpt-desktop-template-namespace", help="namespace of the registered Desktop template")
    parser.add_argument("--chatgpt-desktop-scoring-auth", choices=("gateway", "subscription"), default="gateway")
    args = parser.parse_args()
    if args.chatgpt_desktop_scoring_auth == "subscription" and not (
        args.chatgpt_desktop_template and args.chatgpt_desktop_template_namespace
    ):
        parser.error("subscription scoring requires a ChatGPT Desktop template and its namespace")
    value = controller_catalog(args.controller_root)
    profiles = profiles_from_catalog(value, args.template)
    if args.chatgpt_desktop_template:
        desktop = chatgpt_desktop_profile(
            args.controller_root, args.chatgpt_desktop_template, value["source_revision"]
        )
        if args.chatgpt_desktop_template_namespace:
            desktop["template_namespace"] = args.chatgpt_desktop_template_namespace
        if args.chatgpt_desktop_scoring_auth == "subscription":
            desktop["chatgpt_scoring_auth"] = "subscription"
        profiles.append(desktop)
    # A multi-template publication may contain several controller revisions.
    # Only attach checkout-wide provenance if it covers all the profiles.
    document = {"schema": "wildclawbench.e2e-capabilities/v1", "profiles": profiles}
    if all(row.get("controller_revision") == value["source_revision"] for row in profiles):
        document.update(controller_revision=value["source_revision"], source_hashes=value["source_hashes"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(document, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(
        json.dumps(
            {
                "source_revision": value["source_revision"],
                "products": {
                    row["harness"]: len(row["models"]) for row in profiles
                },
            }
        )
    )


if __name__ == "__main__":
    main()
