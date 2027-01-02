import Foundation

// Isolated layer 239 reader for single-message lookups. The main connection,
// updates and all outgoing messages continue using Telegram's original schema.
public struct KubogramRoundVideo {
    public let peer: Api.Peer
    public let document: Api.Document
    public let consumed: Bool
    public let date: Int32

    public static func request(id: Int32, channel: Api.InputChannel?) -> (FunctionDescription, Buffer, DeserializeFunctionResponse<[KubogramRoundVideo]>) {
        let ids = [Api.InputMessage.inputMessageID(id: id)]
        let query = channel.map { Api.functions.channels.getMessages(channel: $0, id: ids) } ?? Api.functions.messages.getMessages(id: ids)
        let payload = Buffer()
        payload.appendInt32(Int32(bitPattern: 0xda9b0d0d)) // invokeWithLayer
        payload.appendInt32(239)
        // This revision's appendBuffer copies bytes without advancing _size.
        query.1.makeData().withUnsafeBytes { (bytes: UnsafeRawBufferPointer) in
            if let address = bytes.baseAddress {
                payload.appendBytes(address, length: UInt(bytes.count))
            }
        }
        return (query.0, payload, DeserializeFunctionResponse<[KubogramRoundVideo]> { buffer in
            // Return an empty result for unsupported media, not a TL transport error.
            guard let video = decode(BufferReader(buffer), id: id) else { return [] }
            return [video]
        })
    }

    private static func decode(_ r: BufferReader, id: Int32) -> KubogramRoundVideo? {
        func peer() -> Api.Peer? {
            guard let tag = r.readInt32(), let value = r.readInt64() else { return nil }
            switch UInt32(bitPattern: tag) {
            case 0x59511722: return .peerUser(userId: value)
            case 0x36c6019a: return .peerChat(chatId: value)
            case 0xa2a5371e: return .peerChannel(channelId: value)
            default: return nil
            }
        }
        guard let container = r.readInt32() else { return nil }
        switch UInt32(bitPattern: container) {
        case 0x1d73e7ea: break // messages.messages
        case 0xc776ba4e: // messages.channelMessages
            guard let f = r.readInt32(), r.readInt32() != nil, r.readInt32() != nil else { return nil }
            if f & 4 != 0 && r.readInt32() == nil { return nil }
        case 0x5f206716: // messages.messagesSlice
            guard let f = r.readInt32(), f & 8 == 0, r.readInt32() != nil else { return nil }
            if f & 1 != 0 && r.readInt32() == nil { return nil }
            if f & 4 != 0 && r.readInt32() == nil { return nil }
        default: return nil
        }
        guard r.readInt32() == 0x1cb5c415, r.readInt32() == 1,
              r.readInt32() == Int32(bitPattern: 0xf901a47e),
              let flags = r.readInt32(), let flags2 = r.readInt32(),
              r.readInt32() == id, flags & (1 << 9) != 0 else { return nil }
        if flags & (1 << 8) != 0 && peer() == nil { return nil }
        if flags & (1 << 29) != 0 && r.readInt32() == nil { return nil }
        if flags2 & (1 << 12) != 0 && parseBytes(r) == nil { return nil }
        guard let destination = peer() else { return nil }
        if flags & (1 << 28) != 0 && peer() == nil { return nil }
        if flags & 4 != 0 {
            guard r.readInt32() == 0x4e4df4bb, Api.MessageFwdHeader.parse_messageFwdHeader(r) != nil else { return nil }
        }
        if flags & (1 << 11) != 0 && r.readInt64() == nil { return nil }
        if flags2 & 1 != 0 && r.readInt64() == nil { return nil }
        if flags2 & (1 << 19) != 0 && peer() == nil { return nil }
        if flags & 8 != 0 {
            guard let tag = r.readInt32() else { return nil }
            if tag == Int32(bitPattern: 0xddb5ab75) {
                // Layer 239 extends the legacy reply header after quote_offset.
                guard case let .messageReplyHeader(f, _, _, _, _, _, _, _, _)? = Api.MessageReplyHeader.parse_messageReplyHeader(r),
                      f & (1 << 14) == 0 else { return nil }
                if f & (1 << 11) != 0 && r.readInt32() == nil { return nil }
                if f & (1 << 12) != 0 && parseBytes(r) == nil { return nil }
            } else if tag != 240843065 || Api.MessageReplyHeader.parse_messageReplyStoryHeader(r) == nil {
                return nil
            }
        }
        guard let date = r.readInt32(), parseBytes(r) != nil else { return nil }
        if flags2 & (1 << 15) != 0 {
            guard r.readInt32() == 0x1cb5c415, let count = r.readInt32(), (0...4096).contains(count) else { return nil }
            for _ in 0..<count {
                guard r.readInt32() == 0x0c1032f2, r.readInt32() != nil, r.readInt32() != nil else { return nil }
            }
        }
        // Never reinterpret expiring, spoiler, or missing media as a normal file.
        guard r.readInt32() == 0x52d8ccd9, let mediaFlags = r.readInt32(),
              mediaFlags & 1 != 0, mediaFlags & 0x14 == 0,
              r.readInt32() == Int32(bitPattern: 0x8fd4c4d8),
              let document = readDocument(r) else { return nil }
        return KubogramRoundVideo(peer: destination, document: document, consumed: flags & 32 == 0, date: date)
    }

