import sys
from pathlib import Path

from vulture import Vulture

PATHS = ["epcube_api", "custom_components", "scripts", "tests"]
API_VOCABULARY = (Path("epcube_api/models").resolve(), Path("epcube_api/const.py").resolve())
HOME_ASSISTANT_HOOKS = [
    "async_*",
    "_async_*",
    "_attr_*",
    "entity_description",
    "device_info",
    "is_on",
    "native_value",
    "current_option",
    "extra_state_attributes",
    "entry_data",
    "VERSION",
    "EpCubeConfigFlow",
    "kwargs",
]
DUNDER_EXIT_ARGS = ["exc_type", "exc", "tb"]
DECORATORS = ["@pytest.fixture", "@field_validator", "@model_validator"]


def is_api_vocabulary(filename: Path, kind: str) -> bool:
    return kind == "variable" and any(filename.resolve().is_relative_to(p) for p in API_VOCABULARY)


scan = Vulture(ignore_names=HOME_ASSISTANT_HOOKS + DUNDER_EXIT_ARGS, ignore_decorators=DECORATORS)
scan.scavenge(PATHS)
unused = [
    item.get_report()
    for item in scan.get_unused_code()
    if not is_api_vocabulary(Path(item.filename), item.typ)
]
if unused:
    print("✖ check:unused - dead code (fields and enum members of the API are exempt):\n")
    print("\n".join(f"  {line}" for line in unused))
    sys.exit(1)
print("✓ check:unused - no dead code")
