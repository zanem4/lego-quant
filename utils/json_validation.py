# validates json

# imports
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012


def validate_json(data: dict) -> None:

    # Locate the schemas directory
    schema_dir = Path(__file__).resolve().parent.parent / "schemas"

    # Create a schema registry
    registry = Registry()

    # Recursively load every schema file
    for path in schema_dir.rglob("*.schema.json"):
        schema = json.loads(path.read_text(encoding="utf-8"))

        # Verify that the schema itself is valid
        Draft202012Validator.check_schema(schema)

        # Create a resource from the schema
        resource = Resource.from_contents(
            schema,
            default_specification=DRAFT202012
        )

        # Add the resource to the registry
        registry = registry.with_resource(
            path.as_uri(),
            resource
        )

    # Locate the master schema
    master_path = schema_dir / "meta" / "master.schema.json"

    # Construct the validator
    validator = Draft202012Validator(
        {"$ref": master_path.as_uri()},
        registry=registry
    )

    # Validate the experiment
    validator.validate(data)