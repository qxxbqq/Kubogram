"""Telegram 13.5 compile probe. Run at the root of the pinned upstream tree."""
from pathlib import Path
import json
import platform
from lite import optimize
import legacy_ui

def patch(path, before, after):
    p = Path(path)
    text = p.read_text()
    assert before in text, (path, before)
    p.write_text(text.replace(before, after))

versions = Path("versions.json")
pins = json.loads(versions.read_text())
assert pins["app"] == "13.5" and pins["bazel"].startswith("9.2.0:")
if platform.machine() == "x86_64":
    # https://releases.bazel.build/9.2.0/release/bazel-9.2.0-darwin-x86_64.sha256
    pins["bazel"] = "9.2.0:14c9bcb01303b38192e0e2895051c1bcf19bf89d7e416f5aeeeb48b6b624cfbf"
    versions.write_text(json.dumps(pins))

config = Path("build-system/appstore-configuration.json")
settings = json.loads(config.read_text())
# Non-login compile probe: independent container, no production credentials.
settings.update(bundle_id="io.qxxbqq.kubogram.experimental", team_id="KUBOGRAM01",
                api_id="1", api_hash="0"*32, enable_siri=False, enable_icloud=False)
config.write_text(json.dumps(settings))
patch("Telegram/BUILD", 'minimum_os_version = "15.0"', 'minimum_os_version = "12.0"')
patch("Telegram/BUILD", "<string>Telegram</string>", "<string>Kubogram Lab</string>")
patch("Telegram/BUILD", 'app_icons = [ ":{}_icon".format(name) for name in composer_icon_folders ],',
      'app_icons = glob(["Telegram-iOS/DefaultAppIcon.xcassets/AppIconLLC.appiconset/*"]),')
patch("submodules/TelegramApi/Package.swift", "platforms: [.macOS(.v10_13)]",
      "platforms: [.macOS(.v10_13), .iOS(.v12)]")
td = Path("third-party/td/build-td-bazel.sh")
td.write_text(td.read_text().replace("-DIOS_DEPLOYMENT_TARGET=13.0", "-DIOS_DEPLOYMENT_TARGET=12.0")
              .replace("-miphoneos-version-min=13.0", "-miphoneos-version-min=12.0")
              .replace("arm64-apple-ios13.0 ", "arm64-apple-ios12.0 ")
              .replace("-DCMAKE_TOOLCHAIN_FILE=toolchain.cmake", "-DCMAKE_TOOLCHAIN_FILE=toolchain.cmake -DCMAKE_OSX_ARCHITECTURES=arm64"))
for lib in ["libjxl", "mozjpeg", "webp", "svt-av1"]:
    patch(f"third-party/{lib}/build-{lib}-bazel.sh", "-miphoneos-version-min=13.0", "-miphoneos-version-min=12.0")
patch("submodules/ffmpeg/Sources/FFMpeg/build-ffmpeg-bazel.sh", 'DEPLOYMENT_TARGET="13.0"', 'DEPLOYMENT_TARGET="12.0"')
optimize(Path("."))
legacy_ui.apply(Path("."))
with open(".bazelrc", "a") as f:
    f.write("""
build --//Telegram:disableProvisioningProfiles
build --//Telegram:disableExtensions
build --features=disable_legacy_signing
build --keep_going
build --ios_minimum_os=12.0
""")
