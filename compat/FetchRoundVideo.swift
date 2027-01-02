import Foundation
import MtProtoKit
import Postbox
import SwiftSignalKit
import TelegramApi

func kubogramFetchRoundVideo(account: Account, peer: Peer, id: MessageId) -> Signal<Void, NoError> {
    let channel: Api.InputChannel?
    if id.peerId.namespace == Namespaces.Peer.CloudChannel {
        guard let input = apiInputChannel(peer) else { return .complete() }
        channel = input
    } else if id.peerId.namespace == Namespaces.Peer.CloudUser || id.peerId.namespace == Namespaces.Peer.CloudGroup {
        channel = nil
    } else {
        return .complete()
    }
    return account.network.request(KubogramRoundVideo.request(id: id.id, channel: channel), automaticFloodWait: false)
    |> `catch` { _ in Signal<[KubogramRoundVideo], NoError>.single([]) }
    |> mapToSignal { result -> Signal<Void, NoError> in
        guard let video = result.first, video.peer.peerId == id.peerId,
              let file = telegramMediaFileFromApiDocument(video.document, altDocuments: nil),
              file.isInstantVideo else { return .complete() }
        return account.postbox.transaction { transaction -> Void in
            transaction.updateMessage(id, update: { current in
                guard current.timestamp == video.date, current.media.count == 1,
                      current.media.first is TelegramMediaUnsupported else { return .skip }
                var attributes = current.attributes
                if !attributes.contains(where: { $0 is ConsumableContentMessageAttribute }) {
                    attributes.append(ConsumableContentMessageAttribute(consumed: video.consumed))
                }
                var tags = current.tags
                tags.insert(.voiceOrInstantVideo)
                return .update(StoreMessage(
                    id: current.id, globallyUniqueId: current.globallyUniqueId, groupingKey: current.groupingKey,
                    threadId: current.threadId, timestamp: current.timestamp, flags: StoreMessageFlags(current.flags),
                    tags: tags, globalTags: current.globalTags, localTags: current.localTags,
                    forwardInfo: current.forwardInfo.flatMap(StoreMessageForwardInfo.init),
                    authorId: current.author?.id, text: current.text, attributes: attributes, media: [file]
                ))
            })
        }
    }
}
