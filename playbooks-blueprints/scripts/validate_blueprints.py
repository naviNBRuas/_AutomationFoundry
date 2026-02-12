import os
import sys
import yaml
import json
import jsonschema
from jsonschema import validate

def load_schema(schema_path):
    with open(schema_path, 'r') as f:
        return json.load(f)

def validate_blueprints(blueprints_dir, schema):
    validation_failed = False
    
    # Iterate over all files in the blueprints directory
    for root, dirs, files in os.walk(blueprints_dir):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                file_path = os.path.join(root, file)
                print(f"Validating {file_path}...", end="")
                
                try:
                    with open(file_path, 'r') as f:
                        blueprint_data = yaml.safe_load(f)
                        
                    validate(instance=blueprint_data, schema=schema)
                    print(" OK")
                    
                except jsonschema.exceptions.ValidationError as err:
                    print(f" FAILED")
                    print(f"  Error: {err.message}")
                    print(f"  Path: {list(err.path)}")
                    validation_failed = True
                except Exception as e:
                    print(f" FAILED")
                    print(f"  Error: {str(e)}")
                    validation_failed = True

    return not validation_failed

if __name__ == "__main__":
    # Define paths relative to the script location
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    schema_path = os.path.join(project_root, "schemas", "blueprint-v1.json")
    blueprints_dir = os.path.join(project_root, "blueprints")

    if not os.path.exists(schema_path):
        print(f"Error: Schema file not found at {schema_path}")
        sys.exit(1)

    try:
        schema = load_schema(schema_path)
    except Exception as e:
        print(f"Error loading schema: {e}")
        sys.exit(1)

    print(f"Using schema: {schema_path}")
    success = validate_blueprints(blueprints_dir, schema)

    if success:
        print("\nAll blueprints validated successfully.")
        sys.exit(0)
    else:
        print("\nValidation failed for some blueprints.")
        sys.exit(1)
