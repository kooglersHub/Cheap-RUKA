"""Extract a traceable inventory of exported Onshape dimensions and variables."""

import json
import re
from collections import Counter
from pathlib import Path

FEATURE = re.compile(r"features\.(\w+)\s*=\s*function\(id\)")
NAME = re.compile(r'annotation\s*\{\s*"Feature Name"\s*:\s*"([^"]*)"')
INITIAL_GUESS = re.compile(r"const initialGuess\w+\s*=\s*(\{.*\})\s*;")
CIRCLE = re.compile(r'skCircle\(sketch,\s*"([^"]+)"')
CONSTRAINT = re.compile(r"ConstraintType\.(\w+)")
ENTITIES = re.compile(r'"local(?:First|Second|Third)"\s*:\s*"([^"]+)"')
EXPRESSION = re.compile(
    r"""(?:"(\w+)"\s*:\s*)?\{\s*'value'\s*:\s*try\((.*?)\),\s*"""
    r''''expression'\s*:\s*"((?:\\.|[^"\\])*)"'''
)
LITERAL = re.compile(
    r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*(?:\*\s*(\w+))?"
)


def analyze_studio(path):
    source = path.read_text(encoding="utf-8-sig")
    variables, features, parameters, sketch_circles = [], [], [], []
    initial_guess = {}
    feature_id = feature_name = None
    for line_number, line in enumerate(source.splitlines(), 1):
        if definition := FEATURE.search(line):
            feature_id = definition.group(1)
            feature_name = None
            initial_guess = {}
        if guess := INITIAL_GUESS.search(line):
            initial_guess = json.loads(guess.group(1))
        if name := NAME.search(line):
            feature_name = name.group(1)
            features.append(
                {"id": feature_id, "name": feature_name, "line": line_number}
            )
        matches = list(EXPRESSION.finditer(line))
        dimension = CONSTRAINT.search(line)
        if circle := CIRCLE.search(line):
            entity_id = circle.group(1)
            sketch_circles.append(
                {
                    "feature_id": feature_id,
                    "feature": feature_name,
                    "line": line_number,
                    "entity_id": entity_id,
                    "initial_guess": initial_guess.get(entity_id),
                }
            )
        for match in matches:
            field, script, expression = match.groups()
            literal = LITERAL.fullmatch(script.strip())
            parameters.append(
                {
                    "feature": feature_name,
                    "feature_id": feature_id,
                    "line": line_number,
                    "field": field,
                    "constraint_type": dimension.group(1) if dimension else None,
                    "sketch_entities": ENTITIES.findall(line),
                    "expression": expression,
                    "script": script,
                    "value": float(literal.group(1)) if literal else None,
                    "unit": literal.group(2) if literal else None,
                }
            )
        if "assignVariable(" in line:
            name = re.search(r'"name"\s*:\s*"([^"]+)"', line)
            mode = re.search(r"VariableMode\.(\w+)", line)
            value = next(
                (p for p in parameters[-len(matches) :] if p["field"] == "value"), None
            )
            if name and mode:
                variables.append(
                    {
                        "name": name.group(1),
                        "mode": mode.group(1),
                        "line": line_number,
                        "value": value if mode.group(1) == "ASSIGNED" else None,
                    }
                )
    local_variables = {v["name"] for v in variables}
    references = set(re.findall(r"lookup\(['\"]([^'\"]+)['\"]\)", source))
    operations = Counter(re.findall(r"\b(\w+)\(context,\s*id\s*\+", source))
    return {
        "file": path.name,
        "version": re.search(r"FeatureScript (\d+)", source).group(1),
        "imports": re.findall(r'\bimport\s*\(path\s*:\s*"([^"]+)"', source),
        "operations": operations,
        "features": features,
        "variables": variables,
        "lookup_without_local_definition": sorted(references - local_variables),
        "parameters": parameters,
        "sketch_circles": sketch_circles,
    }


def analyze(directory, output):
    studios = [analyze_studio(p) for p in sorted(directory.glob("*.fs"))]
    output.write_text(
        json.dumps(studios, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return studios


if __name__ == "__main__":
    deliverables = Path(__file__).resolve().parent
    analyze(
        deliverables.parent / "RUKA-FeatureScript",
        deliverables / "featurescript-parameter.json",
    )
