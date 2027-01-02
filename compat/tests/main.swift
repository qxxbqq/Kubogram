import Foundation

// Single-message layer 239 fixtures. The response includes a filename before
// the video attribute and a shape event after its legacy prefix.
func fixture(channel: Bool = false, mediaFlags: Int32 = 129, videoFlags: Int32 = 97, reply: Bool = false) -> Buffer {
    let b = Buffer()
    func word(_ n: UInt32) { b.appendInt32(Int32(bitPattern: n)) }
    func vector(_ count: Int32) { word(0x1cb5c415); b.appendInt32(count) }
    if channel {
        word(0xc776ba4e); word(4); word(10); word(1); word(0)
    } else {
        word(0x1d73e7ea)
    }
    vector(1)
    word(0xf901a47e); word(reply ? 0x328 : 0x320); word(0); word(47)
    word(0x59511722); b.appendInt64(123)
    word(channel ? 0xa2a5371e : 0x59511722); b.appendInt64(456)
    if reply { word(0xddb5ab75); word(16); word(46) }
    word(1700000000); serializeString("", buffer: b, boxed: false)
    word(0x52d8ccd9); b.appendInt32(mediaFlags)
    word(0x8fd4c4d8); word(0); b.appendInt64(100); b.appendInt64(200)
    serializeBytes(Buffer(data: Data([1, 2, 3])), buffer: b, boxed: false)
    word(1700000000); serializeString("video/mp4", buffer: b, boxed: false)
    b.appendInt64(4096); word(2); vector(2)
    Api.DocumentAttribute.documentAttributeFilename(fileName: "clip.mp4").serialize(b, true)
    word(0x34b22519); b.appendInt32(videoFlags); b.appendDouble(3.5); word(384); word(384)
    serializeString("h264", buffer: b, boxed: false)
    word(0xd42e08eb); vector(1); word(0xbf7291fb); word(0); b.appendInt64(0)
    word(0x1792bf72); word(0xdb716a17)
    if mediaFlags & 4 != 0 { word(20) }
    vector(0); vector(0); vector(0)
    return b
}

let query = KubogramRoundVideo.request(id: 47, channel: nil)
let reader = BufferReader(query.1)
precondition(reader.readInt32() == Int32(bitPattern: 0xda9b0d0d))
precondition(reader.readInt32() == 239)
precondition(reader.readInt32() == 0x63c66506)
let expected = Api.functions.messages.getMessages(id: [.inputMessageID(id: 47)]).1.makeData()
precondition(query.1.makeData().dropFirst(8).elementsEqual(expected))
for channel in [false, true] {
    guard let video = query.2.parse(fixture(channel: channel, reply: channel))?.first,
          !video.consumed, video.date == 1700000000,
          case let .document(_, id, _, reference, _, _, _, _, _, dc, attributes) = video.document,
          id == 100, dc == 2, reference.makeData() == Data([1, 2, 3]),
          case let .documentAttributeVideo(flags, duration, _, _, _, _, codec)? = attributes.first,
          flags == 33, duration == 3.5, codec == "h264" else { fatalError("Missing video") }
}
precondition(query.2.parse(fixture(mediaFlags: 133))?.isEmpty == true)
precondition(query.2.parse(fixture(mediaFlags: 145))?.isEmpty == true)
precondition(query.2.parse(fixture(videoFlags: 96))?.isEmpty == true)
precondition(query.2.parse(Buffer())?.isEmpty == true)
precondition(KubogramRoundVideo.request(id: 48, channel: nil).2.parse(fixture())?.isEmpty == true)
print("Round video compatibility fixtures passed")
