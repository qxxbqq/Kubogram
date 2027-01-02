"""Use the single-window lifecycle and the pre-glass UI of the pinned tree."""
from pathlib import Path
from textwrap import dedent

def apply(root):
    def swap(name, before, after):
        path = root / "submodules" / name
        text = path.read_text()
        assert text.count(before) == 1, (name, before)
        path.write_text(text.replace(before, after))

    def replace(name, changes):
        path = root / name
        lines = path.read_text().splitlines(keepends=True)
        for start, stop, marker, value in sorted(changes, reverse=True):
            assert marker in lines[start - 1], (path, start, lines[start - 1])
            prefix = " " * (len(lines[start - 1]) - len(lines[start - 1].lstrip()))
            lines[start-1:stop] = [prefix + line + "\n" if line else "\n"
                                   for line in dedent(value).strip("\n").splitlines()]
        path.write_text("".join(lines))

    replace("Telegram/BUILD", [(1898, 1914, "UIApplicationSceneManifest", "")])
    ui = "submodules/TelegramUI/Sources/"
    display = "submodules/Display/Source/"
    (root / ui / "SceneDelegate.swift").write_text("// Single window managed by AppDelegate.\n")
    replace(ui+"AppDelegate.swift", [
        (112, 151, "weak var scene:", """
            var isApplicationInForeground: Bool {
                return UIApplication.shared.applicationState != .background
            }

            var statusBarFrame: CGRect {
                return UIApplication.shared.statusBarFrame
            }

            var keyboardWindow: UIWindow? {
        """),
        (425, 425, "ApplicationStatusBarHost(scene:", "let statusBarHost = ApplicationStatusBarHost()"),
        (446, 449, "first start", ""),
        (1873, 1873, "return true", """
            self.mainWindow?.updateDeviceMetrics()
            self.window?.makeKeyAndVisible()
            return true
        """),
        (1876, 1930, "configurationForConnecting", """
            func applicationDidBecomeActive(_ application: UIApplication) { self.handleDidBecomeActive() }
            func applicationWillResignActive(_ application: UIApplication) { self.handleWillResignActive() }
            func applicationDidEnterBackground(_ application: UIApplication) { self.handleDidEnterBackground() }
            func applicationWillEnterForeground(_ application: UIApplication) { self.handleWillEnterForeground() }

            func application(_ application: UIApplication, open url: URL, options: [UIApplication.OpenURLOptionsKey: Any] = [:]) -> Bool {
                self.handleOpenURL(url)
                return true
            }

            func application(_ application: UIApplication, continue userActivity: NSUserActivity, restorationHandler: @escaping ([UIUserActivityRestoring]?) -> Void) -> Bool {
                return self.handleUserActivity(userActivity)
            }

            func application(_ application: UIApplication, performActionFor shortcutItem: UIApplicationShortcutItem, completionHandler: @escaping (Bool) -> Void) {
                self.handleShortcutItem(shortcutItem, completionHandler: completionHandler)
            }
        """),
    ])
    (root / display / "UIApplicationWindowScenes.swift").write_text("""import UIKit

public extension UIApplication {
    var allWindowSceneWindows: [UIWindow] { return self.windows }
}
""")
    replace(display+"NativeWindowHostView.swift", [
        (321, 322, "UIScene.willDeactivateNotification", """
            NotificationCenter.default.addObserver(self, selector: #selector(self.sceneActivationChanged(_:)), name: UIApplication.willResignActiveNotification, object: nil)
            NotificationCenter.default.addObserver(self, selector: #selector(self.sceneActivationChanged(_:)), name: UIApplication.didBecomeActiveNotification, object: nil)
        """),
        (326, 329, "guard let scene", "let deactivates = notification.name == UIApplication.willResignActiveNotification")
    ])
    # Xcode 16 cannot typecheck iOS 26 symbols even inside #available branches.
    glass = "submodules/TelegramUI/Components/GlassBackgroundComponent/Sources/GlassBackgroundComponent.swift"
    replace(glass, [
        (523, 532, "#available", "do {"),
        (633, 633, "overrideUserInterfaceStyle", ""),
        (677, 695, "#available", "do {"),
        (822, 833, "if let nativeView", ""),
        (961, 1007, "} else {", ""),
        (1075, 1077, "#available", ""),
        (1083, 1094, "#available", "do {"),
        (1212, 1212, "overrideUserInterfaceStyle", ""),
    ])
    debug = root / ui / "ContextMenuMorphDebugController.swift"
    debug.write_text(debug.read_text().replace("UIGlassEffect(style: .regular)", "UIBlurEffect(style: .regular)"))
    swap("Display/Source/WindowContent.swift", "window?.windowScene?.screen.bounds.size", "window?.screen.bounds.size")
    swap("Display/Source/WindowContent.swift", "if let sceneWindows = window.windowScene?.windows {",
         "do {\n                let sceneWindows = UIApplication.shared.windows")
    swap("LegacyUI/Sources/TelegramInitializeLegacyComponents.swift",
         "legacyComponentsApplication?.delegate?.window??.windowScene?.interfaceOrientation",
         "legacyComponentsApplication?.statusBarOrientation")
    swap("LegacyUI/Sources/TelegramInitializeLegacyComponents.swift",
         "legacyComponentsApplication?.delegate?.window??.windowScene?.statusBarManager?.statusBarFrame",
         "legacyComponentsApplication?.statusBarFrame")
    swap("LegacyUI/Sources/LegacyController.swift",
         "legacyComponentsApplication!.delegate!.window!?.windowScene?.statusBarManager?.statusBarFrame",
         "legacyComponentsApplication?.statusBarFrame")
    swap("LegacyMediaPickerUI/Sources/LegacyICloudFilePicker.swift", "UIScene.didActivateNotification",
         "UIApplication.didBecomeActiveNotification")
    swap("Camera/CameraNeo/Sources/CameraPreviewView.swift", "self.window?.windowScene?.interfaceOrientation ?? .portrait",
         "UIApplication.shared.statusBarOrientation")
    replace("submodules/Camera/CameraLegacy/Sources/CameraPreviewView.swift", [
        (49, 50, "let windowScene", "let statusBarOrientation = UIApplication.shared.statusBarOrientation"),
        (53, 53, "let windowSize", "let windowSize = self.window?.bounds.size ?? UIScreen.main.bounds.size")
    ])
    components = "TelegramUI/Components/"
    swap(components+"VideoMessageCameraScreen/Sources/VideoMessageCameraScreen.swift",
         "self.containerView.window?.windowScene?.interfaceOrientation", "UIApplication.shared.statusBarOrientation")
    swap(components+"LensTransition/Sources/LiquidMorphTransition.swift",
         "container.window?.windowScene?.screen", "container.window?.screen")
    swap(components+"LensTransition/Sources/LensTransitionContainer.swift",
         " || sourceWindow.windowScene !== menuWindow.windowScene", "")
    swap(components+"Wallet/WalletCardComponent/Sources/WalletTransferCardComponent.swift",
         "let window = self.window else", "self.window != nil else")
    swap(components+"Chat/ChatMessageTransferBubbleContentNode/Sources/ChatMessageTransferBubbleContentNode.swift",
         "let window = self.cardIcon?.window else", "self.cardIcon?.window != nil else")
    for path, prefix in [
        ("Wallet/WalletCardComponent/Sources/WalletTransferCardComponent.swift", "window."),
        ("Wallet/WalletCardComponent/Sources/WalletCardComponent.swift", "self.window?."),
        ("Chat/ChatMessageTransferBubbleContentNode/Sources/ChatMessageTransferBubbleContentNode.swift", "window.")
    ]:
        swap(components+path, prefix+"windowScene?.interfaceOrientation ?? .portrait", "UIApplication.shared.statusBarOrientation")
