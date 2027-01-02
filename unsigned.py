"""Only embed provisioning profiles when provided, as for the upstream test host."""
from pathlib import Path
import re
import sys

rules = Path(sys.argv[1] if len(sys.argv) > 1 else "build-system/bazel-rules/rules_apple/apple/internal/ios_rules.bzl")
text = rules.read_text(encoding="utf8")
result, count = re.subn(
    r"if platform_prerequisites\.platform\.is_device:(\s+processor_partials\.append\(\s+partials\.provisioning_profile_partial\(\s+actions = actions,\s+profile_artifact = ([\w.]+),)",
    r"if platform_prerequisites.platform.is_device and \2:\1", text)
assert count == 6 and result.count("partials.provisioning_profile_partial(") == 7
rules.write_text(result, encoding="utf8")
