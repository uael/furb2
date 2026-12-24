import Foundation
import Network

/// What the server says, as `Site.live` in `voice.py` tells it. `kind` is null in an ack alone.
nonisolated struct Event: Decodable, Sendable {
  let kind, epoch, down, why, text, voice: String?
  let ack, got, waits, n, left: Int?
  let works, owes, all: Bool?
  let rate: Double?
  let voices: [String]?

  enum CodingKeys: String, CodingKey { case kind = "is_", epoch, down, why, text, voice, ack, got, waits, n, left, works, owes, all, rate, voices }
}

/// The line to the server. What he says stands here, and on the disk of the phone, until the server has it.
@Observable final class Line {
  enum Kind: UInt8 { case sound, event, behind }
  struct Packet { let number: UInt32, kind: Kind, bytes: Data; var sent = false, kept = false }

  private(set) var on = false
  private(set) var lost = false
  private(set) var renews = false
  private(set) var queue: [Packet] = []
  private(set) var network = true
  /// Whether the phone has no room for what he said, so it stands in the memory alone and is tried again.
  private(set) var full = false
  /// When the connection went, for as long as it is gone.
  private(set) var since: Date?

  @ObservationIgnored var hears: (Event) -> Void = { _ in }
  @ObservationIgnored var sounds: (Data) -> Void = { _ in }
  @ObservationIgnored var taken: () -> Void = {}
  /// The seconds of the voice that still wait to sound here: only the phone knows what he heard.
  @ObservationIgnored var left: () -> Double? = { nil }
  @ObservationIgnored var voice = "Marie"
  /// Whether a call wants the line. With none it stands only while something waits to be sent.
  /// Of what sounded in a call before nothing is here, so a call that begins asks for the rest anew.
  @ObservationIgnored var calls = false { didSet { if calls { epoch = "" } } }

  @ObservationIgnored private var task: URLSessionWebSocketTask?
  @ObservationIgnored private var seen = Date.now
  @ObservationIgnored private var again: Task<Void, Never>?
  @ObservationIgnored private var wait = 0.5
  @ObservationIgnored private var epoch = ""
  @ObservationIgnored private var got: UInt32 = 0
  @ObservationIgnored private let page = UUID().uuidString
  @ObservationIgnored private let client: String
  @ObservationIgnored private let paths = NWPathMonitor()
  @ObservationIgnored private var last: UInt32 { didSet { UserDefaults.standard.set(Int(last), forKey: "last") } }
  private static let journal = URL.applicationSupportDirectory.appending(path: "line")

  static var address: URL? { UserDefaults.standard.string(forKey: "address").flatMap(URL.init(string:)) }

  init() {
    let kept = UserDefaults.standard
    // Who puts the app on a phone starts it once with -address, and nobody types it.
    if let given = kept.string(forKey: "address") { kept.set(given, forKey: "address") }
    client = kept.string(forKey: "client") ?? String(UUID().uuidString.prefix(8))
    kept.set(client, forKey: "client")
    last = UInt32(kept.integer(forKey: "last"))
    try? FileManager.default.createDirectory(at: .applicationSupportDirectory, withIntermediateDirectories: true)
    queue = Self.stored()
    paths.pathUpdateHandler = { [weak self] path in
      let there = path.status == .satisfied
      Task { @MainActor in self?.goes(there) }
    }
    paths.start(queue: .main)
    Task { [weak self] in
      while let self {
        beats()
        try? await Task.sleep(for: .seconds(1))
      }
    }
  }

  func put(_ kind: Kind, _ bytes: Data) {
    last += 1
    queue.append(Packet(number: last, kind: kind, bytes: bytes))
    send()
    if !on { keep() }  // nobody has it but this phone, which can end the app at any moment
  }

  func tell(_ event: [String: Any]) {
    if let bytes = try? JSONSerialization.data(withJSONObject: event) { put(.event, bytes) }
  }

  func dial() {
    again?.cancel()
    guard task == nil, calls || !queue.isEmpty, let address = Self.address, var parts = URLComponents(url: address, resolvingAgainstBaseURL: false) else { return }
    parts.scheme = parts.scheme == "http" ? "ws" : "wss"
    parts.path = "/live"
    parts.queryItems = [.init(name: "client", value: client), .init(name: "page", value: page), .init(name: "voice", value: voice)]
    if calls { parts.queryItems! += [.init(name: "call", value: "1"), .init(name: "epoch", value: epoch), .init(name: "got", value: String(got))] }
    guard let url = parts.url else { return }
    let task = URLSession.shared.webSocketTask(with: url)
    task.maximumMessageSize = 1 << 22
    self.task = task
    seen = .now
    task.resume()
    Task { [weak self] in
      do {
        while true {
          let message = try await task.receive()
          guard let self, self.task === task else { return }
          seen = .now
          takes(message)
        }
      } catch {
        guard let self, self.task === task else { return }
        if task.closeCode.rawValue == 4000, calls { taken() } else { drop() }
      }
    }
  }