    private static func readDocument(_ r: BufferReader) -> Api.Document? {
        guard let flags = r.readInt32(), let id = r.readInt64(), let hash = r.readInt64(),
              let reference = parseBytes(r), let date = r.readInt32(), let mime = parseString(r),
              mime.hasPrefix("video/"), let size = r.readInt64(), size > 0 else { return nil }
        var thumbs: [Api.PhotoSize]?
        var videos: [Api.VideoSize]?
        if flags & 1 != 0 {
            guard r.readInt32() == 0x1cb5c415, let values = Api.parseVector(r, elementSignature: 0, elementType: Api.PhotoSize.self) else { return nil }
            thumbs = values
        }
        if flags & 2 != 0 {
            guard r.readInt32() == 0x1cb5c415, let values = Api.parseVector(r, elementSignature: 0, elementType: Api.VideoSize.self) else { return nil }
            videos = values
        }
        guard let dc = r.readInt32(), r.readInt32() == 0x1cb5c415,
              let count = r.readInt32(), (1...32).contains(count) else { return nil }
        for _ in 0..<count {
            guard let tag = r.readInt32() else { return nil }
            if tag == 0x34b22519 || tag == 0x43c57c48 {
                guard let f = r.readInt32(), f & 1 != 0, let duration = r.readDouble(),
                      duration.isFinite, duration > 0, duration <= 3600,
                      let w = r.readInt32(), let h = r.readInt32(), w > 0, h > 0 else { return nil }
                let preload = f & 4 != 0 ? r.readInt32() : nil
                let start = f & 16 != 0 ? r.readDouble() : nil
                let codec = f & 32 != 0 ? parseString(r) : nil
                guard f & 4 == 0 || preload != nil, f & 16 == 0 || start != nil,
                      f & 32 == 0 || codec != nil else { return nil }
                // Stop at the legacy video prefix. No subsequent objects are
                // consumed, so shape events and newer User/Chat types stay local.
                if f & 64 != 0 && r.readInt32() != Int32(bitPattern: 0xd42e08eb) { return nil }
                let attribute = Api.DocumentAttribute.documentAttributeVideo(flags: f & 63, duration: duration, w: w, h: h, preloadPrefixSize: preload, videoStartTs: start, videoCodec: codec)
                return .document(flags: flags, id: id, accessHash: hash, fileReference: reference, date: date, mimeType: mime, size: size, thumbs: thumbs, videoThumbs: videos, dcId: dc, attributes: [attribute])
            }
            guard Api.parse(r, signature: tag) is Api.DocumentAttribute else { return nil }
        }
        return nil
    }
}
