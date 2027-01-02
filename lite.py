"""Reapply iPhone 6 limits to both render and history paths of Telegram 13.5."""
from pathlib import Path
import re

def optimize(root):
    sources = {}
    for path in (root / "submodules").rglob("*.swift"):
        sources.setdefault(path.stem, []).append(path)

    def edit(name, *changes):
        path, = sources[name]
        text = path.read_text(encoding="utf8")
        for pattern, replacement, expected in changes:
            text, count = re.subn(pattern, replacement, text, flags=re.M)
            assert count == expected, (path, pattern, count)
        path.write_text(text, encoding="utf8")

    def literal(before, after, count=1):
        return (re.escape(before), after, count)

    edit("ListView", literal("invisibleInset: CGFloat = 500.0", "invisibleInset: CGFloat = 240.0"),
         literal("self.preloadPages ? 500.0", "self.preloadPages ? 240.0"))
    edit("ChatHistoryListNode", literal(".Initial(count: historyMessageCount)", ".Initial(count: 30)", 3))
    for name in ("ChatListNode", "ChatListV2PageData"):
        edit(name, literal("preloadItems.count >= 30", "preloadItems.count >= 8"))
    edit("ChatHistoryPreloadManager",
         literal("min(3, strongSelf.entries.count)", "min(1, strongSelf.entries.count)"),
         literal("min(3, self.entries.count)", "min(1, self.entries.count)"),
         literal("self.entries.prefix(3)", "self.entries.prefix(1)"))
    edit("LRUAnimationCache", literal("var cacheSize = 100", "var cacheSize = 16"))
    for name in ("AnimatedStickerUtils", "FetchPhotoLibraryImageResource", "SoftwareVideoLayerFrameManager"):
        edit(name, literal("ThreadPool(threadCount: 3,", "ThreadPool(threadCount: 2,"))
    for codec in ("DCT", "Subcodec"):
        edit(codec + "AnimationCacheImpl",
             (r"let fetchQueueCount: Int\n +if ProcessInfo.*\n +fetchQueueCount = 3\n +} else \{\n +fetchQueueCount = 2\n +}",
              "let fetchQueueCount = 1", 1))
        edit(codec + "MultiAnimationRendererImpl",
             (r"if !ProcessInfo\.processInfo\.isLowPowerModeEnabled .*?\n +self.frameSkip = 1\n +} else \{\n +self.frameSkip = 2\n +}",
              "self.frameSkip = 4", 1),
             literal("RunLoop.main.add(displayTimer, forMode: .common)", "RunLoop.main.add(displayTimer, forMode: .default)"))
    edit("MediaAutoDownloadSettings",
         (r"(?s:public static let `default`: EnergyUsageSettings = \{.*?\n    \}\(\))",
          "public static let `default`: EnergyUsageSettings = {\n"
          "        var settings = EnergyUsageSettings.powerSavingDefault\n"
          "        settings.activationThreshold = 96\n        return settings\n    }()", 1),
         (r"preset: \.(medium|high), custom: nil", "preset: .low, custom: nil", 2),
         literal("downloadInBackground: true, energyUsageSettings:", "downloadInBackground: false, energyUsageSettings:"),
         (r"^(public func shouldPredownloadMedia\(.*\{)\n(?s:.*?)^}", r"\1\n    return false\n}", 1))
    edit("InteractiveTextNodeWithEntities", literal("self.enableLooping = context.sharedContext.energyUsageSettings.loopEmoji",
                                                   "self.enableLooping = true"))
    edit("ChatMessageTextBubbleContentNode", literal("areContentAnimationsEnabled: item.context.sharedContext.energyUsageSettings.loopEmoji,",
                                                    "areContentAnimationsEnabled: true,"))
    edit("ChatMessageAnimatedStickerItemNode", literal("var playbackMode: AnimatedStickerPlaybackMode = .loop",
                                                      "var playbackMode: AnimatedStickerPlaybackMode = .once"))
    edit("ChatMessageGiftBubbleContentNode", literal("playbackMode: .loop,", "playbackMode: .once,"))
    edit("GiftCompositionComponent", literal("var loop = false", ""),
         (r"^ +loop = true$", "", 1), literal("playbackMode: loop ? .loop : .once,", "playbackMode: .once,"),
         literal("if loop { node.playLoop() } else { node.playOnce() }", "node.playOnce()"))
    edit("ChatListItem", literal("if let photo = photo, item.context.sharedContext.energyUsageSettings.loopEmoji,",
                                 "if let photo = photo,"))
    edit("ChatMessageDateHeader", literal("if peer.isPremium && context.sharedContext.energyUsageSettings.autoplayVideo {",
                                          "if peer.isPremium {"))
    edit("AvatarVideoNode", literal("private let maxVideoLoopCount = 2", "private let maxVideoLoopCount = Int.max"))
    edit("TelegramEngineMessages",
         (r"^(        public func storySubscriptions\(.*\{)\n(?s:.*?)^        }",
          r"\1\n            return .single(EngineStorySubscriptions(accountItem: nil, items: [], hasMoreToken: nil))\n        }", 1),
         (r"^(        public func preloadStorySubscriptions\(.*\{)\n(?s:.*?)^        }",
          r"\1\n            return .single([:])\n        }", 1))
    edit("Account", (r"^ +self\.(filtered|hidden)StorySubscriptionsContext = StorySubscriptionsContext\(.*$",
                     r"            self.\1StorySubscriptionsContext = nil", 2))