  func hang() {
    let old = task
    task = nil
    on = false
    for at in queue.indices { queue[at].sent = false }
    old?.cancel(with: .normalClosure, reason: nil)
  }

  func ack() {
    var said: [String: Any] = ["ack": Int(got)]
    if let left = left() { said["left"] = left }
    guard on, let bytes = try? JSONSerialization.data(withJSONObject: said) else { return }
    task?.send(.string(String(decoding: bytes, as: UTF8.self))) { _ in }
  }

  private func drop() {
    hang()
    lost = true
    since = since ?? .now
    let wait = wait
    again = Task { [weak self] in
      try? await Task.sleep(for: .seconds(wait))
      if !Task.isCancelled { self?.dial() }
    }
    self.wait = min(wait * 1.5, 5)
  }

  private func goes(_ there: Bool) {
    network = there
    guard there else { return }
    wait = 0.5
    dial()
  }

  private func beats() {
    if task != nil, Date.now.timeIntervalSince(seen) > (on ? 10 : 8) { drop() }
    if left() ?? 0 > 0 { ack() }
    keep()
  }

  /// All that waits goes at once, and all but the last of it says that more comes.
  private func send() {
    guard on, let task else { return }
    let fresh = queue.indices.filter { !queue[$0].sent }
    for at in fresh {
      let one = queue[at], kind = one.kind == .sound && at != fresh.last ? Kind.behind : one.kind
      task.send(.data(withUnsafeBytes(of: one.number.littleEndian) { Data($0) } + [kind.rawValue] + one.bytes)) { _ in }
      queue[at].sent = true
    }
  }

  private func takes(_ message: URLSessionWebSocketTask.Message) {
    switch message {
    case .string(let text):
      guard let event = try? JSONDecoder().decode(Event.self, from: Data(text.utf8)) else { return }
      if let number = event.ack { return has(number) }
      if event.kind == "beat" { return ack() }
      if event.kind == "renews" { renews = true }
      if event.kind == "ready" { ready(event) }
      hears(event)
    case .data(let data):
      guard data.count >= 5 else { return }
      let number = data.prefix(4).reversed().reduce(UInt32(0)) { $0 << 8 | UInt32($1) }
      guard number > got else { return }
      got = number
      if data[data.startIndex + 4] == Kind.event.rawValue {
        if let event = try? JSONDecoder().decode(Event.self, from: data.dropFirst(5)) { hears(event) }
      } else {
        sounds(Data(data.dropFirst(5)))
      }
      ack()
    @unknown default: break
    }
  }

  private func ready(_ event: Event) {
    if event.epoch != epoch {
      epoch = event.epoch ?? ""
      got = 0
    }
    last = max(last, UInt32(event.got ?? 0))
    (on, lost, renews, since, wait) = (true, false, false, nil, 0.5)
    has(event.got ?? 0)
    send()
  }

  private func has(_ number: Int) {
    queue.removeAll { $0.number <= number }
    guard queue.isEmpty else { return }
    if FileManager.default.fileExists(atPath: Self.journal.path) { try? FileManager.default.removeItem(at: Self.journal) }
    if !calls { hang() }
  }

  /// With a connection most of the queue leaves within a second, so there only what stays longer costs a write.
  func keep() {
    let fresh = queue.indices.filter { !queue[$0].kept }
    guard !fresh.isEmpty else { return }
    var out = Data()
    for at in fresh {
      let one = queue[at]
      for number in [one.number, UInt32(one.kind.rawValue), UInt32(one.bytes.count)] { withUnsafeBytes(of: number.littleEndian) { out.append(contentsOf: $0) } }
      out += one.bytes
    }
    do {
      if let file = try? FileHandle(forWritingTo: Self.journal) {
        defer { try? file.close() }
        let end = try file.seekToEnd()
        // A part of an entry would hide all that comes behind it.
        do { try file.write(contentsOf: out) } catch { try? file.truncate(atOffset: end); throw error }
      } else {
        try out.write(to: Self.journal, options: .atomic)
      }
      for at in fresh { queue[at].kept = true }
      full = false
    } catch {
      full = true
      print("what he said is not on the disk: \(error)")
    }
  }

  /// What an earlier run could not send. A half entry at the end is one that a kill cut.
  private static func stored() -> [Packet] {
    guard let bytes = try? [UInt8](Data(contentsOf: journal)) else { return [] }
    var found: [Packet] = [], at = 0
    func number(_ from: Int) -> Int { bytes[from..<from + 4].reversed().reduce(0) { $0 << 8 | Int($1) } }
    while at + 12 <= bytes.count, let kind = Kind(rawValue: UInt8(truncatingIfNeeded: number(at + 4))), at + 12 + number(at + 8) <= bytes.count {
      let end = at + 12 + number(at + 8)
      found.append(Packet(number: UInt32(number(at)), kind: kind, bytes: Data(bytes[(at + 12)..<end]), kept: true))
      at = end
    }
    return found
  }
}
